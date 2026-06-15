"""
Day 3 核心产出：算两句话的语义相似度
用法：python similarity.py "网卡坏了" "网络适配器故障"
"""
import sys
from embed import embed, cosine_similarity   # ← 复用第三步的模块


def main():
    if len(sys.argv) < 3:
        print("用法：python similarity.py \"句子A\" \"句子B\"")
        print("示例：python similarity.py \"网卡坏了\" \"网络适配器故障\"")
        sys.exit(0)

    sentence_a = sys.argv[1]
    sentence_b = sys.argv[2]

    # 两句话各自变成向量
    vec_a = embed(sentence_a)
    vec_b = embed(sentence_b)

    # 算余弦相似度
    score = cosine_similarity(vec_a, vec_b)

    print("-" * 50)
    print(f"句子 A：{sentence_a}")
    print(f"句子 B：{sentence_b}")
    print(f"语义相似度：{score:.4f}")

    # 给个直观判断
    if score > 0.8:
        print("判断：🟢 非常像（基本是一个意思）")
    elif score > 0.6:
        print("判断：🟡 比较相关")
    else:
        print("判断：🔴 关系不大")
    print("-" * 50)


if __name__ == "__main__":
    main()
