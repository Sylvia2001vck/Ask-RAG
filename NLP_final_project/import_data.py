import json
import chromadb
from chromadb.utils import embedding_functions

# ========== 1. 加载数据 JSON ==========
def load_json_file(file_path, source_name):
    """读取 JSON 文件并转成含 page_content & metadata 的列表"""
    with open(file_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    docs = []
    for item in raw_data:
        doc = {
            "page_content": item["content"],
            "metadata": {
                "title": item["title"],
                "category": item["category"],
                "validity": item["validity"],
                "confidence": item["confidence"],
                "source": source_name
            }
        }
        docs.append(doc)
    return docs

# ========== 2. 分片处理 ==========
def chunk_text(text, chunk_size=500, chunk_overlap=50):
    """简单按字符长度分片"""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - chunk_overlap
    return chunks

def chunk_documents(documents):
    """把每个 Document 切分成多个分片"""
    chunked_docs = []
    for doc in documents:
        chunks = chunk_text(doc["page_content"])
        for chunk in chunks:
            chunked_docs.append({
                "page_content": chunk,
                "metadata": doc["metadata"]
            })
    return chunked_docs

# ========== 3. 保存到持久化 Chroma ==========
def save_to_chroma(collection_name, docs, client, embed_fn):
    """将分片保存到指定命名空间"""
    collection = client.get_or_create_collection(
        name=collection_name,
        embedding_function=embed_fn
    )

    for idx, doc in enumerate(docs):
        collection.add(
            ids=[f"{collection_name}_{idx}"],
            documents=[doc["page_content"]],
            metadatas=[doc["metadata"]]
        )

    print(f"✅ 已保存 {len(docs)} 条分片到命名空间 {collection_name}")

# ========== 主流程 ==========
if __name__ == "__main__":
    # 1. 加载香港本地数据
    hk_docs = load_json_file("hk_data.json", source_name="hk_gov")
    # 2. 加载虚构知识库
    fictional_docs = load_json_file("fictional_kb.json", source_name="fictional_kb")

    # 3. 分片
    hk_chunks = chunk_documents(hk_docs)
    fictional_chunks = chunk_documents(fictional_docs)

    # 4. 使用持久化模式初始化 Chroma 客户端
    client = chromadb.PersistentClient(path="chroma_store")  # 存储到本地文件夹 chroma_store

    # 5. 选择嵌入方式（这里用默认嵌入，可换成 HuggingFace 或 OpenAI）
    embed_fn = embedding_functions.DefaultEmbeddingFunction()

    # 6. 保存分片到两个命名空间
    save_to_chroma("hk_static", hk_chunks, client, embed_fn)
    save_to_chroma("fictional_kb", fictional_chunks, client, embed_fn)

    print("🎯 数据导入完成（已持久化到 chroma_store 文件夹）")
