"""
RAG系统主入口 - 使用模块化结构
"""
import os
from typing import Optional
from config import config
from logger_config import logger
from utils import detect_language, extract_text_from_pdf
from clients import HKGAIClient, VisionClient, GoogleSearchClient
from intent_classifier import IntentClassifier, select_data_sources
from retrieval import search_top_matches_parallel, build_local_context


def rag_answer(
    user_question: str,
    pdf_path: Optional[str] = None,
    image_path: Optional[str] = None,
) -> str:
    """
    RAG主函数 - 使用模块化组件
    
    Args:
        user_question: 用户问题
        pdf_path: 可选的PDF文件路径
        image_path: 可选的图片文件路径
        
    Returns:
        回答文本
    """
    try:
        logger.info(f"Processing question: {user_question[:50]}...")
        
        # ---------- 1. 语言检测 ----------
        detected_language = detect_language(user_question)
        logger.debug(f"Detected language: {detected_language}")
        
        # ---------- 2. 意图分类 ----------
        llm_client = HKGAIClient()
        intent_classifier = IntentClassifier(llm_client)
        intent = intent_classifier.classify_intent(user_question, detected_language)
        logger.info(f"Intent classified as: {intent}")
        
        # ---------- 3. 数据源选择 ----------
        data_sources = select_data_sources(intent)
        
        # ---------- 4. 并行本地向量检索（根据数据源选择） ----------
        local_docs = search_top_matches_parallel(
            user_question, 
            top_k=config.default_top_k,
            use_hk=data_sources['local_kb'],
            use_fictional=data_sources['fictional_kb']
        )
        local_context = build_local_context(local_docs, detected_language)

        # ---------- 5. PDF 解析 ----------
        pdf_text = ""
        pdf_loaded = False
        if pdf_path and data_sources.get('pdf', True):
            try:
                pdf_text = extract_text_from_pdf(pdf_path)
                pdf_loaded = True
                logger.info(f"PDF loaded successfully: {pdf_path}")
            except Exception as e:
                logger.error(f"PDF loading failed: {e}", exc_info=True)
                if detected_language == 'zh':
                    pdf_text = f"（PDF 加载失败：{e}）"
                else:
                    pdf_text = f"(PDF loading failed: {e})"

        # ---------- 6. 图片描述 ----------
        image_description = ""
        image_loaded = False
        image_processing_failed = False
        if image_path and data_sources.get('image', True):
            try:
                vision = VisionClient()
                image_description = vision.describe_image(image_path)
                image_loaded = True
                logger.info(f"Image processed successfully: {image_path}")
            except RuntimeError as e:
                # API密钥缺失等运行时错误
                logger.error(f"Image processing failed (RuntimeError): {e}", exc_info=True)
                image_processing_failed = True
                if detected_language == 'zh':
                    image_description = f"（注意：用户上传了图片文件 {os.path.basename(image_path)}，但图片分析功能需要配置 OPENAI_API_KEY。图片分析功能是可选的，您可以继续使用文本和PDF功能。）"
                else:
                    image_description = f"(Note: User uploaded image file {os.path.basename(image_path)}, but image analysis requires OPENAI_API_KEY configuration. Image analysis is optional, you can continue using text and PDF features.)"
            except Exception as e:
                # 其他错误（文件不存在、API调用失败等）
                logger.error(f"Image processing failed: {e}", exc_info=True)
                image_processing_failed = True
                if detected_language == 'zh':
                    image_description = f"（注意：用户上传了图片文件 {os.path.basename(image_path)}，但图片处理失败：{e}）"
                else:
                    image_description = f"(Note: User uploaded image file {os.path.basename(image_path)}, but image processing failed: {e})"

        # ---------- 7. 实时信息检索（根据意图和数据源选择，或本地知识库没有结果时作为补充） ----------
        web_info = ""
        web_results = []
        # 检查是否从本地知识库检索到了结果
        has_local_results = len(local_docs) > 0
        use_online_search = data_sources['online_search']
        
        # 如果本地知识库和虚构知识库都没有检索到结果，使用在线搜索作为补充
        # 这样可以确保无论意图是什么（包括一般聊天），在没有本地结果时都能获取信息
        if not has_local_results:
            use_online_search = True
            logger.info(f"No local results found for intent '{intent}', enabling online search as fallback")
        
        if use_online_search:
            try:
                google_client = GoogleSearchClient()
                web_results = google_client.search(user_question, num_results=5)
                if web_results and 'error' not in web_results[0]:
                    web_info = "\n".join([f"{r.get('title', '')}: {r.get('snippet', '')}" 
                                         for r in web_results if r.get('snippet')])
                    logger.info(f"Web search returned {len(web_results)} results")
                else:
                    if detected_language == 'zh':
                        web_info = "（网络搜索没有找到有效结果。）"
                    else:
                        web_info = "(No valid results found from web search.)"
            except Exception as e:
                logger.error(f"Web search failed: {e}", exc_info=True)
                if detected_language == 'zh':
                    web_info = f"Google搜索失败: {e}"
                else:
                    web_info = f"Google search failed: {e}"

        # ---------- 8. 组装所有上下文（语言适配） ----------
        context_blocks = []
        source_tags = []

        if local_docs and local_context and "未检索到相关内容" not in local_context:
            if detected_language == 'zh':
                context_blocks.append("(本地知识库检索结果)\n" + local_context)
                source_tags.append("本地知识库")
            else:
                context_blocks.append("(Local Knowledge Base Results)\n" + local_context)
                source_tags.append("Local Knowledge Base")

        if pdf_path and pdf_loaded:
            if detected_language == 'zh':
                context_blocks.append(f"(PDF 文档内容节选: {os.path.basename(pdf_path)})\n{pdf_text}")
                source_tags.append("PDF文档")
            else:
                context_blocks.append(f"(PDF Document Excerpt: {os.path.basename(pdf_path)})\n{pdf_text}")
                source_tags.append("PDF Document")

        # 即使处理失败，也要告诉模型用户上传了图片
        if image_path and (image_loaded or image_processing_failed):
            if detected_language == 'zh':
                if image_loaded:
                    context_blocks.append(f"(用户上传图片的文字描述: {os.path.basename(image_path)})\n{image_description}")
                else:
                    context_blocks.append(f"(用户上传了图片文件: {os.path.basename(image_path)})\n{image_description}")
                source_tags.append("用户图片")
            else:
                if image_loaded:
                    context_blocks.append(f"(User Uploaded Image Description: {os.path.basename(image_path)})\n{image_description}")
                else:
                    context_blocks.append(f"(User uploaded image file: {os.path.basename(image_path)})\n{image_description}")
                source_tags.append("User Image")

        if web_info and web_results and 'error' not in str(web_info):
            if detected_language == 'zh':
                context_blocks.append("(网络搜索结果)\n" + web_info)
                source_tags.append("网络搜索")
            else:
                context_blocks.append("(Web Search Results)\n" + web_info)
                source_tags.append("Web Search")

        if not context_blocks:
            if detected_language == 'zh':
                if intent == 'fictional_content':
                    if not has_local_results:
                        context_blocks.append("（注意：这是一个关于虚构内容的查询。本地虚构知识库中未检索到相关内容，已尝试使用网络搜索作为补充。）")
                    else:
                        context_blocks.append("（注意：这是一个关于虚构内容的查询。本地虚构知识库中未检索到相关内容。）")
                elif not has_local_results:
                    context_blocks.append("（本地知识库中未检索到相关内容，已使用网络搜索获取信息。）")
                else:
                    context_blocks.append("（目前没有任何额外资料，只能依靠模型常识推理，请谨慎参考。）")
                source_tags.append("模型自身知识")
            else:
                if intent == 'fictional_content':
                    if not has_local_results:
                        context_blocks.append("(Note: This is a query about fictional content. No relevant content was found in the local fictional knowledge base. Web search has been attempted as a fallback.)")
                    else:
                        context_blocks.append("(Note: This is a query about fictional content. No relevant content was found in the local fictional knowledge base.)")
                elif not has_local_results:
                    context_blocks.append("(No relevant content found in local knowledge base. Online search has been used to get information.)")
                else:
                    context_blocks.append("(No additional materials available, relying on model's general knowledge. Please use with caution.)")
                source_tags.append("Model Knowledge")

        full_context = "\n\n".join(context_blocks)

        # ---------- 9. 将 PDF / 图片内容融合到“增强后的提问” ----------
        extended_question = user_question
        # 把 PDF 文本当作补充背景，直接拼进用户问题里
        if pdf_path and pdf_loaded and pdf_text:
            if detected_language == 'zh':
                extended_question += f"\n\n【与问题相关的 PDF 内容节选】\n{pdf_text}"
            else:
                extended_question += f"\n\n[Related PDF Excerpt]\n{pdf_text}"
        # 把图片描述文字也一并纳入提问
        if image_path and (image_loaded or image_processing_failed) and image_description:
            if detected_language == 'zh':
                extended_question += f"\n\n【与问题相关的图片文字描述】\n{image_description}"
            else:
                extended_question += f"\n\n[Related Image Description]\n{image_description}"

        # ---------- 10. 构造 Prompt（语言适配） ----------
        if detected_language == 'zh':
            system_prompt = (
                "你是一个专业的中文智能助手。"
                "请综合以下资料（本地知识库、PDF 文档、用户图片描述以及可能的网络搜索结果）来回答用户的问题。"
                "回答时：\n"
                "1. 尽量引用资料中的关键信息，避免凭空编造；\n"
                "2. 如果资料不足以支撑结论，请诚实说明'不确定'或'资料不足'；\n"
                "3. 回答要结构清晰，可以分点作答；\n"
                "4. 如果资料来自虚构知识库，请在回答中明确标注这是虚构内容。"
            )
            user_prompt = (
                f"【综合资料开始】\n{full_context}\n【综合资料结束】\n\n"
                f"用户问题：{extended_question}\n\n"
                "请基于上述资料给出尽可能准确、条理清晰的回答。"
            )
        else:
            system_prompt = (
                "You are a professional intelligent assistant. "
                "Please answer the user's question by synthesizing the following materials "
                "(local knowledge base, PDF documents, user image descriptions, and possible web search results). "
                "When answering:\n"
                "1. Try to cite key information from the materials and avoid making things up;\n"
                "2. If the materials are insufficient to support a conclusion, honestly state 'uncertain' or 'insufficient information';\n"
                "3. Structure your answer clearly, you can answer in bullet points;\n"
                "4. If the materials come from a fictional knowledge base, please clearly indicate in your answer that this is fictional content."
            )
            user_prompt = (
                f"[Comprehensive Materials Start]\n{full_context}\n[Comprehensive Materials End]\n\n"
                f"User Question: {extended_question}\n\n"
                "Please provide an accurate and well-structured answer based on the above materials."
            )

        # ---------- 10. 调用 HKGAI ----------
        result = llm_client.chat(system_prompt, user_prompt, 
                                max_tokens=config.hkgai_max_tokens,
                                temperature=config.hkgai_temperature)

        if "error" in result:
            error_msg = result['error']
            logger.error(f"HKGAI API error: {error_msg}")
            if detected_language == 'zh':
                return f"调用 HKGAI 出错：{error_msg}"
            else:
                return f"HKGAI API error: {error_msg}"

        answer_text = (result.get("content") or "").strip()
        logger.info("Answer generated successfully")

        # ---------- 11. 如果第一次回答明显没信息，再强制联网补一次 ----------
        if detected_language == 'zh':
            no_info_keywords = ["没有找到相关信息", "不确定", "资料不足", "无法回答"]
        else:
            no_info_keywords = ["no relevant information", "uncertain", "insufficient", "cannot answer"]
        
        if any(kw in answer_text.lower() for kw in no_info_keywords) or (not answer_text):
            if data_sources['online_search'] and not web_info:
                try:
                    logger.info("Attempting supplemental web search")
                    google_client = GoogleSearchClient()
                    web_results2 = google_client.search(user_question, num_results=5)
                    if web_results2 and 'error' not in web_results2[0]:
                        if detected_language == 'zh':
                            web_info2 = "\n".join([f"{r.get('title', '')}: {r.get('snippet', '')}" 
                                                  for r in web_results2 if r.get('snippet')])
                        else:
                            web_info2 = "\n".join([f"{r.get('title', '')}: {r.get('snippet', '')}" 
                                                  for r in web_results2 if r.get('snippet')])
                        
                        context_blocks2 = []
                        if pdf_path and pdf_loaded:
                            if detected_language == 'zh':
                                context_blocks2.append(f"(PDF 文档内容节选: {os.path.basename(pdf_path)})\n{pdf_text}")
                            else:
                                context_blocks2.append(f"(PDF Document Excerpt: {os.path.basename(pdf_path)})\n{pdf_text}")
                        if image_path and (image_loaded or image_processing_failed):
                            if detected_language == 'zh':
                                if image_loaded:
                                    context_blocks2.append(f"(用户上传图片的文字描述: {os.path.basename(image_path)})\n{image_description}")
                                else:
                                    context_blocks2.append(f"(用户上传了图片文件: {os.path.basename(image_path)})\n{image_description}")
                            else:
                                if image_loaded:
                                    context_blocks2.append(f"(User Uploaded Image Description: {os.path.basename(image_path)})\n{image_description}")
                                else:
                                    context_blocks2.append(f"(User uploaded image file: {os.path.basename(image_path)})\n{image_description}")
                        
                        if detected_language == 'zh':
                            context_blocks2.append("(网络搜索结果-补充)\n" + web_info2)
                            context_text = '\n\n'.join(context_blocks2)
                            user_prompt2 = (
                                f"【补充资料】\n{context_text}\n【补充资料结束】\n\n"
                                f"用户问题：{extended_question}\n"
                                "请基于补充的网络搜索结果和已有资料重新给出回答。"
                            )
                        else:
                            context_blocks2.append("(Web Search Results - Supplement)\n" + web_info2)
                            context_text = '\n\n'.join(context_blocks2)
                            user_prompt2 = (
                                f"[Supplemental Materials]\n{context_text}\n[Supplemental Materials End]\n\n"
                                f"User Question: {extended_question}\n"
                                "Please provide an answer based on the supplemental web search results and existing materials."
                            )
                        
                        result2 = llm_client.chat(system_prompt, user_prompt2)
                        answer_text2 = (result2.get("content") or "").strip()
                        if answer_text2:
                            answer_text = answer_text2
                            logger.info("Supplemental search improved the answer")
                except Exception as e:
                    logger.error(f"Supplemental search failed: {e}", exc_info=True)
                    if detected_language == 'zh':
                        answer_text = answer_text + f"\n（补充联网尝试失败：{e}）"
                    else:
                        answer_text = answer_text + f"\n(Supplemental online search attempt failed: {e})"

        # ---------- 12. 直接返回答案（不再额外附加“来源”标签） ----------
        return answer_text
    
    except Exception as e:
        logger.error(f"Error in rag_answer: {e}", exc_info=True)
        # 尝试检测语言，如果失败则默认中文
        try:
            error_lang = detect_language(user_question)
        except:
            error_lang = 'zh'
        if error_lang == 'zh':
            return f"处理问题时发生错误：{str(e)}"
        else:
            return f"Error processing question: {str(e)}"


# ============================
# CLI 入口：支持 问题 + 可选 PDF + 可选图片
# ============================

if __name__ == "__main__":
    print("🚀 统一版多模态 RAG 助手已启动（模块化版本），输入 exit 退出。")
    logger.info("RAG system started")

    while True:
        try:
            q = input("\n请输入你的问题：").strip()
            if q.lower() == "exit":
                break

            pdf = input("如果需要附带 PDF，请输入 PDF 路径（直接回车跳过）：").strip()
            if pdf == "":
                pdf = None

            img = input("如果需要附带图片，请输入图片路径（直接回车跳过）：").strip()
            if img == "":
                img = None

            ans = rag_answer(q, pdf_path=pdf, image_path=img)
            print("\n🤖 回答：\n" + ans)
        except KeyboardInterrupt:
            print("\n\n程序已退出。")
            logger.info("RAG system stopped by user")
            break
        except Exception as e:
            logger.error(f"Unexpected error in CLI: {e}", exc_info=True)
            print(f"\n❌ 发生错误：{e}")

