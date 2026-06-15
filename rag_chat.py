"""
Day 5 进阶：交互式 RAG 问答（连续提问，输入 q 退出）
"""
from rag import answer   # 复用 RAG 核心

print("=" * 60)
print("🤖 运维问答助手 v1 · 基于你的笔记回答")
print("   输入问题，输入 q 退出")
print("=" * 60)

while True:
    question = input("\n🧑 你：").strip()
    if not question:
        continue
    if question.lower() in ("q", "quit", "exit", "退出"):
        print("👋 再见！")
        break

    print("🔍 检索中……")
    try:
        result = answer(question)
        print(f"\n🤖 助手：{result}")
    except Exception as e:
        print(f"❌ 出错：{e}")
