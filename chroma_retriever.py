"""
Day 7 核心产出：Chroma 向量库版检索内核
接口与原 retriever.py 几乎一致，rag.py 只需改 3 处即可切换。
特点：向量持久化、秒级加载、支持增量添加（新增笔记只编码新段落）。
关键：复用 embed.py 已加载的 bge 模型，不连网、不重复下载。
"""
import os
import re
import glob
import chromadb
from chromadb import EmbeddingFunction
from embed import model   # ← 复用 Day3 已加载好的 bge 模型（离线）

# ── 常量 ──
KB_DIR = "知识库"
CHROMA_DB_DIR = "./chroma_db"       # Chroma 持久化目录（数据存这里）
COLLECTION_NAME = "ops_knowledge"   # collection 名称
QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："


# ── 自定义 embedding function：继承 Chroma 基类，覆写 name + __call__ ──
class BgeEmbeddingFunction(EmbeddingFunction):
    def name(self):
        return "bge-small-zh-v1.5"

    def __call__(self, input):
        embeddings = model.encode(input, normalize_embeddings=True)
        return embeddings.tolist()


# ── Chroma 客户端（模块加载时创建一次，全模块共用）──
chroma_client = chromadb.PersistentClient(path=CHROMA_DB_DIR)


def chunk_markdown(md_text: str) -> list[str]:
    """按 ## 和 ### 标题切分（同 Day4 原版逻辑，完全不变）。"""
    parts = re.split(r"\n(?=#{2,3} )", md_text.strip())
    return [p.strip() for p in parts if p.strip()]


def build_index(kb_dir: str = KB_DIR, force_rebuild: bool = False):
    """
    构建/加载 Chroma 索引。
    - 首次运行：读取 kb_dir 下所有 .md → 切分 → 编码 → 存入 Chroma
    - 之后运行：直接从 chroma_db/ 加载（秒级）
    - force_rebuild=True：强制重建（笔记有改动时用）

    返回 Chroma collection 对象。
    """
    collection = chroma_client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=BgeEmbeddingFunction(),
    )

    # 如果 collection 里已经有数据且不强制重建，直接返回（持久化生效！）
    if collection.count() > 0 and not force_rebuild:
        print(f"📂 从 chroma_db/ 加载已有索引（{collection.count()} 段），秒级就绪 ✅")
        return collection

    # ── 否则：从头构建索引 ──
    md_files = glob.glob(os.path.join(kb_dir, "*.md"))
    if not md_files:
        raise FileNotFoundError(f"{kb_dir}/ 下没有找到任何 .md 文件")

    # 清空旧数据（如果有）
    if collection.count() > 0:
        all_ids = collection.get()["ids"]
        if all_ids:
            collection.delete(ids=all_ids)

    documents = []
    ids = []
    metadatas = []

    for path in md_files:
        filename = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        chunks = chunk_markdown(text)

        for i, chunk in enumerate(chunks):
            # 取每段第一行作为标题
            heading = chunk.split("\n")[0].lstrip("# ").strip()
            documents.append(chunk)
            ids.append(f"{filename}::{i}")        # 唯一 ID：文件名+序号
            metadatas.append({
                "source": filename,
                "heading": heading,
                "chunk_index": i,
            })

        print(f"  📄 {filename}：切出 {len(chunks)} 段")

    print(f"📚 共 {len(documents)} 段，正在批量编码并存入 Chroma……")

    collection.add(
        documents=documents,
        ids=ids,
        metadatas=metadatas,
    )

    print(f"✅ 索引已构建并持久化到 {CHROMA_DB_DIR}/（{collection.count()} 段）")
    return collection


def search(query: str, collection, k: int = 3):
    """
    Chroma 版检索。
    返回 [(相似度, 段落文本), ...]，格式和原版 retriever.py 完全一样！
    """
    results = collection.query(
        query_texts=[QUERY_PREFIX + query],
        n_results=k,
    )

    # Chroma 返回的 distances 默认是"距离"（越小越相关），
    # 用 cosine embedding 时会自动归一化，转成"相似度"
    output = []
    for text, distance in zip(results["documents"][0], results["distances"][0]):
        # distance 范围 [0, 2]，转成相似度（1 - distance/2 → 范围 [0, 1]）
        score = 1.0 - distance / 2.0
        output.append((score, text))

    return output


# ── 模块自测 ──
if __name__ == "__main__":
    collection = build_index()

    question = "用户登录云桌面失败怎么排查"
    print(f"\n❓ 问题：{question}")
    print("=" * 60)

    results = search(question, collection, k=3)
    for i, (score, chunk) in enumerate(results, 1):
        title = chunk.split("\n")[0]
        print(f"\n【Top {i}】相似度 {score:.3f}  {title}")
        preview = chunk[:200] + ("……" if len(chunk) > 200 else "")
        print(preview)
        print("-" * 60)
