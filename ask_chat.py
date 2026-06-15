"""
Day 1 进阶产出：命令行多轮对话脚本
用法：python ask_chat.py
      然后逐行输入问题，输入 q 退出
"""
import os
import sys
from openai import OpenAI

# ── 1. 读取密钥 ──
api_key = os.getenv("DEEPSEEK_API_KEY")
if not api_key:
    print("❌ 未找到 DEEPSEEK_API_KEY 环境变量")
    sys.exit(1)

# ── 2. 创建客户端 ──
client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

# ── 3. 初始化 messages，system 在最前面 ──
messages = [
    {
        "role": "system",
        "content": (
            "你是一个运维工程师助手，回答简洁、具体、可执行。"
            "记住之前的对话内容，可以根据上下文理解用户的后续问题。"
        ),
    }
]

print("=" * 60)
print("🤖 运维助手 · 多轮对话模式")
print("   输入你的问题，AI 会记住之前的对话")
print("   输入 q 或 quit 退出")
print("=" * 60)

# ── 4. 对话循环 ──
while True:
    # 获取用户输入
    user_input = input("\n🧑 你：").strip()
    if not user_input:
        continue
    if user_input.lower() in ("q", "quit", "exit", "退出"):
        print("👋 再见！")
        break

    # 把用户消息追加到 messages
    messages.append({"role": "user", "content": user_input})

    # 调用 API（把整个 messages 历史发过去）
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,   # ← 关键：每次都带完整历史
            temperature=0,
            max_tokens=2000,
        )

        answer = response.choices[0].message.content
        print(f"\n🤖 AI：{answer}")

        # 把 AI 的回复也追加到 messages（下次对话时带上）
        messages.append({"role": "assistant", "content": answer})

    except Exception as e:
        print(f"\n❌ 调用失败：{e}")
        # 把刚才失败的用户消息移除，避免历史污染
        messages.pop()
