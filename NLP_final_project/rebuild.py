import os
import json
import shutil
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

# ===== 参数设置 =====
CHROMA_PATH = "chroma_store"
HK_STATIC_FILE = "hk_data.json"
FICTIONAL_KB_FILE = "fictional_kb.json"

# ===== 使用更强的中文嵌入模型 =====
# 第一次运行会下载模型文件（约 400MB），需要网络
embedding_func = SentenceTransformerEmbeddingFunction(model_name="BAAI/bge-large-zh")

# ===== 删除旧库，保证干净重建 =====
if os.path.exists(CHROMA_PATH):
    print(f"🗑 删除旧向量库: {CHROMA_PATH}")
    shutil.rmtree(CHROMA_PATH)

# ===== 初始化 Chroma 持久化客户端 =====
client = chromadb.PersistentClient(path=CHROMA_PATH)

# 创建集合（命名空间）
hk_collection = client.create_collection(
    name="hk_static",
    embedding_function=embedding_func
)
fictional_collection = client.create_collection(
    name="fictional_kb",
    embedding_function=embedding_func
)

# ===== JSON 数据加载函数 =====
def load_json(file_path):
    """加载 JSON 数据文件"""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"{file_path} 不存在！请检查数据路径。")
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)

# ===== 添加数据到集合 =====
def add_documents(collection, data_list, prefix):
    """将数据添加到向量库中"""
    for idx, item in enumerate(data_list):
        doc_id = f"{prefix}_{idx:04d}"
        # 拼接 Title 和 Content 作为向量文本（供 embedding 使用）
        embed_text = f"{item['title']} {item['content']}"
        collection.add(
            ids=[doc_id],
            documents=[embed_text],  # 为向量生成的文本
            metadatas=[{
                "title": item.get("title"),
                "content": item.get("content"),      # ✅ 保存原文，检索时直接可用
                "category": item.get("category"),
                "validity": item.get("validity"),
                "confidence": item.get("confidence")
            }]
        )
    print(f"✅ {prefix} 已添加 {len(data_list)} 条数据到向量库。")

# ===== 主入口 =====
def main():
    print("🚀 开始重建向量库，使用嵌入模型: BAAI/bge-large-zh")

    hk_data = load_json(HK_STATIC_FILE)
    fictional_data = load_json(FICTIONAL_KB_FILE)

    add_documents(hk_collection, hk_data, prefix="hk")
    add_documents(fictional_collection, fictional_data, prefix="fictional")

    print("🎉 重建完成，向量库已保存到:", CHROMA_PATH)

if __name__ == "__main__":
    main()
