



# Day 5 · 执行手册 — RAG v1：让它基于你的笔记回答

> **目标：** 把 Day4 的检索 + Day1 的大模型问答拼起来，做出命令行版「运维问答助手 v1」——问一个问题，它**基于你的笔记**给出排障步骤。
> **核心理念：** RAG = 先用 Day4 的检索找到相关笔记，再把这几段**塞进 prompt** 让模型照着回答，而不是凭记忆瞎编。
> 🎉 **这是你简历上的第二个 AI 作品（雏形）。**

---

## 📋 今日任务清单

| # | 任务 | 类型 | 预计耗时 |
|---|------|------|----------|
| 1 | 理解核心概念：RAG 完整链路 + 为什么要"喂资料" | 📖 学习 | 25 min |
| 2 | 写 `rag.py`：检索 → 拼 prompt → 调大模型 → 回答 | 🛠 动手 | 60 min |
| 3 | 测试：问真实运维问题，看它是不是照着笔记答 | 🛠 动手 | 30 min |
| 4 | 做对比实验：开 RAG vs 不开 RAG，看差别 | 🛠 动手 | 20 min |
| 5 | 进阶：做成多轮交互式问答 | 🔵 可选 | 30 min |
| 6 | 推送到 GitHub | 🛠 动手 | 10 min |
| — | **总计** | | **~3-3.5h** |

---

## 🧠 第一步：核心概念速记（先看懂，不动手）

### 1. RAG 是什么？为什么需要它？

RAG = **R**etrieval **A**ugmented **G**eneration（检索增强生成）。拆开看：

```
不用 RAG（Day1 的 ask.py）：
  用户问 → 直接问大模型 → 模型凭"记忆"回答
  问题：① 它不知道你公司的笔记/规范  ② 不懂的会一本正经瞎编

用 RAG（今天要做的）：
  用户问 → 先从你的笔记里检索相关段落 → 把段落 + 问题一起给模型
         → 模型"照着你给的资料"回答
  好处：① 答案来自你的真实笔记  ② 大幅减少瞎编
```

**一句话：RAG 就是"开卷考试"。** 不让模型凭记忆默写，而是先把课本相关那几页翻出来摆在它面前，让它照着答。

### 2. RAG 的完整链路（今天就在搭这条链）

```
                          ┌─── Day4 做好的 ───┐
  用户问题                │                    │
     │                    ▼                    │
     │            ① 检索 retriever.search()    │
     │            找到最相关的 3 段笔记          │
     │                    │                    │
     ▼                    ▼                    │
  ② 拼 prompt ◀───────────┘                    │
  "根据以下资料：[3段笔记]，回答问题：[用户问题]"
     │                                         │
     ▼                          ┌── Day1 做好的 ──┐
  ③ 调大模型 client.chat...     │                 │
     │                          ▼                 │
     ▼                  ④ 模型照着资料生成答案      │
  打印答案 ◀───────────────────┘                 │
```

**注意：今天没有全新的零件，全是把前几天做的拼起来。** 检索是 Day4 的 `retriever.py`，问大模型是 Day1 的 `client.chat.completions`。RAG 的精髓就在"② 拼 prompt"这一步。

### 3. 核心在"拼 prompt"——怎么把资料塞进去？

```python
prompt = f"""请根据下面提供的资料回答用户的问题。

【资料】
{检索到的3段笔记拼在一起}

【用户问题】
{question}

要求：根据上面的资料组织答案，给出具体可执行的步骤。
"""
```

把这段作为 `user` 消息发给模型。模型看到"资料"就在眼前，自然会照着答，而不是凭空想。

> 🧠 **这就是 prompt engineering 的核心套路**：不是教模型新知识，而是**把它需要的知识临时摆在它面前**。模型很聪明，给了资料它就会用。

### 4. Day5 vs Day6 的分工（别急）

今天（Day5）先让链路**跑通**：能检索、能照着答。至于"资料里没有就老实说不知道、别瞎编"和"标注答案出处"——那是**明天 Day6** 专门加固的。今天先求通，明天求稳。

---

## 🛠 第二步：写 rag.py（今日核心产出 🎉）

### 2.1 完整代码

创建 `rag.py`，复制以下代码：

```python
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
```

### 2.2 跑起来！见证你的助手诞生 🎉

```bash
# 激活 venv
source venv/Scripts/activate

python rag.py "用户登录云桌面失败怎么排查"
```

它会先检索到"用户无法登录"那段，然后照着笔记给你一套排查步骤——**这就是基于你的笔记、不靠瞎编的回答。**

### 2.3 多问几个，感受它"照着笔记答"

```bash
python rag.py "VDA 注册失败有哪些常见原因"

python rag.py "怎么把 VDA 设置成维护模式"

python rag.py "ICA 和 EDT 协议有什么区别"
```

> 🧠 **核心领悟：** 答案里的步骤（比如具体的 PowerShell 命令、错误码含义）都来自**你的云桌面笔记**，不是模型瞎编的通用答案。你换一份笔记，它的回答就跟着变——**这就是 RAG：答案由你的知识库决定。**

> 💡 这些示例对应你的 Citrix 云桌面知识库。如果你只放了示例 `网络基础.md`，就改回问网络类问题（如"网卡坏了怎么办"）。

---

## 🛠 第三步：对比实验——开 RAG vs 不开 RAG

这个对比能让你**真切看到 RAG 的价值**，也是面试讲项目的好素材。

新建 `demo_rag_vs_raw.py`：

```python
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
```

跑一下，对比两个答案：

```bash
python demo_rag_vs_raw.py
```

你会发现：裸问的答案很**泛泛而通用**（适用于任何 Citrix 环境）；RAG 的答案**贴着你笔记里的具体流程**（具体的排查步骤、错误码、PowerShell 命令等）。**后者才是企业真正能用的。**

---

## 🔵 第四步（进阶）：做成多轮交互式问答

每次都敲 `python rag.py "..."` 太麻烦。做个循环，像聊天一样连续问。

新建 `rag_chat.py`：

```python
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
```

```bash
python rag_chat.py
```

> 🧠 注意：索引（`build_index`）只在 `rag.py` 加载时构建**一次**，之后每次提问都复用，不会重复向量化——这就是把"准备阶段"和"提问阶段"分开的好处。

---

## 🛠 第五步：推送到 GitHub

```bash
git add rag.py
# 若做了对比/进阶：git add demo_rag_vs_raw.py rag_chat.py
git commit -m "Day 5: RAG v1 运维问答助手——检索+大模型，基于笔记回答"
git push
```

---

## 🧠 今日知识点自检清单

睡前花 2 分钟，用自己的话回答下面几个问题：

- [ ] 用"开卷考试"的比喻，解释一下 RAG 是什么。

  ```
  （在这里写你的答案）
  ```

- [ ] RAG 完整链路的 4 步是什么？

  ```
  （在这里写你的答案）
  ```

- [ ] 今天有发明全新的技术零件吗？RAG 主要是把前几天的什么拼起来？

  ```
  （在这里写你的答案）
  ```

- [ ] RAG 的精髓在哪一步？那一步具体在做什么？

  ```
  （在这里写你的答案）
  ```

- [ ] 开 RAG 和不开 RAG，回答有什么本质区别？为什么企业更需要前者？

  ```
  （在这里写你的答案）
  ```

- [ ] 为什么 `build_index` 只在启动时跑一次，而不是每次提问都跑？

  ```
  （在这里写你的答案）
  ```

> 💡 写完贴给我，我帮你批改。

---

## 🆘 常见问题排障

| 问题 | 可能原因 | 解决办法 |
|------|---------|---------|
| `No module named 'retriever'` | 不在项目根目录跑 | 在 `ops-ai-assistant` 根目录运行 |
| 检索到的段不相关 → 答得偏 | 笔记没覆盖这个问题 / 分段不好 | 这是检索问题，回 Day4 优化笔记或调 k |
| 答案里夹带笔记里没有的内容 | 模型还是发挥了 | 正常，**Day6 专门解决"防瞎编"**，今天先不管 |
| `UnicodeEncodeError: 'gbk' codec...` | Windows 终端 GBK 编码，emoji 编不出 | 永久设 `PYTHONUTF8=1`（见 Day3 2.3）；`embed.py` 已加 `reconfigure` 兜底 |
| `401 Unauthorized` | API key 问题 | 同 Day1，检查环境变量 |
| 每次启动都很慢 | 在重新向量化笔记 | 正常，索引在内存；笔记不大就还好，Day7 上 Chroma 持久化 |
| 回答太长/太短 | `max_tokens` 设置 | 调 `rag.py` 里的 `max_tokens` |

> **卡住超过 30 分钟别硬扛，把报错贴给我。**

---

## 📊 今日产出清单

| 产出物 | 文件 | 状态 |
|--------|------|------|
| 运维问答助手 v1（核心🎉） | `rag.py` | ⬜ |
| RAG vs 裸问 对比实验 | `demo_rag_vs_raw.py` | ⬜ |
| 交互式问答（进阶） | `rag_chat.py` | ⬜ |
| 代码已推送 | GitHub `ops-ai-assistant` | ⬜ |

---

## 🏆 阶段性成就：你的第二个 AI 作品诞生了

做完今天，你已经有一个**基于真实运维笔记、能给出排障步骤的命令行问答助手**。这本身就能写进简历：

> "独立实现了一个基于 RAG 的运维知识问答助手：本地中文 Embedding 做语义检索，DeepSeek 做答案生成，支持基于私有笔记回答。"

---

> 🎯 **Day 5 的里程碑：** 链路通了——检索 + 生成 = 能用的问答助手。但它现在有个隐患：**资料里没有的问题，它可能还会硬编。** Day 6 我们给它上两道"安全锁"：① 规定"资料里没有就说不知道"；② 答案末尾标注"参考了哪几段笔记"。让它从"能用"变成"可信、不瞎编、带出处"——这正是企业级应用和玩具的分水岭。
