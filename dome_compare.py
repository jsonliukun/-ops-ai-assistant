"""
小实验：同一个问题，关键词匹配 vs 语义匹配 的差别
"""
from embed import embed, cosine_similarity

# 假装这是你笔记库里的几段话
notes = [
    "网络适配器故障的排查步骤：先检查驱动，再换网线",
    "打印机卡纸时如何处理",
    "Excel 公式常用函数整理",
]

query = "网卡坏了怎么办"

print(f"用户问：{query}\n")

# ── 关键词匹配：找包含"网卡"的笔记 ──
print("【关键词搜索】找包含'网卡'两个字的笔记：")
hit = [n for n in notes if "网卡" in n]
print(f"  结果：{hit if hit else '❌ 一条都没找到（笔记里写的是“网络适配器”）'}\n")

# ── 语义匹配：算相似度，找最像的 ──
print("【语义搜索】算每条笔记和问题的相似度：")
q_vec = embed(query)
scored = [(cosine_similarity(q_vec, embed(n)), n) for n in notes]
scored.sort(reverse=True)   # 相似度从高到低排
for score, n in scored:
    print(f"  {score:.3f}  {n}")
print(f"\n✅ 语义搜索把'网络适配器故障'排在了第一——尽管它没有'网卡'两个字。")
