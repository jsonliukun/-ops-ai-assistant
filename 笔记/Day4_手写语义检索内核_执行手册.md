



# Day 4 · 执行手册 — 手写语义检索内核

> **目标：** 把你的笔记切成段、全部变成向量存好，做到"输入一个问题 → 返回最相关的 3 段笔记"。
> **核心理念：** 检索 = 把所有笔记段落都变成向量存好，来了一个问题也变成向量，找出**距离最近的几段**。
> ⭐ **这是整个项目的心脏。** Day5 的问答助手、Day7 的向量库，全都建在今天这个内核上。

---

## 📋 今日任务清单

| # | 任务 | 类型 | 预计耗时 |
|---|------|------|----------|
| 1 | 理解核心概念：切分 / 批量 embedding / top-k 检索 | 📖 学习 | 25 min |
| 2 | 建知识库：写一个 `知识库/网络基础.md`（给了示例直接用） | 🛠 动手 | 20 min |
| 3 | 写 `retriever.py`：切分 + 批量向量化 + top-k 检索 | 🛠 动手 | 60 min |
| 4 | 测试：问几个问题，看返回的 3 段对不对 | 🛠 动手 | 20 min |
| 5 | 进阶：用 numpy 手写余弦相似度排序 | 🔵 可选 | 30 min |
| 6 | 推送到 GitHub | 🛠 动手 | 10 min |
| — | **总计** | | **~2.5-3h** |

---

## 🧠 第一步：核心概念速记（先看懂，不动手）

### 1. "检索"到底在干什么？三步

```
① 准备阶段（只做一次）：把所有笔记切成小段，每段算成向量，存好
   ┌──────────────────────────────────────────────────┐
   │ 笔记.md                                            │
   │   ## 网络适配器故障    → 切成段A → 向量A [0.1,...]  │
   │   ## 路由器重启        → 切成段B → 向量B [0.8,...]  │
   │   ## DNS 配置          → 切成段C → 向量C [0.3,...]  │
   └──────────────────────────────────────────────────┘

② 提问阶段：用户的问题也变成一个向量
   "网卡坏了怎么办" → 问题向量Q [0.12, ...]

③ 检索阶段：算 Q 和每个段的相似度，挑最高的前 3 段
   Q vs 向量A = 0.89  ← 最高
   Q vs 向量B = 0.41
   Q vs 向量C = 0.55
   → 返回段A、段C、段B 里分数最高的 top-3
```

**这就是检索的全部。** 没有魔法，就是 Day3 的"算相似度"重复很多遍，然后排序取前几名。

### 2. 为什么要"切分"？不能整篇丢进去吗？

不能。两个原因：

```
整篇笔记（5000 字）算成 1 个向量
  → 这个向量是"全篇的平均语义"，又糊又不准
  → 用户问"DNS 怎么配"，你只能返回整篇，没法精准定位到那一段

切成 20 个小段，每段 1 个向量
  → 每个向量代表一个具体话题，精准
  → 能准确返回"DNS 配置"那一小段
```

**切分粒度的经验：** 按 Markdown 的标题（`##`、`###`）切，一个小标题下的内容算一段，最自然。

> 🧠 **粒度怎么定？看文档深度。** 浅文档（只有 `##` 一层，如网络基础.md）按 `##` 切就行；深文档（`##` → `###` → `####` 多层嵌套，如 Citrix 云桌面手册）只按 `##` 切，单段会有三四千字、向量糊掉——这时要切到 `###`，让每段控制在几百字。我们的代码用 `#{2,3}` 同时匹配 `##` 和 `###`，两种文档通吃。

### 3. 什么是"批量 embedding"？

Day3 我们一次 `embed()` 一句话。现在有 20 段，如果写个 for 循环一段段算，慢。

`model.encode()` 支持**一次传一个列表**，内部并行处理，快得多：

```python
# ❌ 慢：一段一段来
vectors = [embed(chunk) for chunk in chunks]

# ✅ 快：一次性批量算
vectors = model.encode(chunks, normalize_embeddings=True)
```

### 4. 什么是 top-k？

k 就是"返回前几名"。`k=3` 就是返回相似度最高的 3 段。

> 🧠 **为什么不是只返回 1 段？** 一个问题的答案可能分散在好几段里（比如排障要先看驱动、再看网线、再看 DNS）。返回 top-3 给后面的大模型更多线索，答得更全。这个 k 后面可以调。

### 5. ⚠️ bge 模型的一个关键技巧：给"问题"加前缀

`bge-small-zh-v1.5` 在做**检索**时有个官方推荐：给**查询（问题）**前面加一句固定指令，能明显提升命中率。

```
笔记段落：       直接编码，不加前缀
用户问题：       前面加 "为这个句子生成表示以用于检索相关文章：" 再编码
```

这个细节很多人不知道，加了检索效果立竿见影。我们的代码里会带上。

---

## 🛠 第二步：建一个知识库文件

Day4 需要一份真实笔记来检索。先建目录和文件：

```bash
mkdir -p 知识库
```

新建 `知识库/网络基础.md`。**如果你手头有现成的运维笔记，直接丢进 `知识库/` 文件夹最好**（`build_index()` 会自动索引文件夹里所有 `.md`，可以放多个文件）；没有的话，先用下面这份示例跑通（之后随时替换成你自己的）：

```markdown
## 网络适配器故障排查
当电脑无法联网时，先检查网络适配器（网卡）是否正常。
打开"设备管理器" → "网络适配器"，看是否有黄色感叹号。
如果有，右键卸载后重启电脑，系统会自动重装驱动。
驱动正常但仍无法联网，尝试更换网线或网口。

## 能 ping 通但打不开网页
这种情况通常是 DNS 问题。物理链路是通的，但域名解析失败。
用 nslookup 测试：nslookup www.baidu.com，如果解析失败说明 DNS 有问题。
解决办法：把 DNS 改成 8.8.8.8 或 114.114.114.114。
命令行也可以 ipconfig /flushdns 清空 DNS 缓存。

## 路由器重启后无法上网
路由器重启后，有时 DHCP 没及时分配 IP。
先在电脑上 ipconfig 看是否拿到了正常 IP（不是 169.254 开头）。
如果是 169.254 开头，说明没拿到 IP，重启网卡或重新插拔网线。
还不行就登录路由器后台，检查 WAN 口是否拨号成功。

## 多台电脑同时上不了网
如果整个办公室的电脑都上不了网，问题大概率在交换机或上层网络。
先确认不是单机问题：找一台电脑 ping 网关（如 192.168.1.1）。
ping 不通网关 → 问题在交换机/路由器或网线，不是电脑本身。
检查交换机指示灯、重启交换机、确认上层光猫是否正常。

## 内网能通外网不通
能访问内网但上不了外网，通常是网关或 DNS 配置问题。
检查默认网关是否正确：ipconfig 看 Default Gateway。
ping 网关通、ping 外网 IP（如 8.8.8.8）不通 → 网关到外网的链路有问题。
ping 外网 IP 通、ping 域名不通 → 还是 DNS 问题。

## IP 地址冲突
提示"IP 地址冲突"说明网络里有两台设备用了同一个 IP。
临时解决：ipconfig /release 然后 ipconfig /renew 重新获取。
根治：在路由器/交换机上用 DHCP 自动分配，避免手动设固定 IP。
如果必须用固定 IP，要做好 IP 登记，避免重复。
```

> 🧠 这份笔记我故意用了和"提问"不同的措辞（比如标题写"网络适配器故障"，方便你之后用"网卡坏了"去检索，验证语义搜索的威力）。

---

## 🛠 第三步：写 retriever.py（今日核心产出 ⭐）

### 3.1 完整代码

创建 `retriever.py`，复制以下代码：

```python
"""
Day 4 核心产出：语义检索内核（整个项目的心脏）
流程：切分笔记 → 批量向量化 → 输入问题返回最相关的 top-k 段
复用 Day3 的 embed.py（共用同一个已加载的模型）。
"""
import os
import re
import glob
from embed import model, cosine_similarity   # ← 复用 Day3 加载好的模型

# bge 模型官方推荐：给"查询"加这个前缀，检索更准
QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："
KB_DIR = "知识库"   # 知识库文件夹（里面所有 .md 都会被索引）


def chunk_markdown(md_text: str) -> list[str]:
    """
    把 markdown 按二级(##)和三级(###)标题切成若干段。
    - #### 及更深的标题不单独切，跟着上级 ### 走（避免切太碎）
    - 代码块里的 bash 注释是单个 #，不会被误切
    """
    # #{2,3} 只匹配恰好 2 或 3 个井号 + 空格；单个 # 和 #### 都不会触发切割
    parts = re.split(r"\n(?=#{2,3} )", md_text.strip())
    # 去掉空段，前后空白也清理掉
    chunks = [p.strip() for p in parts if p.strip()]
    return chunks


def build_index(kb_dir: str = KB_DIR):
    """
    读取 kb_dir 下所有 .md 文件 → 切分 → 批量算向量。
    返回 (chunks, vectors)：段落文本列表 + 对应的向量。
    """
    md_files = glob.glob(os.path.join(kb_dir, "*.md"))
    if not md_files:
        raise FileNotFoundError(f"{kb_dir}/ 下没有找到任何 .md 文件")

    chunks = []
    for path in md_files:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        file_chunks = chunk_markdown(text)
        chunks.extend(file_chunks)
        print(f"  📄 {os.path.basename(path)}：切出 {len(file_chunks)} 段")

    print(f"📚 共 {len(md_files)} 个文件、{len(chunks)} 段，正在批量向量化……")
    # 批量编码（笔记段落不加前缀）
    vectors = model.encode(chunks, normalize_embeddings=True)
    print("✅ 索引构建完成！")
    return chunks, vectors


def search(query: str, chunks: list[str], vectors, k: int = 3):
    """
    输入问题，返回最相关的 top-k 段。
    返回 [(相似度, 段落文本), ...]，按相似度从高到低。
    """
    # 查询加前缀后编码
    q_vec = model.encode(QUERY_PREFIX + query, normalize_embeddings=True)

    # 算问题和每一段的相似度
    scored = []
    for chunk, vec in zip(chunks, vectors):
        score = cosine_similarity(q_vec, vec)
        scored.append((score, chunk))

    # 按相似度从高到低排，取前 k 个
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]


# ── 模块自测：直接 python retriever.py 时跑 ──
if __name__ == "__main__":
    chunks, vectors = build_index()   # 默认扫描整个 知识库/ 文件夹

    question = "用户登录云桌面失败怎么排查"
    print(f"\n❓ 问题：{question}")
    print("=" * 60)

    results = search(question, chunks, vectors, k=3)
    for i, (score, chunk) in enumerate(results, 1):
        # 只显示每段的标题行，方便看
        title = chunk.split("\n")[0]
        print(f"\n【Top {i}】相似度 {score:.3f}  {title}")
        # 段落可能很长，预览前 200 字
        preview = chunk[:200] + ("……" if len(chunk) > 200 else "")
        print(preview)
        print("-" * 60)
```

> 🧠 **比最初版本多了两个增强（实战需要）：**
> 1. **切分到 `###`**：深层结构的笔记（如多级标题的运维手册）只按 `##` 切会出现几千字的巨型段落，向量糊、检索不准。切到 `###`（`#{2,3}`）粒度更合适。`####` 和代码块里的单 `#` 注释不受影响。
> 2. **加载整个文件夹**：`build_index()` 默认扫描 `知识库/` 下所有 `.md`，丢新笔记进去就自动生效，不用改代码。

### 3.2 跑起来！

```bash
# 激活 venv
source venv/Scripts/activate

python retriever.py
```

它会先列出每个文件切了多少段，再返回最相关的 top-3。如果你的知识库里有云桌面笔记，问"用户登录云桌面失败怎么排查"应该命中"用户无法登录"那一节：

```
  📄 citrix-cloud-desktop-knowledge-base.md：切出 48 段
  📄 网络基础.md：切出 6 段
📚 共 2 个文件、54 段，正在批量向量化……
✅ 索引构建完成！

❓ 问题：用户登录云桌面失败怎么排查
============================================================

【Top 1】相似度 0.6xx  ### 7.1 用户无法登录
### 7.1 用户无法登录
#### 排查流程……
```

> 💡 如果你只放了示例 `网络基础.md`，就拿"网卡坏了怎么办"测——会命中"网络适配器故障排查"那段（尽管笔记里没有"网卡"两个字，这正是语义检索的威力）。

### 3.3 多测几个问题

把 `retriever.py` 里的 `question` 改成下面这些，逐个跑，看 top-3 准不准：

```python
question = "能 ping 通但打不开网页"        # 应命中 DNS 那段
question = "办公室好多电脑都上不了网"        # 应命中"多台电脑"那段
question = "提示 IP 地址冲突怎么解决"        # 应命中"IP 地址冲突"那段
question = "ipconfig 显示 169.254 开头的地址" # 应命中"路由器重启"那段
```

> 🧠 **核心领悟：** 你现在有了一个"问什么 → 找出最相关笔记"的引擎。这正是 Google 搜索的极简版，也是 Day5 让 AI"照着笔记回答"的前提——**先找对资料，才能答对问题。**

---

## 🔵 第五步（进阶）：用 numpy 手写余弦相似度排序

上面 `search()` 用 for 循环一段段算。当笔记有几百上千段时，用 numpy **矩阵运算一次算完**，快几十倍。理解这个对你吃透原理很有帮助。

新建 `retriever_fast.py`（或在 `retriever.py` 里加一个函数）：

```python
import numpy as np
from embed import model

QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："


def search_numpy(query: str, chunks: list[str], vectors, k: int = 3):
    """用 numpy 矩阵运算一次性算出所有相似度，再排序取 top-k。"""
    # vectors 是 (N, 512) 的矩阵；q_vec 是 (512,) 的向量
    q_vec = model.encode(QUERY_PREFIX + query, normalize_embeddings=True)

    # 关键：归一化后的向量，矩阵乘以向量 = 一次算出 N 个余弦相似度
    # (N, 512) · (512,) → (N,)  每个元素就是一段的相似度
    scores = np.dot(vectors, q_vec)          # ← 一行算完所有相似度！

    # argsort 默认升序，取最后 k 个再反转 = 最高的 k 个
    top_idx = np.argsort(scores)[::-1][:k]

    return [(float(scores[i]), chunks[i]) for i in top_idx]
```

> 🧠 **为什么矩阵乘法能一次算完？** 余弦相似度（归一化后）= 点乘。把 N 个段落向量摞成一个 (N, 512) 矩阵，乘以问题向量 (512,)，结果就是 N 个点乘值——也就是 N 个相似度，一次算出。这就是向量数据库底层快的原因，**Day7 的 Chroma 内部干的就是这件事**。

---

## 🛠 第六步：推送到 GitHub

```bash
git add retriever.py 知识库/网络基础.md requirements.txt
# 若做了进阶：git add retriever_fast.py
git commit -m "Day 4: 语义检索内核（切分+批量向量化+top-k 检索），项目的心脏"
git push
```

---

## 🧠 今日知识点自检清单

睡前花 2 分钟，用自己的话回答下面几个问题：

- [ ] "检索"分哪三步？用自己的话讲一遍。

  ```
  （在这里写你的答案）
  ```

- [ ] 为什么要把笔记切成小段，而不是整篇算一个向量？

  ```
  （在这里写你的答案）
  ```

- [ ] "批量 embedding"比 for 循环快在哪？

  ```
  （在这里写你的答案）
  ```

- [ ] top-k 里的 k 是什么意思？为什么一般取 3 而不是 1？

  ```
  （在这里写你的答案）
  ```

- [ ] bge 模型为什么要给"问题"加前缀？加在问题上还是笔记上？

  ```
  （在这里写你的答案）
  ```

- [ ] （做了进阶才答）为什么 numpy 矩阵乘法能一次算出所有段的相似度？

  ```
  （在这里写你的答案）
  ```

> 💡 写完贴给我，我帮你批改。

---

## 🆘 常见问题排障

| 问题 | 可能原因 | 解决办法 |
|------|---------|---------|
| `FileNotFoundError: 知识库/网络基础.md` | 路径不对/没建文件 | 确认在项目根目录跑，文件确实存在 |
| `No module named 'embed'` | 在别的目录跑 | 在 `ops-ai-assistant` 根目录运行 |
| 切分出来的段数不对 | 笔记标题不是 `## ` 开头 | 确认每个小节用 `## ` 开头（井号后有空格）|
| top-1 命中的段不对 | 笔记措辞/问题差太远 | 正常现象，可调 k、或优化笔记分段；语义检索不是 100% |
| `UnicodeEncodeError: 'gbk' codec...` | Windows 终端 GBK 编码，emoji 编不出 | 永久设 `PYTHONUTF8=1`（见 Day3 2.3）；`embed.py` 已加 `reconfigure` 兜底 |
| 中文标题显示乱码 | 终端编码 | PowerShell 跑 `chcp 65001` |
| 加载模型很慢 | 又在重新下载 | 确认 Day3 模型已缓存，设了 `HF_ENDPOINT` 镜像 |

> **卡住超过 30 分钟别硬扛，把报错贴给我。**

---

## 📊 今日产出清单

| 产出物 | 文件 | 状态 |
|--------|------|------|
| 知识库笔记 | `知识库/网络基础.md` | ⬜ |
| 语义检索内核（核心⭐） | `retriever.py` | ⬜ |
| numpy 快速检索（进阶） | `retriever_fast.py` | ⬜ |
| 代码已推送 | GitHub `ops-ai-assistant` | ⬜ |

---

> 🎯 **Day 4 的里程碑：** 你做出了整个项目的心脏——一个"问什么、找出最相关笔记"的语义检索内核。但它现在只会**返回原文段落**。Day 5 我们把它和 Day1 的大模型问答拼起来：检索找到资料 → 塞进 prompt → 让 AI 照着资料组织出一个完整答案。**那一刻，你的"运维问答助手 v1"就诞生了。**
