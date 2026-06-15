"""
Day 1 核心产出：命令行单轮对话脚本
用法：python ask.py "电脑连不上网怎么排查？"
"""
import os
import sys
from openai import OpenAI

# ── 1. 从环境变量读密钥 ──
api_key = os.getenv("DEEPSEEK_API_KEY")
if not api_key:
    print("❌ 错误：未找到 DEEPSEEK_API_KEY 环境变量")
    print("   请先设置：PowerShell 管理员运行 →")
    print('   [System.Environment]::SetEnvironmentVariable("DEEPSEEK_API_KEY","sk-xxx","User")')
    print("   然后重启终端。")
    sys.exit(1)

# ── 2. 创建客户端（改 base_url 指向 DeepSeek）──
client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com",  # ← 关键！DeepSeek 用这个地址
)

# ── 3. 从命令行获取问题 ──
if len(sys.argv) < 2:
    print("用法：python ask.py \"你的问题\"")
    print("示例：python ask.py \"ping不通网关怎么办\"")
    sys.exit(0)

question = sys.argv[1]

# ── 4. 构造消息列表 ──
messages = [
    {
        "role": "system",
        "content": (
            "你是一个经验丰富的运维工程师助手。"
            "回答要简洁、具体、给出可执行的排查步骤。"
            "用中文回答。"
        ),
    },
    {"role": "user", "content": question},
]

# ── 5. 调用 API ──
print(f"\n🤔 问题：{question}")
print("-" * 50)

try:
    response = client.chat.completions.create(
        model="deepseek-chat",   # DeepSeek 的对话模型
        messages=messages,
        temperature=1.5,           # 0 = 稳定输出，做判定/问答都推荐用 0
        max_tokens=2000,         # 最多返回 2000 token（够用）
    )

    # ── 6. 提取并打印回复 ──
    answer = response.choices[0].message.content
    print(answer)
    print("-" * 50)

    # ── 7. 打印 token 用量（帮你建立"花钱"的体感）──
    usage = response.usage
    if usage:
        print(f"\n📊 Token 用量：输入 {usage.prompt_tokens} + 输出 {usage.completion_tokens} "
              f"= 共 {usage.total_tokens} tokens")

except Exception as e:
    print(f"❌ API 调用失败：{e}")
    sys.exit(1)
