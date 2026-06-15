"""
Day 4 核心产出：语义检索内核（整个项目的心脏）
流程：切分笔记 → 批量向量化 → 输入问题返回最相关的 top-k 段
复用 Day3 的 embed.py（共用同一个已加载的模型）。
"""
import os
import re
import glob
from embed import model, cosine_similarity   # ← 复用 Day3 加载好的模型

# bge 模型官方推荐：给"查询"加这个前缀，检索更准
QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："
KB_DIR = "知识库"   # 知识库文件夹（里面所有 .md 都会被索引）


def chunk_markdown(md_text: str) -> list[str]:
    """
    把 markdown 按二级(##)和三级(###)标题切成若干段。
    - #### 及更深的标题不单独切，跟着上级 ### 走（避免切太碎）
    - 代码块里的 bash 注释是单个 #，不会被误切
    """
    # #{2,3} 只匹配恰好 2 或 3 个井号 + 空格；单个 # 和 #### 都不会触发切割
    parts = re.split(r"\n(?=#{2,3} )", md_text.strip())
    # 去掉空段，前后空白也清理掉
    chunks = [p.strip() for p in parts if p.strip()]
    return chunks


def build_index(kb_dir: str = KB_DIR):
    """
    读取 kb_dir 下所有 .md 文件 → 切分 → 批量算向量。
    返回 (chunks, vectors)：段落文本列表 + 对应的向量。
    """
    md_files = glob.glob(os.path.join(kb_dir, "*.md"))
    if not md_files:
        raise FileNotFoundError(f"{kb_dir}/ 下没有找到任何 .md 文件")

    chunks = []
    for path in md_files:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        file_chunks = chunk_markdown(text)
        chunks.extend(file_chunks)
        print(f"  📄 {os.path.basename(path)}：切出 {len(file_chunks)} 段")

    print(f"📚 共 {len(md_files)} 个文件、{len(chunks)} 段，正在批量向量化……")
    # 批量编码（笔记段落不加前缀）
    vectors = model.encode(chunks, normalize_embeddings=True)
    print("✅ 索引构建完成！")
    return chunks, vectors


def search(query: str, chunks: list[str], vectors, k: int = 3):
    """
    输入问题，返回最相关的 top-k 段。
    返回 [(相似度, 段落文本), ...]，按相似度从高到低。
    """
    # 查询加前缀后编码
    q_vec = model.encode(QUERY_PREFIX + query, normalize_embeddings=True)

    # 算问题和每一段的相似度
    scored = []
    for chunk, vec in zip(chunks, vectors):
        score = cosine_similarity(q_vec, vec)
        scored.append((score, chunk))

    # 按相似度从高到低排，取前 k 个
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]


# ── 模块自测：直接 python retriever.py 时跑 ──
if __name__ == "__main__":
    chunks, vectors = build_index()   # 默认扫描整个 知识库/ 文件夹

    question = "用户登录云桌面失败怎么排查"
    print(f"\n❓ 问题：{question}")
    print("=" * 60)

    results = search(question, chunks, vectors, k=3)
    for i, (score, chunk) in enumerate(results, 1):
        # 只显示每段的标题行，方便看
        title = chunk.split("\n")[0]
        print(f"\n【Top {i}】相似度 {score:.3f}  {title}")
        # 段落可能很长，预览前 200 字
        preview = chunk[:200] + ("……" if len(chunk) > 200 else "")
        print(preview)
        print("-" * 60)
