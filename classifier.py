"""
Day 2 核心产出：软件判定模块（结构化 JSON 输出）
核心函数：classify(software_name) -> dict
设计原则：只干一件事、输入输出明确、可被其他文件 import 复用。
"""
import os
import json
from openai import OpenAI

# ── 在 import 区加上 ──
CACHE_FILE = "ai_cache.json"


def _load_cache() -> dict:
    """读本地缓存，文件不存在就返回空字典。"""
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_cache(cache: dict):
    """把缓存写回磁盘。"""
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

# ── 1. 模块加载时建好客户端（一个模块共用一个 client）──
api_key = os.getenv("DEEPSEEK_API_KEY")
if not api_key:
    raise RuntimeError(
        "未找到 DEEPSEEK_API_KEY 环境变量。"
        "请先设置后重启终端（见 Day1 手册第二步）。"
    )

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

# ── 2. 把"格式要求"写死在 system prompt 里 ──
#    注意：用了 json_object 模式，prompt 里必须出现 "json" 这个词
SYSTEM_PROMPT = """你是一个企业软件资产合规判定助手。
用户给你一个软件名称，你要判断它的类别、版权性质和合规风险。

只返回一个 JSON 对象，不要任何解释文字、不要 markdown 代码块。
JSON 必须包含以下字段：
- name:       软件名称（字符串，原样回填）
- category:   软件类别（如：办公协同/开发工具/设计软件/系统工具/娱乐 等）
- license:    版权性质（只能是：免费 / 收费 / 开源 / 未知 之一）
- risk_level: 合规风险等级（只能是：高 / 中 / 低 之一）
- reason:     判定理由（一句话，简洁说明为什么是这个风险等级）

示例输出：
{"name":"钉钉","category":"办公协同","license":"免费","risk_level":"低","reason":"阿里官方出品，企业常用，无版权风险"}
"""
def classify(software_name: str, use_cache: bool = True) -> dict:
    """输入软件名，返回结构化判定。use_cache=True 时优先用本地缓存。"""
    cache = _load_cache()

    # ── 命中缓存：直接返回，不调 API ──
    if use_cache and software_name in cache:
        result = dict(cache[software_name])   # ← 浅拷贝，不污染缓存里的原始数据
        result["_from_cache"] = True
        result["_tokens"] = 0                # ← 缓存命中，本次没花 token
        return result

    # ── 未命中：照常调 API ──
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"请判定这个软件：{software_name}"},
    ]
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        temperature=0,
        response_format={"type": "json_object"},
        max_tokens=500,
    )
    result = json.loads(response.choices[0].message.content)
    if response.usage:
        result["_tokens"] = response.usage.total_tokens
    result["_from_cache"] = False

    # ── 存进缓存时，只存判定结果本身，不存元数据（_tokens/_from_cache）──
    clean_result = {k: v for k, v in result.items()
                    if not k.startswith("_")}
    cache[software_name] = clean_result
    _save_cache(cache)

    return result

if __name__ == "__main__":
    print(json.dumps(classify("钉钉"), ensure_ascii=False, indent=2))
