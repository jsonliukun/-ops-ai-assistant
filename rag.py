"""
Day 6 核心产出：不瞎编、带出处的运维问答助手 v2
在 Day5 基础上加三道安全锁：
  ① prompt 约束：只能根据资料回答，没有就说"无法回答"，绝不编造
  ② 相似度阈值兜底：检索最高分太低就直接回绝，连 API 都不调
  ③ 标注出处：回答末尾列出参考了哪几段笔记
用法：python rag.py "用户登录云桌面失败怎么排查"
"""
import os
import sys
from openai import OpenAI
from chroma_retriever import build_index,search

# ── 1. 建大模型客户端 ──
api_key = os.getenv("DEEPSEEK_API_KEY")
if not api_key:
    print("❌ 未找到 DEEPSEEK_API_KEY 环境变量（见 Day1 手册）")
    sys.exit(1)

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

# ── 2. 启动时构建一次索引 ──
collection = build_index()

# 相似度低于这个分，认为"没有相关资料"。按你的笔记实测调整（见 Day6 手册第五步）
MIN_SCORE = 0.35

# ── 3. 第一道锁：把"防瞎编"的规矩写进 system prompt ──
SYSTEM_PROMPT = """你是一个严谨的运维知识助手。你必须严格遵守以下规则：
1. 只能根据【资料】里的内容回答，禁止使用资料之外的任何知识。
2. 如果【资料】里没有足够信息回答用户的问题，就明确回答"根据现有笔记，我无法回答这个问题"，
   绝对不要编造、猜测或用通用常识硬凑答案。
3. 回答要具体、可执行，条理清晰，用中文。
"""


def answer(question: str, k: int = 3) -> str:
    """RAG v2：检索 → 阈值兜底 → 带约束的 prompt → 生成 → 附上出处。"""

    # ① 检索：找最相关的 k 段笔记
    results = search(question, collection, k=k)

    # ── 第二道锁：相似度阈值兜底 ──
    #    最高分都低于阈值 = 压根没相关资料，直接回绝，连 API 都不调（省钱 + 杜绝瞎编）
    top_score = results[0][0] if results else 0
    if top_score < MIN_SCORE:
        return (f"根据现有笔记，我没有找到与「{question}」相关的资料，无法回答。\n"
                f"（最相关的一段相似度仅 {top_score:.2f}，低于阈值 {MIN_SCORE}）")

    # 把检索到的几段拼成"资料"，编号方便引用
    context = "\n\n".join(
        [f"[资料{i}] {chunk}" for i, (score, chunk) in enumerate(results, 1)]
    )

    # ② 拼 prompt（资料 + 问题）
    user_prompt = f"""请严格根据下面提供的资料，回答用户的问题。

【资料】
{context}

【用户问题】
{question}
"""

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    # ③ 调大模型生成答案
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        temperature=0,
        max_tokens=1500,
    )
    ai_answer = response.choices[0].message.content

    # ── 第三道锁：在答案末尾标注出处（取每段的标题行）──
    sources = []
    for i, (score, chunk) in enumerate(results, 1):
        # 每段第一行就是它的标题，如 "### 7.1 用户无法登录"
        heading = chunk.split("\n")[0].lstrip("# ").strip()
        sources.append(f"  [资料{i}] {heading}（相似度 {score:.2f}）")
    citation = "\n".join(sources)

    return f"{ai_answer}\n\n{'─' * 50}\n📎 参考来源：\n{citation}"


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
