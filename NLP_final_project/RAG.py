import requests
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

# ============================
# HKGAI API 客户端类
# ============================
class HKGAIClient:
    def __init__(self):
        import os
        self.base_url = "https://oneapi.hkgai.net/v1"
        # 从环境变量读取API Key，避免硬编码
        self.api_key = os.getenv("HKGAI_API_KEY")
        if not self.api_key:
            raise RuntimeError("未找到环境变量 HKGAI_API_KEY，请先配置。")
        self.model_id = "HKGAI-V1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def chat(self, system_prompt, user_prompt, max_tokens=500, temperature=0.7):
        """调用 HKGAI API 生成聊天回复"""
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
        content = ""
        try:
            choices = data.get("choices", [])
            if choices:
                first = choices[0] if isinstance(choices[0], dict) else {}
                message = first.get("message") or {}
                content = (message.get("content") or "").strip()
                if not content:
                    content = (first.get("text") or "").strip()
        except Exception:
            pass

        return {"content": content, "raw": data}


# ============================
# 向量库检索函数
# ============================
CHROMA_PATH = "chroma_store"

# 加载嵌入模型（请确保已经安装 sentence-transformers）
embedding_func = SentenceTransformerEmbeddingFunction(model_name="BAAI/bge-large-zh")
client = chromadb.PersistentClient(path=CHROMA_PATH)

# 加载集合
hk_collection = client.get_collection("hk_static", embedding_function=embedding_func)
fictional_collection = client.get_collection("fictional_kb", embedding_function=embedding_func)

def search_top_matches(query_text: str, top_k: int = 3):
    """检索本地向量库 Top-K 相关结果"""
    combined_results = []

    def add_results(collection_name, collection):
        result = collection.query(query_texts=[query_text], n_results=top_k)
        docs = result["documents"][0]
        metas = result["metadatas"][0]
        dists = result["distances"][0]
        for i in range(len(docs)):
            combined_results.append({
                "namespace": collection_name,
                "title": metas[i].get("title"),
                "content": metas[i].get("content"),
                "score": 1 - dists[i]  # 距离转为相似度
            })

    add_results("hk_static", hk_collection)
    add_results("fictional_kb", fictional_collection)

    combined_results.sort(key=lambda x: x["score"], reverse=True)
    return combined_results[:top_k]


# ============================
# RAG 主逻辑
# ============================
def rag_answer(user_question: str):
    """RAG：检索增强生成回答"""
    # 1. 向量检索
    related_docs = search_top_matches(user_question, top_k=3)
    if not related_docs:
        return "❌ 知识库中没有相关信息。"

    # 2. 构造 Prompt
    knowledge_context = "\n".join([f"【{doc['title']}】{doc['content']}" for doc in related_docs])
    system_prompt = "你是一个专业且简洁的中文智能助手，请基于提供的资料回答问题，不可编造无关内容。"
    user_prompt = f"以下是检索到的资料：\n{knowledge_context}\n用户问题：{user_question}\n请结合资料生成准确、简洁的回答。"

    # 3. 调用 HKGAI 模型
    client_llm = HKGAIClient()
    result = client_llm.chat(system_prompt, user_prompt)

    return result.get("content", "模型没有返回内容。")


# ============================
# CLI 交互入口
# ============================
if __name__ == "__main__":
    print("📚 RAG 智能问答系统（Chroma + HKGAI）已启动，输入 exit 退出。")
    while True:
        question = input("\n请输入您的问题：").strip()
        if question.lower() == "exit":
            break
        answer = rag_answer(question)
        print(f"\n🤖 回复：{answer}")
