



# Day 2 · 执行手册 — 重构判定脚本 + 吃透结构化输出

> **目标：** 把 Day1 那种「打印一段话」的脚本，升级成「返回程序能直接用的 JSON」的可复用模块。
> **核心理念：** 让模型**只返回 JSON**，你的程序才能用它的结果。靠的是在 prompt 里把格式写死 + `temperature=0`。

---

## 📋 今日任务清单

| # | 任务 | 类型 | 预计耗时 |
|---|------|------|----------|
| 1 | 理解核心概念：为什么要结构化输出 | 📖 学习 | 20 min |
| 2 | 写 `classifier.py`：核心判定模块（输入软件名 → 返回 JSON） | 🛠 动手 | 50 min |
| 3 | 写 CLI 入口：命令行调用 `classifier.py` | 🛠 动手 | 20 min |
| 4 | 进阶：加缓存（`ai_cache.json`），理解"缓存怎么省钱" | 🔵 可选 | 40 min |
| 5 | 进阶：失败重试兜底 | 🔵 可选 | 20 min |
| 6 | 推送到 GitHub | 🛠 动手 | 10 min |
| — | **总计** | | **~2.5h** |

---

## 🧠 第一步：核心概念速记（先看懂，不动手）

### 1. 为什么 Day1 的脚本"不够用"？

Day1 的 `ask.py` 返回的是**一段给人看的自然语言**：

```
🤔 问题：钉钉是什么软件？
--------------------------------------------------
钉钉是阿里巴巴出品的企业办公协同软件，主要用于即时通讯、考勤打卡……
```

人能看懂，但**程序读不懂**。你没法用代码判断"它是不是高风险软件"——因为答案藏在一段散文里。

如果你想让程序自动处理 1000 个软件名，你需要的是这样的**结构化数据**：

```json
{
  "name": "钉钉",
  "category": "办公协同",
  "license": "免费",
  "risk_level": "低",
  "reason": "阿里官方出品，企业常用，无版权风险"
}
```

这样你的代码就能写 `if result["risk_level"] == "高": 报警`。**这就是结构化输出的全部意义——把 AI 接进自动化流程。**

### 2. 怎么让模型"只吐 JSON"？两个开关

```
你（开发者）                              大模型
    │                                       │
    │  ① system prompt 把格式写死：          │
    │    "只返回 JSON，字段为                 │   ┌──────────────────────────┐
    │     name/category/license/...          │──▶│ 1. 看到"只返回 JSON"      │
    │     不要任何解释文字"                   │   │ 2. 看到 response_format   │
    │                                        │   │    强制 JSON 模式          │
    │  ② response_format={"type":            │   │ 3. 生成纯 JSON 字符串      │
    │       "json_object"}                   │   └──────────────────────────┘
    │                                        │
    │  ◀──── {"name":"钉钉","risk_level":"低"...}
    │                                        │
    │  ③ 你用 json.loads() 解析成 dict        │
```

| 开关 | 作用 | 不可省吗 |
|------|------|---------|
| **system prompt 写死格式** | 告诉模型要哪些字段、不要废话 | ✅ 必须 |
| **`response_format={"type":"json_object"}`** | API 层面强制只输出合法 JSON | 强烈建议 |
| **`temperature=0`** | 保证同一个软件每次判定结果一致 | ✅ 必须 |

> ⚠️ **坑：** 用了 `response_format=json_object` 时，DeepSeek 要求你的 prompt 里**必须出现 "json" 这个词**，否则报错。所以 system prompt 里一定要写明"返回 JSON"。

### 3. 什么叫"把脚本拆成干净模块"？

Day1 的 `ask.py` 把"读 key、建客户端、调 API、打印"全堆在一个文件里，从上到下一口气跑完。这叫**脚本（script）**。

今天我们要拆成**模块（module）**：

```
脚本思维（Day1）                  模块思维（Day2）
─────────────                    ─────────────
ask.py                           classifier.py
  ↓ 从上跑到下                      def classify(name) -> dict   ← 一个可复用的函数
  ↓ 只能命令行用                    其他文件可以 import 它
  ↓ 改一处动全身                    cli.py 调用它、未来的 web 也能调用它
```

**判断标准：** 一个函数只干一件事，输入明确、输出明确，别的文件能 `from classifier import classify` 直接用。这是 Day5 把它接进 RAG、Day8 接进网页的前提。

### 4. 缓存为什么省钱？（进阶预习）

同一个软件名（比如"钉钉"）你可能查很多次。每次都调 API = 每次都花 token = 花钱 + 慢。

**缓存的思路：** 查过的结果存进一个本地 `ai_cache.json`，下次先查本地，命中就直接返回，**不调 API**。

```
第一次查"钉钉" → 没缓存 → 调 API（花钱）→ 存进 cache
第二次查"钉钉" → 命中缓存 → 直接返回（0 花费、0 等待）
```

---

## 🛠 第二步：写 classifier.py（今日核心产出）

### 2.1 完整代码

创建 `classifier.py`，复制以下代码：

```python
"""
Day 2 核心产出：软件判定模块（结构化 JSON 输出）
核心函数：classify(software_name) -> dict
设计原则：只干一件事、输入输出明确、可被其他文件 import 复用。
"""
import os
import json
from openai import OpenAI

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


def classify(software_name: str) -> dict:
    """
    输入一个软件名，返回结构化判定结果（dict）。
    这是本模块对外暴露的唯一核心函数。
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"请判定这个软件：{software_name}"},
    ]

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        temperature=0,                              # 判定必须稳定可复现
        response_format={"type": "json_object"},    # ← 强制只输出合法 JSON
        max_tokens=500,
    )

    raw = response.choices[0].message.content

    # ── 把 JSON 字符串解析成 Python dict ──
    result = json.loads(raw)

    # 顺手记一下这次花了多少 token（建立花钱体感）
    if response.usage:
        result["_tokens"] = response.usage.total_tokens

    return result


# ── 模块自测：直接 python classifier.py 时跑这段，被 import 时不跑 ──
if __name__ == "__main__":
    print(json.dumps(classify("钉钉"), ensure_ascii=False, indent=2))
```

### 2.2 跑起来！

```bash
# 激活 venv
source venv/Scripts/activate

# 直接运行模块的自测
python classifier.py
```

应该看到类似输出（**注意：这是程序能直接用的 JSON，不是散文**）：

```json
{
  "name": "钉钉",
  "category": "办公协同",
  "license": "免费",
  "risk_level": "低",
  "reason": "阿里官方出品，企业常用，无版权风险",
  "_tokens": 213
}
```

> 🧠 **核心领悟：** `if __name__ == "__main__"` 这行是模块和脚本的分界线——直接 `python classifier.py` 会跑自测；别的文件 `import classifier` 时这段**不会执行**。这就是"可复用模块"的标志。

---

## 🛠 第三步：写 CLI 入口

把"命令行交互"和"判定逻辑"分开。`classifier.py` 只管判定，`cli.py` 只管命令行。

### 3.1 完整代码

创建 `cli.py`：

```python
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
    if "_tokens" in result:
        print(f"📊 本次消耗：{result['_tokens']} tokens")


if __name__ == "__main__":
    main()
```

### 3.2 测试 CLI

```bash
# 低风险
python cli.py 钉钉

# 高风险（盗版常见）
python cli.py "Adobe Photoshop"

# 系统工具
python cli.py "Everything"

# 故意试个生僻的，看它怎么处理"未知"
python cli.py "某不存在的软件XYZ"
```

> 🧠 **为什么要分成两个文件？** `classifier.py` 是"引擎"，`cli.py` 是"方向盘"。Day8 做网页时，网页直接调 `classify()` 这个引擎就行，不用动命令行那套。**判定逻辑写一次，到处复用。**

---

## 🔵 第四步（进阶）：加缓存，理解"缓存怎么省钱"

### 4.1 思路

在调 API **之前**先查本地 `ai_cache.json`：
- **命中**（查过）→ 直接返回，不调 API（省钱省时间）
- **未命中**（没查过）→ 调 API，把结果存进缓存，下次就有了

### 4.2 改造 classifier.py

在 `classifier.py` 顶部加缓存读写逻辑，并改造 `classify` 函数：

```python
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
```

然后把 `classify` 函数改成**先查缓存**：

```python
def classify(software_name: str, use_cache: bool = True) -> dict:
    """输入软件名，返回结构化判定。use_cache=True 时优先用本地缓存。"""
    cache = _load_cache()

    # ── 命中缓存：直接返回，不调 API ──
    if use_cache and software_name in cache:
        result = cache[software_name]
        result["_from_cache"] = True   # 标记一下，方便你看出有没有省钱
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

    # ── 存进缓存，下次就不花钱了 ──
    cache[software_name] = result
    _save_cache(cache)

    return result
```

### 4.3 验证省钱效果

```bash
# 第一次查：会调 API（_from_cache=False，有 _tokens）
python cli.py 钉钉

# 第二次查同一个：命中缓存（_from_cache=True，秒回、0 花费）
python cli.py 钉钉
```

打开生成的 `ai_cache.json` 看一眼，你会看到查过的软件都存在里面。

> ⚠️ **别忘了把缓存加进 `.gitignore`！** 缓存是"生成出来的"，不进 git。在 `.gitignore` 里确认有 `ai_cache.json` 或 `*.json`（Day1 的 .gitignore 已经排除了 `*.json`，那就不用动）。

> 🧠 **"缓存怎么省钱"一句话：** 把"问过的答案"存在本地，重复的问题直接读本地、不调 API。在批量处理（比如查一张几百行的软件资产表，里面很多重复软件名）时，缓存能把 API 调用次数砍掉一大半——**省的是真金白银的 token 费**。

---

## 🔵 第五步（进阶）：失败重试兜底

API 偶尔会抽风（网络抖动、限流）。一次失败就崩掉不专业，正确做法是**重试几次**。

在 `classifier.py` 里包一层重试：

```python
import time

def classify(software_name: str, use_cache: bool = True, max_retries: int = 3) -> dict:
    cache = _load_cache()
    if use_cache and software_name in cache:
        result = cache[software_name]
        result["_from_cache"] = True
        return result

    last_error = None
    for attempt in range(1, max_retries + 1):
        try:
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

            cache[software_name] = result
            _save_cache(cache)
            return result

        except Exception as e:
            last_error = e
            print(f"⚠️  第 {attempt} 次失败：{e}，准备重试……")
            time.sleep(2 * attempt)   # 退避：每次多等一会（2s、4s、6s）

    # 重试都失败，抛出最后一个错误
    raise RuntimeError(f"判定 {software_name} 重试 {max_retries} 次仍失败：{last_error}")
```

> 🧠 **"退避重试"(backoff) 的意思：** 失败后不是马上重试，而是**越失败等越久**（2s→4s→6s）。因为如果是被限流，立刻重试只会继续被拒；等一会儿成功率更高。这是工程里处理外部依赖的标准姿势。

---

## 🛠 第六步：推送到 GitHub

```bash
# 在 ops-ai-assistant 目录下
git add classifier.py cli.py
git commit -m "Day 2: 重构为可复用判定模块 classifier.py + 结构化 JSON 输出 + CLI（含缓存与重试）"
git push
```

> ⚠️ 推之前确认 `ai_cache.json` **没有**被加进去（`git status` 看一眼），它应该被 `.gitignore` 挡住。

```python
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

```

```python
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



```



---

## 🧠 今日知识点自检清单

睡前花 2 分钟，用自己的话回答下面几个问题（能答上来就算学到了）：

- [ ] 为什么要让模型返回 JSON，而不是 Day1 那样返回一段话？

  ```
  返回一段话的话，数据就藏在一段长文字了，不好使用，也不方便使用，所以要用json格式返回，方便结构化输入输出。
  ```

- [ ] 让模型"只吐 JSON"靠哪两个开关？用 `json_object` 模式时 prompt 里有什么硬性要求？

  ```
  1.在system的prompt直接要求模型的返回为json
  2.在response里设置其type为json_object，temperture设置为0
  ```

- [ ] `脚本` 和 `模块` 的区别是什么？`if __name__ == "__main__"` 这行起什么作用？

  ```
  if __name__ == "__main__"就是脚本和模块的边界，在之前的就是可复用的脚本，之后就是模块
  ```

- [ ] 为什么把 `classifier.py`（判定）和 `cli.py`（命令行）拆成两个文件？

  ```
  `classifier.py` 是"引擎"，`cli.py` 是"方向盘"。Day8 做网页时，网页直接调 `classify()` 这个引擎就行，不用动命令行那套。判定逻辑写一次，到处复用。
  ```

- [ ] 缓存到底是怎么省钱的？什么场景下省得最多？

  ```
  在调用api消耗token前，会先在缓存中查找是否有记录，有记录就用缓存，没记录在调用api做判断，当任务重复繁琐时用缓存可以省得最多。
  ```

- [ ] 判定软件这种任务，`temperature` 该设几？为什么？

  ```
  设置为0，分类，判断这种问题就是要设置为0，这样回答的相关性准确性就越高。
  ```

- [ ] "退避重试"是什么意思？为什么失败后要越等越久，而不是立刻重试？

  ```
  失败后不是马上重试，而是越失败等越久（2s→4s→6s）。因为如果是被限流，立刻重试只会继续被拒；等一会儿成功率更高。这是工程里处理外部依赖的标准姿势。
  ```

> 💡 写完答案可以贴给我，我帮你批改（像 Day1 那样）。

---

## 🆘 常见问题排障

| 问题 | 可能原因 | 解决办法 |
|------|---------|---------|
| `json.decoder.JSONDecodeError` | 模型返回了带 markdown 代码块的文本（```` ```json ````） | 确认加了 `response_format={"type":"json_object"}`，且 prompt 里写了"不要 markdown 代码块" |
| `Prompt must contain the word 'json'` | 用了 json_object 模式但 prompt 没出现 "json" | 在 system prompt 里写明"只返回 JSON" |
| `ModuleNotFoundError: classifier` | 在别的目录跑 `cli.py` | 在 `ops-ai-assistant` 根目录下运行 |
| `risk_level` 偶尔不在"高/中/低"里 | 模型自由发挥了 | prompt 里把"只能是：高/中/低 之一"写死，并 `temperature=0` |
| 缓存改了不生效 | 旧结果已存进 `ai_cache.json` | 删掉 `ai_cache.json` 重新生成，或传 `use_cache=False` |
| 中文写进 json 变成 `铉钉` | `json.dump` 默认转义非 ASCII | 加参数 `ensure_ascii=False` |

> **卡住超过 30 分钟别硬扛，把报错贴给我。**

---

## 📊 今日产出清单

| 产出物 | 文件 | 状态 |
|--------|------|------|
| 可复用的判定模块（核心） | `classifier.py` | ⬜ |
| 命令行入口 | `cli.py` | ⬜ |
| 缓存文件（进阶，自动生成） | `ai_cache.json` | ⬜ |
| 失败重试兜底（进阶） | 已并入 `classifier.py` | ⬜ |
| 代码已推送 | GitHub `ops-ai-assistant` | ⬜ |

---

> 🎯 **Day 2 的里程碑：** 你的 AI 从"会说话"变成了"会输出程序能用的数据"。`classify()` 是一个干净、可复用、带缓存和重试的判定引擎——这是你第一个真正"工程化"的模块。Day 3 我们转向 Embedding，开始搭建问答助手的"语义检索"内核。
