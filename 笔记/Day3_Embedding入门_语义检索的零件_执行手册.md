



# Day 3 · 执行手册 — Embedding 入门（语义检索的零件）

> **目标：** 跑通本地中文 Embedding 模型，把"文字"变成"一串数字（向量）"，并用余弦相似度量出两句话有多像。
> **核心理念：** Embedding 就是把一段文字变成**一串数字（向量）**；意思相近的文字，向量距离也近。用「余弦相似度」衡量近不近。
> ⚠️ **DeepSeek 没有 embedding 接口**，我们用本地免费的中文模型 `BAAI/bge-small-zh-v1.5`（离线、免费、中文好）。**今天不花一分钱、不调云 API。**

---

## 📋 今日任务清单

| # | 任务 | 类型 | 预计耗时 |
|---|------|------|----------|
| 1 | 理解核心概念：向量 / 余弦相似度 / 为什么能做语义搜索 | 📖 学习 | 30 min |
| 2 | 装 `sentence-transformers`，加载 `bge-small-zh-v1.5` | 🛠 动手 | 30 min |
| 3 | 写 `embed.py`：把一句话变成向量并打印出来看 | 🛠 动手 | 30 min |
| 4 | 写 `similarity.py`：算两句话的余弦相似度 | 🛠 动手 | 40 min |
| 5 | 做"语义 vs 关键词"对比小实验 | 🛠 动手 | 20 min |
| 6 | 推送到 GitHub | 🛠 动手 | 10 min |
| — | **总计** | | **~2.5-3h** |

---

## 🧠 第一步：核心概念速记（先看懂，不动手）

### 1. Embedding 到底是什么？

一句话：**把文字塞进一个模型，吐出来一串固定长度的数字。**

```
   "网卡坏了"  ──▶  [ bge-small-zh 模型 ]  ──▶  [0.12, -0.85, 0.33, ... , 0.07]
                                                  └─────── 512 个数字 ───────┘
                                                       （这就是一个"向量"）
```

`bge-small-zh-v1.5` 输出的是 **512 维**向量——也就是 512 个小数。这串数字是这句话的"语义指纹"。

**关键直觉：** 意思相近的话，指纹也相近。

```
"网卡坏了"        →  [0.12, -0.85, 0.33, ...]   ┐
                                                 ├─ 这两个向量靠得很近
"网络适配器故障"  →  [0.15, -0.81, 0.30, ...]   ┘

"今天天气真好"    →  [0.91,  0.22, -0.6, ...]   ── 这个离上面两个很远
```

### 2. 怎么量"两个向量有多近"？余弦相似度

把每个向量想象成空间里的一个**箭头**。两个箭头**夹角越小**，方向越一致，意思越像。

```
       网卡坏了
        ↗
       ╱  夹角很小 → 余弦相似度 ≈ 0.9（很像）
      ╱↗ 网络适配器故障
     ╱
    ●───────────────→ 今天天气真好
     夹角接近 90° → 余弦相似度 ≈ 0.1（不像）
```

**余弦相似度**就是这个夹角的余弦值：

| 相似度值 | 含义 |
|---------|------|
| **接近 1** | 方向几乎一致 → 意思非常像 |
| **接近 0** | 方向垂直 → 基本无关 |
| **接近 -1** | 方向相反 → 语义相反（实际中文文本很少到负） |

> 🧠 **为什么用"余弦（夹角）"而不是"直线距离"？** 因为我们关心的是**方向（语义）**像不像，不关心向量的长短。归一化之后，比夹角最稳。

### 3. 为什么向量能做"语义搜索"？（这是整个项目的地基）

传统关键词搜索的死穴：**用户的话和你笔记里的话用词不一样，就搜不到。**

```
用户问："网卡坏了怎么办"
你笔记里写的是："网络适配器故障的排查步骤"

关键词搜索：找"网卡" → 笔记里没有"网卡"这个词 → ❌ 搜不到
语义搜索：  把两句都变成向量 → 发现它们向量很近 → ✅ 找到了！
```

**这就是 RAG 的核心零件。** Day4 我们会把所有笔记段落都变成向量存好，用户来一个问题也变成向量，找出"向量最近的几段"——这就是检索。今天先把"变向量"和"比相似度"这两个最小零件吃透。

### 4. 为什么用本地模型，不用云 API？

| | 本地 `bge-small-zh` | 云 embedding API |
|---|---|---|
| 花钱 | ❌ 免费 | 💰 按量收费 |
| 联网 | ❌ 不用（首次下载模型后） | ✅ 每次都要 |
| 中文 | ✅ 专门优化 | 看厂商 |
| 数据安全 | ✅ 数据不出本机 | 数据发到云端 |

> 🧠 制造业/IPO 企业最看重"数据不出内网"。本地 embedding 正好契合，这也是 Day13 本地部署的伏笔。

---

## 🛠 第二步：装库 + 加载模型

### 2.1 安装依赖

```bash
# 激活 venv（终端前要有 (venv)）
source venv/Scripts/activate

pip install sentence-transformers
```

> ⏳ **这一步会比较久。** `sentence-transformers` 会顺带装 `torch`（PyTorch，几百 MB），网络慢的话耐心等，或泡杯水。装一次，以后都不用再装。

把新依赖记进 `requirements.txt`：

```txt
openai>=1.0.0
python-dotenv>=1.0.0
sentence-transformers>=2.2.0
```

### 2.2 关于模型下载（重要，先看）

第一次加载 `bge-small-zh-v1.5` 时，程序会自动从 HuggingFace 下载模型（约 **95 MB**）。国内直连 HuggingFace 经常很慢或失败，**强烈建议先设国内镜像**：

```bash
# Git Bash / 临时设（只对当前终端有效）
export HF_ENDPOINT=https://hf-mirror.com

# 或 PowerShell 永久设（设一次，重启终端生效）
[System.Environment]::SetEnvironmentVariable('HF_ENDPOINT','https://hf-mirror.com','User')
```

> 🧠 模型只下载一次，会缓存到本地（`C:\Users\你\.cache\huggingface`）。之后每次加载都是从本地读，**完全离线**。

### 2.3 ⚠️ Windows 必做：强制 UTF-8（否则脚本里的 emoji 会崩）

Windows 终端默认是 GBK 编码，本项目脚本里有 emoji（⏳✅🔍），不设 UTF-8 会报 `UnicodeEncodeError`。**一劳永逸**地设一次：

```powershell
# PowerShell 永久设，之后所有脚本都不再踩这个坑（设完重开终端）
[System.Environment]::SetEnvironmentVariable('PYTHONUTF8','1','User')
```

> 代码里我也加了 `sys.stdout.reconfigure(encoding="utf-8")` 兜底，两道保险，哪个生效都行。

---

## 🛠 第三步：写 embed.py（今日核心产出）

### 3.1 完整代码

创建 `embed.py`，复制以下代码：

```python
"""
Day 3 核心产出：本地中文 Embedding 模块
核心函数：
    embed(text)            -> 把一句话变成向量（numpy 数组）
    cosine_similarity(a, b)-> 算两个向量的余弦相似度
设计原则：模型只加载一次，函数可被其他文件 import 复用。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")   # ← Windows 终端默认 GBK，emoji 会崩，强制 UTF-8

import numpy as np
from sentence_transformers import SentenceTransformer

# ── 1. 模块加载时，把模型读进内存（只读一次，全模块共用）──
#    首次运行会自动下载约 95MB 模型，之后从本地缓存读，离线可用。
print("⏳ 正在加载本地 Embedding 模型 bge-small-zh-v1.5（首次会下载）……")
model = SentenceTransformer("BAAI/bge-small-zh-v1.5")
print("✅ 模型加载完成！")


def embed(text: str) -> np.ndarray:
    """把一句话变成一个 512 维向量（numpy 数组）。"""
    # normalize_embeddings=True：把向量归一化成长度 1，
    # 这样之后算余弦相似度可以直接点乘，更稳。
    vector = model.encode(text, normalize_embeddings=True)
    return vector


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """算两个向量的余弦相似度。已归一化的向量，点乘就是余弦相似度。"""
    return float(np.dot(a, b))


# ── 模块自测：直接 python embed.py 时跑这段 ──
if __name__ == "__main__":
    text = "网卡坏了"
    v = embed(text)

    print(f"\n句子：{text}")
    print(f"向量维度：{len(v)}")                    # 应该是 512
    print(f"向量前 10 个数字：{v[:10]}")             # 看看它长什么样
    print(f"向量长度（模）：{np.linalg.norm(v):.4f}")  # 归一化后应≈1.0
```

### 3.2 跑起来！

```bash
python embed.py
```

应该看到类似输出（**这就是"文字变成的那串数字"**）：

```
⏳ 正在加载本地 Embedding 模型 bge-small-zh-v1.5（首次会下载）……
✅ 模型加载完成！

句子：网卡坏了
向量维度：512
向量前 10 个数字：[-0.038  0.021 -0.055  0.012  0.083 ...]
向量长度（模）：1.0000
```

> 🧠 **核心领悟：** 你刚刚把"网卡坏了"这四个字，变成了 512 个数字。计算机没法理解汉字，但能算数字——**Embedding 就是文字和数学之间的翻译官**。维度是 512，归一化后长度是 1.0，这是 `bge-small-zh` 的固定特性。

---

## 🛠 第四步：写 similarity.py（比一比两句话有多像）

### 4.1 完整代码

创建 `similarity.py`：

```python
"""
Day 3 核心产出：算两句话的语义相似度
用法：python similarity.py "网卡坏了" "网络适配器故障"
"""
import sys
from embed import embed, cosine_similarity   # ← 复用第三步的模块


def main():
    if len(sys.argv) < 3:
        print("用法：python similarity.py \"句子A\" \"句子B\"")
        print("示例：python similarity.py \"网卡坏了\" \"网络适配器故障\"")
        sys.exit(0)

    sentence_a = sys.argv[1]
    sentence_b = sys.argv[2]

    # 两句话各自变成向量
    vec_a = embed(sentence_a)
    vec_b = embed(sentence_b)

    # 算余弦相似度
    score = cosine_similarity(vec_a, vec_b)

    print("-" * 50)
    print(f"句子 A：{sentence_a}")
    print(f"句子 B：{sentence_b}")
    print(f"语义相似度：{score:.4f}")

    # 给个直观判断
    if score > 0.8:
        print("判断：🟢 非常像（基本是一个意思）")
    elif score > 0.6:
        print("判断：🟡 比较相关")
    else:
        print("判断：🔴 关系不大")
    print("-" * 50)


if __name__ == "__main__":
    main()
```

### 4.2 测试！从"应该很像"到"应该不像"

```bash
# 同义不同词 → 应该很高（0.8+）
python similarity.py "网卡坏了" "网络适配器故障"

# 相关 → 中等
python similarity.py "电脑连不上网" "打印机无法打印"

# 完全无关 → 应该很低
python similarity.py "网卡坏了" "今天中午吃什么"

# 几乎一样 → 接近 1
python similarity.py "如何重启路由器" "怎么重启路由器"
```

> 🧠 **重点观察：** "网卡坏了"和"网络适配器故障"**一个共同的字都没有**，但相似度很高。这是关键词搜索永远做不到的——**这就是语义搜索的威力，也是你整个问答助手的根基。**

---

## 🔵 第五步：语义 vs 关键词 对比小实验（理解为什么 RAG 需要 embedding）

新建一个临时文件 `demo_compare.py`，直观感受"关键词搜索会漏，语义搜索能找到"：

```python
"""
小实验：同一个问题，关键词匹配 vs 语义匹配 的差别
"""
from embed import embed, cosine_similarity

# 假装这是你笔记库里的几段话
notes = [
    "网络适配器故障的排查步骤：先检查驱动，再换网线",
    "打印机卡纸时如何处理",
    "Excel 公式常用函数整理",
]

query = "网卡坏了怎么办"

print(f"用户问：{query}\n")

# ── 关键词匹配：找包含"网卡"的笔记 ──
print("【关键词搜索】找包含'网卡'两个字的笔记：")
hit = [n for n in notes if "网卡" in n]
print(f"  结果：{hit if hit else '❌ 一条都没找到（笔记里写的是“网络适配器”）'}\n")

# ── 语义匹配：算相似度，找最像的 ──
print("【语义搜索】算每条笔记和问题的相似度：")
q_vec = embed(query)
scored = [(cosine_similarity(q_vec, embed(n)), n) for n in notes]
scored.sort(reverse=True)   # 相似度从高到低排
for score, n in scored:
    print(f"  {score:.3f}  {n}")
print(f"\n✅ 语义搜索把'网络适配器故障'排在了第一——尽管它没有'网卡'两个字。")
```

跑一下：

```bash
python demo_compare.py
```

你会清楚看到：关键词搜 0 条，语义搜准确命中。**这个对比就是你面试时讲"为什么要用 RAG / embedding"的最佳例子。**

> 💡 这个文件是实验性质的，可留可删。要留就 `git add` 一下。

---

## 🛠 第六步：推送到 GitHub

```bash
git add embed.py similarity.py requirements.txt
# 如果保留了实验文件：git add demo_compare.py
git commit -m "Day 3: 本地中文 Embedding（bge-small-zh）+ 余弦相似度，跑通语义相似度计算"
git push
```

> ⚠️ 模型缓存在 `~/.cache/huggingface`，**不在项目目录里，不会进 git**，不用担心。

---

## 🧠 今日知识点自检清单

睡前花 2 分钟，用自己的话回答下面几个问题（能答上来就算学到了）：

- [ ] 用自己的话说，Embedding 是什么？它把文字变成了什么？

  ```
  （在这里写你的答案）
  ```

- [ ] `bge-small-zh-v1.5` 输出的向量是几维？归一化后向量长度是多少？

  ```
  （在这里写你的答案）
  ```

- [ ] 余弦相似度衡量的是两个向量的什么？值接近 1 和接近 0 分别代表什么？

  ```
  （在这里写你的答案）
  ```

- [ ] "网卡坏了"和"网络适配器故障"一个共同字都没有，为什么相似度还很高？

  ```
  （在这里写你的答案）
  ```

- [ ] 关键词搜索的死穴是什么？语义搜索怎么解决它？

  ```
  （在这里写你的答案）
  ```

- [ ] 为什么这个项目用本地 embedding 模型，而不是云 API？（至少说 2 个理由）

  ```
  （在这里写你的答案）
  ```

- [ ] 为什么模型要在模块顶部加载一次，而不是每次调 `embed()` 都加载？

  ```
  （在这里写你的答案）
  ```

> 💡 写完答案可以贴给我，我帮你批改（像 Day1 那样）。

---

## 🆘 常见问题排障

| 问题 | 可能原因 | 解决办法 |
|------|---------|---------|
| `UnicodeEncodeError: 'gbk' codec can't encode '⏳'` | **Windows 终端默认 GBK，代码里的 emoji 编不出来，print 那行直接崩——跟模型无关！** | ①脚本顶部加 `import sys` + `sys.stdout.reconfigure(encoding="utf-8")`；②或永久设环境变量 `PYTHONUTF8=1`（PowerShell：`[System.Environment]::SetEnvironmentVariable('PYTHONUTF8','1','User')` 后重开终端）|
| 下载模型卡住/超时 / `couldn't connect to hf-mirror.com ... couldn't find in cached files` | 直连 HuggingFace 慢，模型又没下载过 | 设镜像 `export HF_ENDPOINT=https://hf-mirror.com`，**在能联网的终端**重跑下载 |
| `No module named 'sentence_transformers'` | 没装或 venv 没激活 | 确认 `(venv)`，重跑 `pip install sentence-transformers` |
| 安装 `torch` 极慢 | torch 包很大 | 耐心等；或用清华源 `pip install -i https://pypi.tuna.tsinghua.edu.cn/simple sentence-transformers` |
| 第一次加载等很久 | 在下载+加载模型 | 正常，只有首次慢；之后秒加载 |
| 相似度结果跟我贴的不完全一样 | 模型版本/环境差异 | 正常，**看相对高低**即可（像的高、不像的低），别纠结绝对值 |
| `numpy` 报错找不到 | 个别环境 numpy 没装上 | `pip install numpy` |
| 显存/CPU 警告 | 没 GPU，用 CPU 跑 | 忽略，这个小模型 CPU 完全够用 |

> **卡住超过 30 分钟别硬扛，把报错贴给我。**

---

## 📊 今日产出清单

| 产出物 | 文件 | 状态 |
|--------|------|------|
| Embedding 核心模块（变向量 + 算相似度） | `embed.py` | ⬜ |
| 相似度比较命令行 | `similarity.py` | ⬜ |
| 语义 vs 关键词 对比实验（可选） | `demo_compare.py` | ⬜ |
| 更新依赖清单 | `requirements.txt` | ⬜ |
| 代码已推送 | GitHub `ops-ai-assistant` | ⬜ |

---

> 🎯 **Day 3 的里程碑：** 你已经能把任意中文变成向量，并量出两段话有多像。这两个零件——`embed()` 和 `cosine_similarity()`——就是语义检索的全部基础。Day 4 我们把你的真实笔记切成段、全部变成向量，做出"输入一个问题，返回最相关的 3 段笔记"的**检索内核**，也就是整个问答助手的心脏。
