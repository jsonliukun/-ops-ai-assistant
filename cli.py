"""
Day 2 核心产出：命令行入口
用法：python cli.py 钉钉
      python cli.py "Adobe Photoshop"
"""
import sys
import json
from classifier import classify   # ← 复用第二步写的模块


def main():
    if len(sys.argv) < 2:
        print("用法：python cli.py <软件名>")
        print("示例：python cli.py 钉钉")
        sys.exit(0)

    software_name = sys.argv[1]
    print(f"\n🔍 正在判定：{software_name}")
    print("-" * 50)

    try:
        result = classify(software_name)
    except Exception as e:
        print(f"❌ 判定失败：{e}")
        sys.exit(1)

    # ── 给人看的友好展示 ──
    risk = result.get("risk_level", "未知")
    emoji = {"高": "🔴", "中": "🟡", "低": "🟢"}.get(risk, "⚪")

    print(f"软件名称：{result.get('name')}")
    print(f"软件类别：{result.get('category')}")
    print(f"版权性质：{result.get('license')}")
    print(f"风险等级：{emoji} {risk}")
    print(f"判定理由：{result.get('reason')}")
    print("-" * 50)
    if result.get("_from_cache"):
        print("💾 来自缓存（0 token 消耗）")
    elif "_tokens" in result:
        print(f"📊 本次消耗：{result['_tokens']} tokens")


if __name__ == "__main__":
    main()
