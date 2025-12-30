import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

CHROMA_PATH = "chroma_store"
embedding_func = SentenceTransformerEmbeddingFunction(model_name="BAAI/bge-large-zh")

client = chromadb.PersistentClient(path=CHROMA_PATH)

hk_collection = client.get_collection("hk_static", embedding_function=embedding_func)
fictional_collection = client.get_collection("fictional_kb", embedding_function=embedding_func)

def search_best_match(query_text: str, top_k: int = 3):
    combined_results = []
    def add_results(collection_name, collection):
        result = collection.query(query_texts=[query_text], n_results=top_k)
        docs = result['documents'][0]
        metas = result['metadatas'][0]
        dists = result['distances'][0]  # Chroma 内部距离，越小越接近
        for i in range(len(docs)):
            combined_results.append({
                "namespace": collection_name,
                "title": metas[i].get("title"),
                "content": metas[i].get("content"),
                "category": metas[i].get("category"),
                "validity": metas[i].get("validity"),
                "confidence": metas[i].get("confidence"),
                "score": 1 - dists[i]
            })

    add_results("hk_static", hk_collection)
    add_results("fictional_kb", fictional_collection)

    combined_results.sort(key=lambda x: x["score"], reverse=True)
    return combined_results[0] if combined_results else None

if __name__ == "__main__":
    query = "语言·"
    match = search_best_match(query)
    if match:
        print("✅ 检索结果:")
        print(match)
    else:
        print("⚠️ 未找到相关内容")
