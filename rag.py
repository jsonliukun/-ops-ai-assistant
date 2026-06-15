"""
Day 5 核心产出：运维问答助手 v1（RAG）
链路：检索相关笔记 → 拼进 prompt → 调 DeepSeek → 照着资料回答
复用：Day4 的 retriever.py（检索）+ Day1 的 DeepSeek 调用方式。
用法：python rag.py "用户登录云桌面失败怎么排查"
"""
import os
import sys
from openai import OpenAI
from retriever import build_index, search   # ← 复用 Day4 的检索内核

# ── 1. 建大模型客户端（和 Day1 一样）──
api_key = os.getenv("DEEPSEEK_API_KEY")
if not api_key:
    print("❌ 未找到 DEEPSEEK_API_KEY 环境变量（见 Day1 手册）")
    sys.exit(1)

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

# ── 2. 启动时构建一次索引（扫描 知识库/ 下所有 .md，切分+向量化）──
chunks, vectors = build_index()   # 默认扫描整个 知识库/ 文件夹


def answer(question: str, k: int = 3) -> str:
    """RAG 核心：检索 → 拼 prompt → 生成答案。"""

    # ① 检索：找最相关的 k 段笔记
    results = search(question, chunks, vectors, k=k)

    # 把检索到的几段拼成"资料"
    context = "\n\n".join(
        [f"[资料{i}] {chunk}" for i, (score, chunk) in enumerate(results, 1)]
    )

    # ② 拼 prompt：把资料和问题摆在模型面前
    user_prompt = f"""请根据下面提供的资料，回答用户的问题。

【资料】
{context}

【用户问题】
{question}

要求：
1. 根据上面的资料组织答案，给出具体、可执行的排查步骤。
2. 答案用中文，条理清晰。
"""

    messages = [
        {
            "role": "system",
            "content": "你是一个经验丰富的运维工程师助手，擅长根据给定资料给出清晰的排障步骤。",
        },
        {"role": "user", "content": user_prompt},
    ]

    # ③ 调大模型生成答案（temperature=0 求稳）
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        temperature=0,
        max_tokens=1500,
    )
    return response.choices[0].message.content


# ── 命令行入口 ──
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法：python rag.py \"你的运维问题\"")
        print("示例：python rag.py \"用户登录云桌面失败怎么排查\"")
        sys.exit(0)

    question = sys.argv[1]
    print(f"\n❓ 问题：{question}")
    print("=" * 60)

    result = answer(question)

    print(result)
    print("=" * 60)
