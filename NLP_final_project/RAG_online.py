import os
import base64
import requests
import chromadb
from typing import Optional, List, Dict, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import re

from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

# ============ 可选：语言检测 ============
try:
    from langdetect import detect, DetectorFactory
    DetectorFactory.seed = 0  # 确保结果一致性
    _langdetect_available = True
except ImportError:
    _langdetect_available = False

# ============ 可选：BM25 重排序 ============
try:
    from rank_bm25 import BM25Okapi
    _bm25_available = True
except ImportError:
    _bm25_available = False

# ============ 可选：PDF 解析 ============
try:
    import PyPDF2
    _pdf_available = True
except ImportError:
    _pdf_available = False

# ============ 可选：OpenAI 多模态（图片） ============
try:
    from openai import OpenAI
    _openai_available = True
except ImportError:
    _openai_available = False


# ============================
# 工具函数：PDF 文本抽取
# ============================

def extract_text_from_pdf(pdf_path: str, max_chars: int = 8000) -> str:
    """
    从 PDF 中提取文本并截断到 max_chars 字符。
    需要先安装: pip install PyPDF2
    """
    if not _pdf_available:
        raise RuntimeError("未安装 PyPDF2，请先运行: pip install PyPDF2")

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"未找到 PDF 文件: {pdf_path}")

    reader = PyPDF2.PdfReader(pdf_path)
    texts = []
    for page in reader.pages:
        try:
            t = page.extract_text()
        except Exception:
            t = ""
        if t:
            texts.append(t)

    full_text = "\n".join(texts)
    if not full_text.strip():
        return "（无法从该 PDF 中提取到可用文本。）"

    if len(full_text) > max_chars:
        return full_text[:max_chars] + "\n……（PDF 内容过长，已截断，仅节选部分）"
    return full_text


# ============================
# 工具类：OpenAI 多模态看图
# ============================

class VisionClient:
    """
    使用 OpenAI 多模态模型（gpt-4o / gpt-4o-mini）对图片生成中文描述。
    需要环境变量:
      - OPENAI_API_KEY
      - OPENAI_VISION_MODEL (可选，默认 gpt-4o-mini)
    """
    def __init__(self):
        if not _openai_available:
            raise RuntimeError("未安装 openai 库，请先运行: pip install openai")
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("未设置 OPENAI_API_KEY 环境变量")
        self.client = OpenAI(api_key=api_key)
        self.model = os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini")

    @staticmethod
    def _encode_image_b64(path: str) -> str:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()

    def describe_image(self, image_path: str) -> str:
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"未找到图片文件: {image_path}")

        image_url = f"data:image/png;base64,{self._encode_image_b64(image_path)}"
        prompt = "请用简洁中文描述这张图片中与理解问题有关的关键信息。"

        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": prompt},
                        {"type": "input_image", "image_url": {"url": image_url}},
                    ],
                }
            ],
        )

        try:
            return resp.choices[0].message.content.strip()
        except Exception:
            return "（图片描述失败。）"


# ============================
# HKGAI API 客户端（最终回答模型）
# ============================

class HKGAIClient:
    """
    使用 HKGAI-V1 生成最终回答。
    需要环境变量:
      - HKGAI_API_KEY
    """
    def __init__(self):
        self.base_url = "https://oneapi.hkgai.net/v1"
        self.api_key = os.getenv("HKGAI_API_KEY")
        if not self.api_key:
            raise RuntimeError("未找到环境变量 HKGAI_API_KEY，请先配置。")
        self.model_id = "HKGAI-V1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def chat(self, system_prompt: str, user_prompt: str,
             max_tokens: int = 800, temperature: float = 0.7):
        endpoint = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        try:
            response = requests.post(endpoint, headers=self.headers, json=payload)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            return {"error": str(e)}

        data = response.json()
        try:
            choices = data.get("choices", [])
            if choices:
                message = choices[0].get("message", {})
                content = (message.get("content") or "").strip()
                return {"content": content, "raw": data}
        except Exception:
            pass
        return {"content": "", "raw": data}


# ============================
# 双语识别模块：语言检测
# ============================

def detect_language(text: str) -> str:
    """
    检测文本语言，返回 'zh' (中文) 或 'en' (英文)
    如果检测失败，默认返回 'zh'
    """
    if not _langdetect_available:
        # 简单启发式规则：如果包含中文字符，认为是中文
        if re.search(r'[\u4e00-\u9fff]', text):
            return 'zh'
        return 'en'
    
    try:
        lang = detect(text)
        # langdetect返回的是ISO 639-1代码
        if lang in ['zh-cn', 'zh-tw', 'zh']:
            return 'zh'
        elif lang == 'en':
            return 'en'
        else:
            # 其他语言，根据中文字符判断
            if re.search(r'[\u4e00-\u9fff]', text):
                return 'zh'
            return 'en'
    except Exception:
        # 检测失败，使用启发式规则
        if re.search(r'[\u4e00-\u9fff]', text):
            return 'zh'
        return 'en'


# ============================
# 意图解析模块：4类意图分类
# ============================

class IntentClassifier:
    """
    意图分类器，将用户问题分为4类：
    1. factual_query: 事实查询（需要从知识库检索）
    2. realtime_info: 实时信息（需要联网搜索）
    3. fictional_content: 虚构内容（从虚构知识库检索）
    4. general_chat: 一般对话（不需要特定数据源）
    """
    def __init__(self, llm_client=None):
        self.llm_client = llm_client or HKGAIClient()
    
    def classify_intent(self, question: str, language: str = 'zh') -> str:
        """
        使用LLM进行意图分类
        返回: 'factual_query', 'realtime_info', 'fictional_content', 'general_chat'
        """
        if language == 'zh':
            system_prompt = (
                "你是一个意图分类专家。请根据用户问题判断其意图类型。"
                "意图类型包括：\n"
                "1. factual_query: 事实查询 - 需要从知识库检索具体事实信息（如：香港的历史、政策、数据等）\n"
                "2. realtime_info: 实时信息 - 需要获取最新、实时的信息（如：今天的天气、最新新闻、当前股价等）\n"
                "3. fictional_content: 虚构内容 - 询问虚构故事、角色、情节等（如：小说人物、电影情节等）\n"
                "4. general_chat: 一般对话 - 日常聊天、问候、简单问答等\n"
                "请只返回意图类型名称，不要其他内容。"
            )
            user_prompt = f"用户问题：{question}\n请判断意图类型："
        else:
            system_prompt = (
                "You are an intent classification expert. Classify the user's question into one of these categories:\n"
                "1. factual_query: Factual queries requiring knowledge base retrieval\n"
                "2. realtime_info: Real-time information queries requiring online search\n"
                "3. fictional_content: Fictional content queries about stories, characters, plots\n"
                "4. general_chat: General conversation, greetings, simple Q&A\n"
                "Return only the intent type name, nothing else."
            )
            user_prompt = f"User question: {question}\nIntent type:"
        
        try:
            result = self.llm_client.chat(system_prompt, user_prompt, max_tokens=50, temperature=0.1)
            intent = result.get("content", "").strip().lower()
            
            # 验证返回的意图类型
            valid_intents = ['factual_query', 'realtime_info', 'fictional_content', 'general_chat']
            for valid in valid_intents:
                if valid in intent:
                    return valid
            
            # 如果LLM返回无效结果，使用关键词规则作为后备
            return self._classify_by_keywords(question, language)
        except Exception:
            return self._classify_by_keywords(question, language)
    
    def _classify_by_keywords(self, question: str, language: str) -> str:
        """基于关键词的简单分类规则（后备方案）"""
        question_lower = question.lower()
        
        # 实时信息关键词
        realtime_keywords = ['今天', '现在', '今日', '本周', '天气', '气温', '新闻', '股市', 
                            '汇率', '比赛', '比分', '疫情', '最新', '实时', 'today', 'now', 
                            'weather', 'news', 'stock', 'current']
        if any(kw in question_lower for kw in realtime_keywords):
            return 'realtime_info'
        
        # 虚构内容关键词
        fictional_keywords = ['小说', '故事', '角色', '情节', '电影', '电视剧', '虚构', 
                             'novel', 'story', 'character', 'plot', 'movie', 'fictional']
        if any(kw in question_lower for kw in fictional_keywords):
            return 'fictional_content'
        
        # 事实查询（默认）
        return 'factual_query'


# ============================
# 数据源选择模块
# ============================

def select_data_sources(intent: str) -> Dict[str, bool]:
    """
    根据意图选择数据源
    返回: {
        'local_kb': bool,      # 本地知识库（hk_static）
        'fictional_kb': bool,  # 虚构知识库
        'online_search': bool, # 在线搜索
        'pdf': bool,           # PDF文档
        'image': bool          # 图片
    }
    """
    sources = {
        'local_kb': False,
        'fictional_kb': False,
        'online_search': False,
        'pdf': False,
        'image': False
    }
    
    if intent == 'factual_query':
        sources['local_kb'] = True
    elif intent == 'realtime_info':
        sources['online_search'] = True
        sources['local_kb'] = True  # 也可能需要本地知识库作为补充
    elif intent == 'fictional_content':
        sources['fictional_kb'] = True
    elif intent == 'general_chat':
        # 一般对话可能不需要特定数据源，但可以尝试本地知识库
        sources['local_kb'] = True
    
    return sources


# ============================
# Google Search (SerpAPI) 联网搜索 - 改进版
# ============================

class GoogleSearchClient:
    """
    使用 SerpAPI 调用 Google 搜索。
    需要环境变量:
      - SERPAPI_API_KEY
    """
    def __init__(self):
        self.api_key = os.getenv("SERPAPI_API_KEY")
        if not self.api_key:
            raise RuntimeError("未找到环境变量 SERPAPI_API_KEY，请先配置。")
        self.url = "https://serpapi.com/search"

    def search(self, query: str, num_results: int = 5) -> List[Dict[str, str]]:
        """
        执行Google搜索，返回结构化结果
        返回: [{'title': str, 'snippet': str, 'link': str}, ...]
        """
        params = {
            "q": query,
            "engine": "google",
            "api_key": self.api_key,
            "num": num_results
        }
        try:
            res = requests.get(self.url, params=params, timeout=10)
            res.raise_for_status()
            data = res.json()
            results = data.get("organic_results", [])
            
            formatted_results = []
            for r in results[:num_results]:
                formatted_results.append({
                    'title': r.get("title", ""),
                    'snippet': r.get("snippet", ""),
                    'link': r.get("link", "")
                })
            return formatted_results
        except Exception as e:
            return [{'error': f"Google搜索失败: {e}"}]
    
    def search_text(self, query: str) -> str:
        """返回纯文本格式的搜索结果（向后兼容）"""
        results = self.search(query)
        if results and 'error' in results[0]:
            return results[0]['error']
        snippets = [r.get('snippet', '') for r in results if r.get('snippet')]
        return "\n".join(snippets) if snippets else "（网络搜索没有找到有效结果。）"


# ============================
# 本地向量库（Chroma）RAG 检索
# ============================

CHROMA_PATH = "chroma_store"

# 嵌入模型：与 import_data.py 保持一致
embedding_func = SentenceTransformerEmbeddingFunction(model_name="BAAI/bge-large-zh")
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)

hk_collection = chroma_client.get_collection("hk_static", embedding_function=embedding_func)
fictional_collection = chroma_client.get_collection("fictional_kb", embedding_function=embedding_func)


def _search_collection(collection_name: str, collection, query_text: str, top_k: int) -> List[Dict]:
    """单个collection的检索函数（用于并行检索）"""
    try:
        result = collection.query(query_texts=[query_text], n_results=top_k * 2)  # 检索更多结果用于后续重排序
        docs = result["documents"][0]
        metas = result["metadatas"][0]
        dists = result["distances"][0]
        results = []
        for doc, meta, dist in zip(docs, metas, dists):
            results.append({
                "namespace": collection_name,
                "content": doc,
                "metadata": meta,
                "score": 1 - dist,
                "vector_score": 1 - dist  # 保留原始向量相似度分数
            })
        return results
    except Exception as e:
        return []


def search_top_matches_parallel(query_text: str, top_k: int = 3, 
                                use_hk: bool = True, use_fictional: bool = True) -> List[Dict]:
    """
    并行检索两个collection，返回Top-K结果
    支持根据数据源选择参数过滤
    """
    tasks = []
    with ThreadPoolExecutor(max_workers=2) as executor:
        if use_hk:
            future_hk = executor.submit(_search_collection, "hk_static", hk_collection, query_text, top_k)
            tasks.append(future_hk)
        
        if use_fictional:
            future_fictional = executor.submit(_search_collection, "fictional_kb", fictional_collection, query_text, top_k)
            tasks.append(future_fictional)
        
        combined_results = []
        for future in as_completed(tasks):
            try:
                results = future.result()
                combined_results.extend(results)
            except Exception:
                pass
    
    # 使用BM25重排序
    if _bm25_available and combined_results:
        combined_results = rerank_with_bm25(query_text, combined_results, top_k)
    else:
        # 如果没有BM25，按向量相似度排序
        combined_results.sort(key=lambda x: x["score"], reverse=True)
        combined_results = combined_results[:top_k]
    
    return combined_results


def rerank_with_bm25(query_text: str, results: List[Dict], top_k: int) -> List[Dict]:
    """
    使用BM25对检索结果进行重排序
    结合向量相似度和BM25分数
    """
    if not results:
        return results
    
    # 准备BM25语料库
    corpus = [r["content"] for r in results]
    tokenized_corpus = [doc.split() for doc in corpus]
    tokenized_query = query_text.split()
    
    try:
        bm25 = BM25Okapi(tokenized_corpus)
        bm25_scores = bm25.get_scores(tokenized_query)
        
        # 归一化BM25分数（0-1范围）
        max_bm25 = max(bm25_scores) if max(bm25_scores) > 0 else 1
        normalized_bm25 = [s / max_bm25 if max_bm25 > 0 else 0 for s in bm25_scores]
        
        # 结合向量相似度和BM25分数（加权平均）
        for i, result in enumerate(results):
            vector_score = result.get("vector_score", result.get("score", 0))
            bm25_score = normalized_bm25[i]
            # 差异化规则：虚构内容降低BM25权重，事实查询提高BM25权重
            if result.get("namespace") == "fictional_kb":
                # 虚构内容更依赖向量相似度
                combined_score = 0.7 * vector_score + 0.3 * bm25_score
            else:
                # 事实查询更依赖BM25精确匹配
                combined_score = 0.5 * vector_score + 0.5 * bm25_score
            
            result["bm25_score"] = bm25_score
            result["score"] = combined_score
        
        # 按综合分数排序
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]
    except Exception:
        # BM25失败，使用原始排序
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]


def search_top_matches(query_text: str, top_k: int = 3, 
                       use_hk: bool = True, use_fictional: bool = True):
    """
    从两个 collection (hk_static + fictional_kb) 中检索 Top-K 结果。
    支持并行检索和BM25重排序
    """
    return search_top_matches_parallel(query_text, top_k, use_hk, use_fictional)


def build_local_context(docs, language: str = 'zh') -> str:
    """
    根据检索到的文档构造上下文：
    - 如果 metadata 中 is_image=True，标为【图片知识】
    - 否则标为【文本知识】
    - 标注虚构内容的来源
    """
    parts = []
    for d in docs:
        meta = d.get("metadata") or {}
        title = meta.get("title", "未命名")
        namespace = d.get("namespace", "")
        is_image = meta.get("is_image", False)
        content = str(d.get("content", ""))
        
        # 虚构内容来源标注
        is_fictional = (namespace == "fictional_kb")
        
        if language == 'zh':
            if is_image:
                prefix = f"【图片知识：{title}】"
            else:
                prefix = f"【文本知识：{title}】"
            
            if is_fictional:
                prefix += "（来源：虚构知识库）"
            else:
                prefix += "（来源：本地知识库）"
            
            prefix += "内容："
        else:
            if is_image:
                prefix = f"[Image Knowledge: {title}]"
            else:
                prefix = f"[Text Knowledge: {title}]"
            
            if is_fictional:
                prefix += " (Source: Fictional Knowledge Base)"
            else:
                prefix += " (Source: Local Knowledge Base)"
            
            prefix += " Content: "
        
        parts.append(prefix + content)
    
    if language == 'zh':
        return "\n".join(parts) if parts else "（本地知识库中未检索到相关内容。）"
    else:
        return "\n".join(parts) if parts else "(No relevant content found in local knowledge base.)"


# ============================
# RAG 总入口：问题 + 可选 PDF + 可选图片 + 可选联网
# ============================

def rag_answer(
    user_question: str,
    pdf_path: Optional[str] = None,
    image_path: Optional[str] = None,
) -> str:
    # ---------- 1. 语言检测 ----------
    detected_language = detect_language(user_question)
    
    # ---------- 2. 意图分类 ----------
    llm_client = HKGAIClient()
    intent_classifier = IntentClassifier(llm_client)
    intent = intent_classifier.classify_intent(user_question, detected_language)
    
    # ---------- 3. 数据源选择 ----------
    data_sources = select_data_sources(intent)
    
    # ---------- 4. 并行本地向量检索（根据数据源选择） ----------
    local_docs = search_top_matches(
        user_question, 
        top_k=5,  # 检索更多结果用于BM25重排序
        use_hk=data_sources['local_kb'],
        use_fictional=data_sources['fictional_kb']
    )
    local_context = build_local_context(local_docs, detected_language)

    # ---------- 5. PDF 解析 ----------
    pdf_text = ""
    pdf_loaded = False
    if pdf_path and data_sources.get('pdf', True):  # 默认允许PDF
        try:
            pdf_text = extract_text_from_pdf(pdf_path)
            pdf_loaded = True
        except Exception as e:
            if detected_language == 'zh':
                pdf_text = f"（PDF 加载失败：{e}）"
            else:
                pdf_text = f"(PDF loading failed: {e})"

    # ---------- 6. 图片描述 ----------
    image_description = ""
    image_loaded = False
    if image_path and data_sources.get('image', True):  # 默认允许图片
        try:
            vision = VisionClient()
            image_description = vision.describe_image(image_path)
            image_loaded = True
        except Exception as e:
            if detected_language == 'zh':
                image_description = f"（图片解析失败：{e}）"
            else:
                image_description = f"(Image parsing failed: {e})"

    # ---------- 7. 实时信息检索（根据意图和数据源选择） ----------
    web_info = ""
    web_results = []
    if data_sources['online_search']:
        try:
            google_client = GoogleSearchClient()
            web_results = google_client.search(user_question, num_results=5)
            if web_results and 'error' not in web_results[0]:
                if detected_language == 'zh':
                    web_info = "\n".join([f"{r.get('title', '')}: {r.get('snippet', '')}" 
                                         for r in web_results if r.get('snippet')])
                else:
                    web_info = "\n".join([f"{r.get('title', '')}: {r.get('snippet', '')}" 
                                         for r in web_results if r.get('snippet')])
            else:
                if detected_language == 'zh':
                    web_info = "（网络搜索没有找到有效结果。）"
                else:
                    web_info = "(No valid results found from web search.)"
        except Exception as e:
            if detected_language == 'zh':
                web_info = f"Google搜索失败: {e}"
            else:
                web_info = f"Google search failed: {e}"

    # ---------- 8. 组装所有上下文（语言适配） ----------
    context_blocks = []
    source_tags = []

    if local_docs:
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

    if image_path and image_loaded:
        if detected_language == 'zh':
            context_blocks.append(f"(用户上传图片的文字描述: {os.path.basename(image_path)})\n{image_description}")
            source_tags.append("用户图片")
        else:
            context_blocks.append(f"(User Uploaded Image Description: {os.path.basename(image_path)})\n{image_description}")
            source_tags.append("User Image")

    if web_info and web_results:
        if detected_language == 'zh':
            context_blocks.append("(网络搜索结果)\n" + web_info)
            source_tags.append("网络搜索")
        else:
            context_blocks.append("(Web Search Results)\n" + web_info)
            source_tags.append("Web Search")

    if not context_blocks:
        if detected_language == 'zh':
            context_blocks.append("（目前没有任何额外资料，只能依靠模型常识推理，请谨慎参考。）")
            source_tags.append("模型自身知识")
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
    if image_path and image_loaded and image_description:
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
    result = llm_client.chat(system_prompt, user_prompt, max_tokens=1000)

    if "error" in result:
        if detected_language == 'zh':
            return f"调用 HKGAI 出错：{result['error']}"
        else:
            return f"HKGAI API error: {result['error']}"

    answer_text = (result.get("content") or "").strip()

    # ---------- 11. 如果第一次回答明显没信息，再强制联网补一次 ----------
    if detected_language == 'zh':
        no_info_keywords = ["没有找到相关信息", "不确定", "资料不足", "无法回答"]
    else:
        no_info_keywords = ["no relevant information", "uncertain", "insufficient", "cannot answer"]
    
    if any(kw in answer_text.lower() for kw in no_info_keywords) or (not answer_text):
        if data_sources['online_search'] and not web_info:
            try:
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
                    if image_path and image_loaded:
                        if detected_language == 'zh':
                            context_blocks2.append(f"(用户上传图片的文字描述: {os.path.basename(image_path)})\n{image_description}")
                        else:
                            context_blocks2.append(f"(User Uploaded Image Description: {os.path.basename(image_path)})\n{image_description}")
                    
                    if detected_language == 'zh':
                        context_blocks2.append("(网络搜索结果-补充)\n" + web_info2)
                        user_prompt2 = (
                            f"【补充资料】\n{'\n\n'.join(context_blocks2)}\n【补充资料结束】\n\n"
                            f"用户问题：{extended_question}\n"
                            "请基于补充的网络搜索结果和已有资料重新给出回答。"
                        )
                    else:
                        context_blocks2.append("(Web Search Results - Supplement)\n" + web_info2)
                        user_prompt2 = (
                            f"[Supplemental Materials]\n{'\n\n'.join(context_blocks2)}\n[Supplemental Materials End]\n\n"
                            f"User Question: {extended_question}\n"
                            "Please provide an answer based on the supplemental web search results and existing materials."
                        )
                    
                    result2 = llm_client.chat(system_prompt, user_prompt2)
                    answer_text2 = (result2.get("content") or "").strip()
                    if answer_text2:
                        answer_text = answer_text2
            except Exception as e:
                if detected_language == 'zh':
                    answer_text = answer_text + f"\n（补充联网尝试失败：{e}）"
                else:
                    answer_text = answer_text + f"\n(Supplemental online search attempt failed: {e})"

    # ---------- 12. 直接返回答案（不再额外附加“来源”标签） ----------
    return answer_text


# ============================
# CLI 入口：支持 问题 + 可选 PDF + 可选图片
# ============================

if __name__ == "__main__":
    print("🚀 统一版多模态 RAG 助手已启动（本地 RAG + PDF + 图片 + 联网），输入 exit 退出。")

    while True:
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