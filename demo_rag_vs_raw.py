"""
对比：同一个问题，用 RAG（喂笔记）vs 不用 RAG（裸问）的差别
"""
import os
from openai import OpenAI
from rag import answer   # 复用 RAG 答案

client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"),
                base_url="https://api.deepseek.com")

question = "用户反馈登录云桌面失败，按我们的流程该怎么排查"

# ── 不用 RAG：直接裸问 ──
raw = client.chat.completions.create(
    model="deepseek-chat",
    messages=[{"role": "user", "content": question}],
    temperature=0,
).choices[0].message.content

# ── 用 RAG：基于笔记答 ──
rag = answer(question)

print("=" * 60)
print("【不用 RAG · 模型凭记忆答】")
print(raw)
print("\n" + "=" * 60)
print("【用 RAG · 基于你的笔记答】")
print(rag)
