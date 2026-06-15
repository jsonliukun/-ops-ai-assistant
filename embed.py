"""
Day 3 核心产出：本地中文 Embedding 模块
核心函数：
    embed(text)            -> 把一句话变成向量（numpy 数组）
    cosine_similarity(a, b)-> 算两个向量的余弦相似度
设计原则：模型只加载一次，函数可被其他文件 import 复用。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")   # ← Windows 终端默认 GBK，emoji 会崩，强制 UTF-8

import numpy as np
from sentence_transformers import SentenceTransformer

# ── 1. 模块加载时，把模型读进内存（只读一次，全模块共用）──
#    首次运行会下载约 95MB 模型，之后从本地缓存读，离线可用。
print("⏳ 正在加载本地 Embedding 模型 bge-small-zh-v1.5（首次会下载）……")


def _load_model():
    """优先用魔搭(ModelScope，国内稳)下载，连不上再退回 HuggingFace 镜像。"""
    try:
        from modelscope import snapshot_download
        # 魔搭把模型下到本地，返回本地路径，再交给 SentenceTransformer 加载
        model_dir = snapshot_download("AI-ModelScope/bge-small-zh-v1.5")
        return SentenceTransformer(model_dir)
    except Exception as e:
        print(f"⚠️  魔搭加载失败（{e}），尝试 HuggingFace 镜像……")
        return SentenceTransformer("BAAI/bge-small-zh-v1.5")


model = _load_model()
print("✅ 模型加载完成！")


def embed(text: str) -> np.ndarray:
    """把一句话变成一个 512 维向量（numpy 数组）。"""
    # normalize_embeddings=True：把向量归一化成长度 1，
    # 这样之后算余弦相似度可以直接点乘，更稳。
    vector = model.encode(text, normalize_embeddings=True)
    return vector


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """算两个向量的余弦相似度。已归一化的向量，点乘就是余弦相似度。"""
    return float(np.dot(a, b))


# ── 模块自测：直接 python embed.py 时跑这段 ──
if __name__ == "__main__":
    text = "网卡坏了"
    v = embed(text)

    print(f"\n句子：{text}")
    print(f"向量维度：{len(v)}")                    # 应该是 512
    print(f"向量前 10 个数字：{v[:10]}")             # 看看它长什么样
    print(f"向量长度（模）：{np.linalg.norm(v):.4f}")  # 归一化后应≈1.0
