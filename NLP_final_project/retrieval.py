"""
检索模块
"""
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from config import config
from logger_config import logger
from cache import cached
import json
import os
import re

# ============ 可选：BM25 重排序 ============
try:
    from rank_bm25 import BM25Okapi
    _bm25_available = True
except ImportError:
    _bm25_available = False

# 延迟初始化ChromaDB（避免导入时立即下载模型）
_embedding_func = None
_chroma_client = None
_hk_collection = None
_fictional_collection = None

def _init_chromadb():
    """延迟初始化ChromaDB连接"""
    global _embedding_func, _chroma_client, _hk_collection, _fictional_collection

    # 可选：通过环境变量完全禁用 ChromaDB，强制走 JSON fallback
    # 适用于某些 Windows 环境下 onnxruntime / ChromaDB 原生库崩溃的情况
    import os as _os  # 局部导入避免污染全局命名空间
    if _os.getenv("DISABLE_CHROMA", "false").lower() == "true":
        if _chroma_client is not None or _embedding_func is not None:
            logger.warning("DISABLE_CHROMA 已开启，本次运行将禁用向量检索，改用 JSON 后备方案。")
        _embedding_func = None
        _chroma_client = None
        _hk_collection = None
        _fictional_collection = None
        return None, None, None, None

    if _embedding_func is None:
        try:
            logger.info("Initializing ChromaDB and embedding model...")
            _embedding_func = SentenceTransformerEmbeddingFunction(model_name=config.embedding_model)
            _chroma_client = chromadb.PersistentClient(path=config.chroma_path)
            _hk_collection = _chroma_client.get_collection("hk_static", embedding_function=_embedding_func)
            _fictional_collection = _chroma_client.get_collection("fictional_kb", embedding_function=_embedding_func)
            logger.info("ChromaDB collections loaded successfully")
        except Exception as e:
            error_msg = str(e)
            logger.warning(f"Failed to load ChromaDB collections: {error_msg}")
            # 如果是网络问题，记录但不抛出异常，允许程序继续运行（可以使用在线搜索）
            if "huggingface.co" in error_msg or "Connection" in error_msg or "timeout" in error_msg.lower():
                logger.warning("Network connection issue detected. Vector search will be disabled. Online search will still work.")
                # 设置为None，表示向量库不可用
                _embedding_func = None
                _chroma_client = None
                _hk_collection = None
                _fictional_collection = None
                return None, None, None, None
            else:
                # 其他错误，可能是集合不存在等，也允许继续运行
                logger.warning("ChromaDB initialization failed. Vector search will be disabled. Online search will still work.")
                _embedding_func = None
                _chroma_client = None
                _hk_collection = None
                _fictional_collection = None
                return None, None, None, None
    
    return _embedding_func, _chroma_client, _hk_collection, _fictional_collection

# 为了向后兼容，提供全局变量访问函数
def get_embedding_func():
    _init_chromadb()
    return _embedding_func

def get_chroma_client():
    _init_chromadb()
    return _chroma_client

def get_hk_collection():
    _init_chromadb()
    return _hk_collection

def get_fictional_collection():
    _init_chromadb()
    return _fictional_collection

# 为了向后兼容，提供属性访问（延迟初始化）
hk_collection = property(lambda self: get_hk_collection())
fictional_collection = property(lambda self: get_fictional_collection())


def _get_collections():
    """获取集合（延迟初始化）"""
    _, _, hk, fictional = _init_chromadb()
    # 如果初始化失败，返回None
    if hk is None or fictional is None:
        return None, None
    return hk, fictional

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
        logger.debug(f"Retrieved {len(results)} results from {collection_name}")
        return results
    except Exception as e:
        logger.error(f"Error searching collection {collection_name}: {e}", exc_info=True)
        return []


def _search_json_fallback(query_text: str, json_path: str, namespace: str, top_k: int = 5) -> List[Dict]:
    """
    当向量库不可用时的后备方案：直接从JSON文件读取并进行关键词匹配
    
    Args:
        query_text: 查询文本
        json_path: JSON文件路径
        namespace: 命名空间名称
        top_k: 返回结果数量
        
    Returns:
        检索结果列表
    """
    if not os.path.exists(json_path):
        logger.debug(f"JSON file not found: {json_path}")
        return []
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 提取查询关键词（简单分词）
        query_lower = query_text.lower()
        query_words = set(re.findall(r'\w+', query_lower))
        
        results = []
        for item in data:
            # 计算匹配分数（关键词在title和content中出现的次数）
            title = item.get('title', '').lower()
            content = item.get('content', '').lower()
            combined_text = title + ' ' + content
            
            score = 0
            for word in query_words:
                if len(word) > 1:  # 忽略单字符
                    score += combined_text.count(word)
            
            if score > 0:
                results.append({
                    "namespace": namespace,
                    "content": item.get('content', ''),
                    "metadata": {
                        "title": item.get('title', ''),
                        "category": item.get('category', ''),
                        "source": namespace
                    },
                    "score": score / 100.0,  # 归一化分数
                    "vector_score": score / 100.0
                })
        
        # 按分数排序
        results.sort(key=lambda x: x.get("score", 0), reverse=True)
        logger.info(f"JSON fallback search found {len(results)} results for {namespace}")
        return results[:top_k]
    except Exception as e:
        logger.error(f"Error in JSON fallback search: {e}", exc_info=True)
        return []


@cached
def search_top_matches_parallel(query_text: str, top_k: int = 5, 
                                use_hk: bool = True, use_fictional: bool = True) -> List[Dict]:
    """
    并行检索两个collection，返回Top-K结果
    支持根据数据源选择参数过滤
    如果向量库不可用，使用JSON文件作为后备方案
    
    Args:
        query_text: 查询文本
        top_k: 返回结果数量
        use_hk: 是否使用hk_static collection
        use_fictional: 是否使用fictional_kb collection
        
    Returns:
        检索结果列表
    """
    # 延迟初始化集合
    hk_col, fictional_col = _get_collections()
    
    # 如果向量库不可用，使用JSON文件作为后备方案
    if hk_col is None and fictional_col is None:
        logger.warning("Vector database is not available. Using JSON file fallback.")
        combined_results = []
        
        if use_hk:
            hk_json_path = os.path.join(os.path.dirname(__file__), "hk_data.json")
            hk_results = _search_json_fallback(query_text, hk_json_path, "hk_static", top_k)
            combined_results.extend(hk_results)
        
        if use_fictional:
            fictional_json_path = os.path.join(os.path.dirname(__file__), "fictional_kb.json")
            fictional_results = _search_json_fallback(query_text, fictional_json_path, "fictional_kb", top_k)
            combined_results.extend(fictional_results)
        
        if combined_results:
            # 按分数排序并返回top_k
            combined_results.sort(key=lambda x: x.get("score", 0), reverse=True)
            logger.info(f"JSON fallback retrieved {len(combined_results)} results for query: {query_text[:50]}...")
            return combined_results[:top_k]
        else:
            logger.warning("JSON fallback found no results. Online search will still work.")
            return []
    
    tasks = []
    with ThreadPoolExecutor(max_workers=2) as executor:
        if use_hk and hk_col is not None:
            future_hk = executor.submit(_search_collection, "hk_static", hk_col, query_text, top_k)
            tasks.append(future_hk)
        
        if use_fictional and fictional_col is not None:
            future_fictional = executor.submit(_search_collection, "fictional_kb", fictional_col, query_text, top_k)
            tasks.append(future_fictional)
        
        # 如果没有可用的集合，返回空列表
        if not tasks:
            logger.warning("No available collections for search. Returning empty results.")
            return []
        
        combined_results = []
        for future in as_completed(tasks):
            try:
                results = future.result()
                if results:
                    combined_results.extend(results)
            except Exception as e:
                logger.error(f"Error in parallel search: {e}", exc_info=True)
    
    # 如果没有结果，返回空列表
    if not combined_results:
        return []
    
    # 使用BM25重排序
    if _bm25_available and combined_results:
        combined_results = rerank_with_bm25(query_text, combined_results, top_k)
    else:
        # 如果没有BM25，按向量相似度排序
        combined_results.sort(key=lambda x: x.get("score", 0), reverse=True)
        combined_results = combined_results[:top_k]
    
    logger.info(f"Retrieved {len(combined_results)} results for query: {query_text[:50]}...")
    return combined_results


def rerank_with_bm25(query_text: str, results: List[Dict], top_k: int) -> List[Dict]:
    """
    使用BM25对检索结果进行重排序
    结合向量相似度和BM25分数
    
    Args:
        query_text: 查询文本
        results: 检索结果列表
        top_k: 返回结果数量
        
    Returns:
        重排序后的结果列表
    """
    if not results:
        return results
    
    try:
        # 准备BM25语料库
        corpus = [r["content"] for r in results]
        tokenized_corpus = [doc.split() for doc in corpus]
        tokenized_query = query_text.split()
        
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
                combined_score = config.bm25_vector_weight_fictional * vector_score + \
                                (1 - config.bm25_vector_weight_fictional) * bm25_score
            else:
                # 事实查询更依赖BM25精确匹配
                combined_score = config.bm25_vector_weight_factual * vector_score + \
                                (1 - config.bm25_vector_weight_factual) * bm25_score
            
            result["bm25_score"] = bm25_score
            result["score"] = combined_score
        
        # 按综合分数排序
        results.sort(key=lambda x: x["score"], reverse=True)
        logger.debug(f"BM25 reranking completed, returning top {top_k} results")
        return results[:top_k]
    except Exception as e:
        logger.warning(f"BM25 reranking failed: {e}, using original ranking")
        # BM25失败，使用原始排序
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]


def build_local_context(docs: List[Dict], language: str = 'zh') -> str:
    """
    根据检索到的文档构造上下文
    
    Args:
        docs: 检索结果列表
        language: 语言代码
        
    Returns:
        格式化的上下文字符串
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

