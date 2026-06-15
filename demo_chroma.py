"""
Chroma 最小验证：创建集合 → 添加文档 → 查询
跑完确认 Chroma 正常工作后删除即可。
关键：不用 Chroma 自带的 SentenceTransformerEmbeddingFunction（会连 HuggingFace 下载），
而是复用我们 embed.py 里已经加载好的本地模型。
"""
import chromadb
from embed import model   # ← 复用 Day3 已加载好的 bge 模型（离线）

# 自定义 embedding function，继承 Chroma 基类，覆写 name + __call__
from chromadb import EmbeddingFunction

class BgeEmbeddingFunction(EmbeddingFunction):
    def name(self):
        return "bge-small-zh-v1.5"

    def __call__(self, input):
        embeddings = model.encode(input, normalize_embeddings=True)
        return embeddings.tolist()

# ① 创建客户端（持久化模式，数据存进 chroma_db/ 目录）
client = chromadb.PersistentClient(path="./chroma_db")

# ② 创建一个 collection（用我们自己的 embedding function）
collection = client.get_or_create_collection(
    name="demo",
    embedding_function=BgeEmbeddingFunction(),
)

# ③ 添加几条文档
collection.add(
    documents=[
        "网络适配器故障排查：先检查驱动，再换网线",
        "打印机卡纸时如何处理：打开前盖，取出硒鼓",
        "DNS 配置问题：把 DNS 改成 8.8.8.8",
    ],
    ids=["doc-1", "doc-2", "doc-3"],  # 每条文档的唯一 ID
)

# ④ 查询：找和"网卡坏了"最相关的文档
results = collection.query(
    query_texts=["网卡坏了怎么办"],
    n_results=2,  # 返回前 2 名
)

print("=" * 60)
print("查询：网卡坏了怎么办")
for i, (doc_id, distance, text) in enumerate(zip(
    results["ids"][0], results["distances"][0], results["documents"][0]
)):
    # Chroma 默认返回的是"距离"（越小越相关），但用 cosine 时会自动转
    print(f"\nTop {i+1}：{doc_id}（距离 {distance:.3f}）")
    print(f"  {text}")
print("=" * 60)

# ⑤ 关掉再跑一次 —— 验证持久化
print("\n💡 再跑一次 demo_chroma.py，看是不是秒出（不再重复编码）")
