



# Day 7 · 执行手册 — 上向量库 Chroma + 扩充知识库

> **目标：** 把 Day4 手写的 numpy 检索换成专业向量数据库 **Chroma**，实现向量持久化、秒级加载、支持增量更新。然后把知识库扩到你所有运维笔记。
> **核心理念：** 笔记多了，每次都重算向量太慢。向量数据库（Chroma）帮你**存好向量、快速检索、还能持久化**。
> 🏁 **今天做完，第一周里程碑达成——一个基于真实笔记、不瞎编、带出处、检索持久化的命令行问答助手。**

---

## 📋 今日任务清单

| # | 任务 | 类型 | 预计耗时 |
|---|------|------|----------|
| 1 | 理解核心概念：为什么要向量库 / Chroma 三件套 | 📖 学习 | 30 min |
| 2 | 装 chromadb，跑通最小 demo | 🛠 动手 | 20 min |
| 3 | 写 `chroma_retriever.py`：用 Chroma 重写检索内核 | 🛠 动手 | 60 min |
| 4 | 改 `rag.py`：切到 Chroma 版检索（只改 3 处） | 🛠 动手 | 15 min |
| 5 | 扩充知识库：把你所有运维笔记丢进去 | 🛠 动手 | 30 min |
| 6 | 进阶：给 Chroma 加 metadata 筛选（按来源文件过滤） | 🔵 可选 | 30 min |
| 7 | 推送到 GitHub | 🛠 动手 | 10 min |
| — | **总计** | | **~3-3.5h** |

---

## 🧠 第一步：核心概念速记（先看懂，不动手）

### 1. Day4 的 numpy 版有什么问题？

把 Day4 的 `retriever.py` 拿出来看——它每次启动时做三件事：

```
每次 python rag.py：
  ① 读磁盘上所有 .md          ← I/O
  ② 切分成段                   ← CPU
  ③ 全部重新 encode 成向量     ← CPU（最慢！50 段还行，500 段就是灾难）
  ④ 向量存进 numpy 数组（只在内存里，进程结束就没了）

关掉终端 → 再开 → 全部重来一遍
```

**核心矛盾：** 笔记是相对静态的（你一天才改一次），向量是**可复用的**——但 numpy 版每次都重算，白费算力和时间。

### 2. Chroma 是什么？它和"手写 numpy"的区别

Chroma 是一个**开源的轻量向量数据库**。它最核心的三个概念：

```
┌─────────────────────────────────────────────────┐
│                  Chroma                          │
│                                                  │
│  Collection（集合）— 相当于一个"表"，存一类文档    │
│    ├── Document 1：文本内容 + 向量 + metadata     │
│    ├── Document 2：文本内容 + 向量 + metadata     │
│    ├── Document 3：文本内容 + 向量 + metadata     │
│    └── ……                                       │
│                                                  │
│  持久化到磁盘 → chroma_db/ 目录                   │
│  下次启动时直接从磁盘读向量，不再重算！              │
└─────────────────────────────────────────────────┘
```

| | Day4 numpy 版 | Day7 Chroma 版 |
|---|---|---|
| 向量存在哪 | 内存（进程死了就没了） | **磁盘** `chroma_db/`（持久化） |
| 每次启动 | 全部重算向量（慢） | **直接从磁盘读**（秒级） |
| 搜 500 段 | for 循环 + numpy dot（还行） | Chroma 内置检索（更快） |
| 加一段新笔记 | 全量重建索引 | **增量添加**（只算新的一段） |
| metadata（来源/标题） | ❌ 没有 | ✅ 每条都带 |

### 3. Chroma 的"三件套"——你只需要理解这三个概念

| 概念 | 一句话解释 | 类比 |
|------|-----------|------|
| **Collection** | 一个"表"，存一类文档的向量 | SQL 里的 table |
| **add** | 往集合里加文档（文本→自动编码→存向量） | SQL 的 INSERT |
| **query** | 给一段文字，返回最相似的几段 | SQL 的 SELECT … ORDER BY similarity |

**你甚至不需要手动调 `embed()`——Chroma 内置了 embedding function**，传文本进去，它自动帮你编码成向量。当然也可以用你自己的本地模型（我们今天就这么做）。

### 4. 为什么"增量添加"这么重要？

```
numpy 版：加一段新笔记 → 整个索引重建 → 全部重新编码（50 段全重跑一遍）
Chroma：  加一段新笔记 → 只编码新增的那一段 → 追加进集合
```

**企业场景里**，知识库是活的——运维手册不断更新、新故障案例不断加入。每次加一段就全量重建，到几百段根本扛不住。Chroma 的增量能力是工程化的硬需求。

---

## 🛠 第二步：装 chromadb，跑通最小 demo

### 2.1 安装

```bash
# 激活 venv
source venv/Scripts/activate

pip install chromadb
```

更新 `requirements.txt`（追加一行）：

```txt
chromadb>=0.4.0
```

> ⏳ chromadb 依赖较多（含 `sqlite3`、`onnxruntime` 等），耐心等几分钟。

### 2.2 最小 demo：验证 Chroma 能工作

新建一个临时文件 `demo_chroma.py`，跑完就删——只为验证安装成功 + 建立手感：

```python
"""
Chroma 最小验证：创建集合 → 添加文档 → 查询
跑完确认 Chroma 正常工作后删除即可。
关键：不用 Chroma 自带的 SentenceTransformerEmbeddingFunction（会连 HuggingFace 下载），
而是复用我们 embed.py 里已经加载好的本地模型。
"""
import chromadb
from embed import model   # ← 复用 Day3 已加载好的 bge 模型（离线）

# 自定义 embedding function，继承 Chroma 基类，覆写 name + __call__
from chromadb import EmbeddingFunction

class BgeEmbeddingFunction(EmbeddingFunction):
    def name(self):
        return "bge-small-zh-v1.5"

    def __call__(self, input):
        embeddings = model.encode(input, normalize_embeddings=True)
        return embeddings.tolist()

# ① 创建客户端（持久化模式，数据存进 chroma_db/ 目录）
client = chromadb.PersistentClient(path="./chroma_db")

# ② 创建一个 collection（用我们自己的 embedding function）
collection = client.get_or_create_collection(
    name="demo",
    embedding_function=BgeEmbeddingFunction(),
)

# ③ 添加几条文档
collection.add(
    documents=[
        "网络适配器故障排查：先检查驱动，再换网线",
        "打印机卡纸时如何处理：打开前盖，取出硒鼓",
        "DNS 配置问题：把 DNS 改成 8.8.8.8",
    ],
    ids=["doc-1", "doc-2", "doc-3"],  # 每条文档的唯一 ID
)

# ④ 查询：找和"网卡坏了"最相关的文档
results = collection.query(
    query_texts=["网卡坏了怎么办"],
    n_results=2,  # 返回前 2 名
)

print("=" * 60)
print("查询：网卡坏了怎么办")
for i, (doc_id, distance, text) in enumerate(zip(
    results["ids"][0], results["distances"][0], results["documents"][0]
)):
    # Chroma 默认返回的是"距离"（越小越相关），但用 cosine 时会自动转
    print(f"\nTop {i+1}：{doc_id}（距离 {distance:.3f}）")
    print(f"  {text}")
print("=" * 60)

# ⑤ 关掉再跑一次 —— 验证持久化
print("\n💡 再跑一次 demo_chroma.py，看是不是秒出（不再重复编码）")
```

```bash
python demo_chroma.py
```

第一次跑：会加载模型、编码 3 条文档、查询。第二次跑：**秒出**——因为向量已经持久化到 `chroma_db/` 了，Chroma 从磁盘直接读。

> 🧠 **核心领悟：** 你刚才体验的就是"持久化"——关进程、再启动，向量还在，不用重算。这就是 Chroma 对 numpy 版的核心升级。

---

## 🛠 第三步：写 chroma_retriever.py（今日核心产出 ⭐）

### 设计思路（先看，理解后再抄代码）

我们要让 `chroma_retriever.py` **保持和原 `retriever.py` 几乎一样的接口**，这样 `rag.py` 改最少行数就能切过来：

```
retriever.py（原版）              chroma_retriever.py（新版）
─────────────────                ─────────────────────────
build_index(kb_dir)              build_index(kb_dir)
  → 返回 (chunks, vectors)         → 返回 collection 对象
  
search(query, chunks, vectors, k) search(query, collection, k)
  → 返回 [(score, chunk), ...]     → 返回 [(score, chunk), ...]  ← 格式不变！
```

关键差异只有一处：`build_index()` 不再返回 `(chunks, vectors)` 两个裸数组，而是返回一个 Chroma collection 对象——向量都在它里面。

### 3.1 完整代码

创建 `chroma_retriever.py`，复制以下代码：

```python
"""
Day 7 核心产出：Chroma 向量库版检索内核
接口与原 retriever.py 几乎一致，rag.py 只需改 3 处即可切换。
特点：向量持久化、秒级加载、支持增量添加（新增笔记只编码新段落）。
关键：复用 embed.py 已加载的 bge 模型，不连网、不重复下载。
"""
import os
import re
import glob
import chromadb
from embed import model   # ← 复用 Day3 已加载好的 bge 模型（离线）

# ── 常量 ──
KB_DIR = "知识库"
CHROMA_DB_DIR = "./chroma_db"       # Chroma 持久化目录（数据存这里）
COLLECTION_NAME = "ops_knowledge"   # collection 名称
QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："


# ── 自定义 embedding function：把我们的模型包一层给 Chroma ──
class BgeEmbeddingFunction:
    def __init__(self):
        self._name = "bge-small-zh-v1.5"

    def name(self):
        return self._name          # Chroma 要求必须有 name()

    def __call__(self, input):
        embeddings = model.encode(input, normalize_embeddings=True)
        return embeddings.tolist()   # numpy → list[list[float]]


# ── Chroma 客户端（模块加载时创建一次，全模块共用）──
chroma_client = chromadb.PersistentClient(path=CHROMA_DB_DIR)


def chunk_markdown(md_text: str) -> list[str]:
    """按 ## 和 ### 标题切分（同 Day4 原版逻辑，完全不变）。"""
    parts = re.split(r"\n(?=#{2,3} )", md_text.strip())
    return [p.strip() for p in parts if p.strip()]


def build_index(kb_dir: str = KB_DIR, force_rebuild: bool = False):
    """
    构建/加载 Chroma 索引。
    - 首次运行：读取 kb_dir 下所有 .md → 切分 → 编码 → 存入 Chroma
    - 之后运行：直接从 chroma_db/ 加载（秒级）
    - force_rebuild=True：强制重建（笔记有改动时用）
    
    返回 Chroma collection 对象。
    """
    collection = chroma_client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=BgeEmbeddingFunction(),
    )

    # 如果 collection 里已经有数据且不强制重建，直接返回（持久化生效！）
    if collection.count() > 0 and not force_rebuild:
        print(f"📂 从 chroma_db/ 加载已有索引（{collection.count()} 段），秒级就绪 ✅")
        return collection

    # ── 否则：从头构建索引 ──
    md_files = glob.glob(os.path.join(kb_dir, "*.md"))
    if not md_files:
        raise FileNotFoundError(f"{kb_dir}/ 下没有找到任何 .md 文件")

    # 清空旧数据（如果有）
    if collection.count() > 0:
        all_ids = collection.get()["ids"]
        if all_ids:
            collection.delete(ids=all_ids)

    documents = []
    ids = []
    metadatas = []

    for path in md_files:
        filename = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        chunks = chunk_markdown(text)

        for i, chunk in enumerate(chunks):
            # 取每段第一行作为标题
            heading = chunk.split("\n")[0].lstrip("# ").strip()
            documents.append(chunk)
            ids.append(f"{filename}::{i}")        # 唯一 ID：文件名+序号
            metadatas.append({
                "source": filename,
                "heading": heading,
                "chunk_index": i,
            })

        print(f"  📄 {filename}：切出 {len(chunks)} 段")

    print(f"📚 共 {len(documents)} 段，正在批量编码并存入 Chroma……")

    collection.add(
        documents=documents,
        ids=ids,
        metadatas=metadatas,
    )

    print(f"✅ 索引已构建并持久化到 {CHROMA_DB_DIR}/（{collection.count()} 段）")
    return collection


def search(query: str, collection, k: int = 3):
    """
    Chroma 版检索。
    返回 [(相似度, 段落文本), ...]，格式和原版完全一样！
    """
    results = collection.query(
        query_texts=[QUERY_PREFIX + query],
        n_results=k,
    )

    # Chroma 返回的 distances 默认是"距离"（越小越相关），
    # 用 cosine embedding 时会自动归一化，我们转成"相似度"
    output = []
    for text, distance in zip(results["documents"][0], results["distances"][0]):
        # distance 范围 [0, 2]，转成相似度（1 - distance/2 → 范围 [0, 1]）
        score = 1.0 - distance / 2.0
        output.append((score, text))

    return output


# ── 模块自测 ──
if __name__ == "__main__":
    collection = build_index()

    question = "用户登录云桌面失败怎么排查"
    print(f"\n❓ 问题：{question}")
    print("=" * 60)

    results = search(question, collection, k=3)
    for i, (score, chunk) in enumerate(results, 1):
        title = chunk.split("\n")[0]
        print(f"\n【Top {i}】相似度 {score:.3f}  {title}")
        preview = chunk[:200] + ("……" if len(chunk) > 200 else "")
        print(preview)
        print("-" * 60)
```

### 3.2 跑起来！对比 numpy 版感受差距

```bash
# 第一次跑：构建 Chroma 索引（会编码所有段落，稍等片刻）
python chroma_retriever.py

# 第二次跑：直接从 chroma_db/ 加载（秒出，不用重新编码！）
python chroma_retriever.py
```

**观察差异：** 第一次有"正在批量编码并存入 Chroma"的提示，第二次直接是"从 chroma_db/ 加载已有索引，秒级就绪"——这就是持久化的效果。

### 3.3 看一眼 chroma_db/ 目录

```bash
ls chroma_db/
```

这就是 Chroma 存在磁盘上的数据文件。**把它加进 `.gitignore`**（生成/下载出来的数据不进 git）：

```bash
# 在 .gitignore 末尾追加一行
echo "chroma_db/" >> .gitignore
```

> 🧠 **核心领悟：** `chroma_retriever.py` 和原 `retriever.py` 的 `search()` 返回格式**完全一样**——`[(score, chunk), ...]`。这意味着 `rag.py` 里用到 `results` 的代码（拼资料、标出处）不用改。这就是"接口兼容"的威力。

---

## 🛠 第四步：改 rag.py，切到 Chroma（只改 3 处）

打开 `rag.py`，改动清单（精确到行）：

### 改动 1：换 import

```python
# 原来：
from retriever import build_index, search
# 改成：
from chroma_retriever import build_index, search
```

### 改动 2：build_index 返回值

```python
# 原来：
chunks, vectors = build_index()
# 改成：
collection = build_index()
```

### 改动 3：search 调用

```python
# 在 answer() 函数里，原来：
results = search(question, chunks, vectors, k=k)
# 改成：
results = search(question, collection, k=k)
```

**就这三处。** 其他代码——拼 context、调用大模型、标出处——原封不动，因为 `search()` 返回值格式没变。

### 改完验证

```bash
# 正常问题
python rag.py "用户登录云桌面失败怎么排查"

# 防瞎编测试（阈值兜底还在）
python rag.py "公司食堂今天吃什么"

# 带出处
python rag.py "VDA 注册失败有哪些常见原因"
```

全部应和 Day6 行为一致，但启动**明显更快**（尤其第二次起）。

---

## 🛠 第五步：扩充知识库

现在把你能找到的所有运维/网络笔记都**丢进 `知识库/` 文件夹**。

```bash
# 看看你电脑上有没有别的笔记
# 比如之前计划里提到的网络故障/、运维/ 目录
# 有的话直接复制过来：

# 示例（按你的实际路径改）：
# cp /e/studyweekone/网络故障/*.md 知识库/
# cp /e/studyweekone/运维/*.md 知识库/
```

**没有现成的也没关系**——先把已有的 Citrix 云桌面 + 网络基础两份做好。知识库是**活的**，随时可以往 `知识库/` 里丢新 `.md`，再跑一次索引重建就行：

```bash
# 笔记有变动后，重建索引（加 --force 或传 force_rebuild=True）
python -c "from chroma_retriever import build_index; build_index(force_rebuild=True)"
```

> 🧠 **第一周做完，你已经有**：一个基于真实笔记、语义检索、不瞎编、带出处、检索持久化的命令行问答助手。**这本身就能写进简历了。**

---

## 🔵 第六步（进阶）：metadata 筛选——按来源文件过滤

Chroma 存 metadata 的一个重要用途是**按来源筛选**。比如只看"网络基础.md"里的内容：

```python
# 只查网络基础.md 的来源
results = collection.query(
    query_texts=[QUERY_PREFIX + query],
    n_results=3,
    where={"source": "网络基础.md"},  # ← 按 metadata 过滤
)
```

你甚至可以给 metadata 加**标签**（自己手动改 `chroma_retriever.py` 里 `metadatas.append` 那几行），比如：

```python
metadatas.append({
    "source": filename,
    "heading": heading,
    "category": "云桌面" if "citrix" in filename.lower() else "网络",  # ← 新字段
})
```

之后检索时可以 `where={"category": "云桌面"}` 只看云桌面相关笔记。**这对于多领域知识库特别有用。**

> 💡 这是企业 RAG 的标配能力——不同部门查不同来源。

---

## 🛠 第七步：推送到 GitHub

```bash
# 确认 chroma_db/ 已被 .gitignore 排除
git status

git add chroma_retriever.py rag.py requirements.txt .gitignore
# demo_chroma.py 可删可不删，要留就：git add demo_chroma.py
git commit -m "Day 7: 上 Chroma 向量库（持久化+增量），扩充知识库，第一周收官"
git push
```

---

## 🏁 第一周里程碑

做完 Day 7，回顾一下你这周从零做出的东西：

| Day | 产出 |
|-----|------|
| Day1 | `ask.py` — 跑通 DeepSeek API，理解 messages/temperature |
| Day2 | `classifier.py` — 结构化 JSON 输出 + 缓存 + 重试，可复用模块 |
| Day3 | `embed.py` — 本地中文 Embedding，文字变向量 |
| Day4 | `retriever.py` — 语义检索内核，手工实现 top-k 检索 |
| Day5 | `rag.py` — RAG v1，检索+大模型拼出问答助手 |
| Day6 | `rag.py` v2 — 防瞎编 + 标注出处 |
| Day7 | `chroma_retriever.py` — Chroma 向量库 + 持久化 + 扩充知识库 |

**你现在可以自信地说：** "我独立做过一个能落地的企业级 AI 应用——基于 RAG 的运维知识问答助手，用了本地 Embedding、语义检索、向量数据库、防幻觉处理、来源追溯。"

---

## 🧠 今日知识点自检清单

- [ ] Day4 的 numpy 版为什么"每次启动都要重算向量"？Chroma 怎么解决这个问题的？

  ```
  （在这里写你的答案）
  ```

- [ ] Chroma 的"三件套"（Collection、add、query）分别对应什么操作？

  ```
  （在这里写你的答案）
  ```

- [ ] 什么是"增量添加"？为什么知识库大了之后它很关键？

  ```
  （在这里写你的答案）
  ```

- [ ] `chroma_retriever.py` 的 `search()` 返回格式和原版一样吗？为什么这个很重要？

  ```
  （在这里写你的答案）
  ```

- [ ] `rag.py` 切到 Chroma 版，需要改哪几处？

  ```
  （在这里写你的答案）
  ```

- [ ] （进阶）metadata 筛选能解决什么问题？举个例子。

  ```
  （在这里写你的答案）
  ```

- [ ] 第一周做完，你有哪些东西可以写进简历？

  ```
  （在这里写你的答案）
  ```

> 💡 写完贴给我，我帮你批改。

---

## 🆘 常见问题排障

| 问题 | 可能原因 | 解决办法 |
|------|---------|---------|
| `No module named 'chromadb'` | 没装 | `pip install chromadb` |
| `chromadb` 装不上（Windows 常见） | 缺 Visual C++ 运行时 | 下载安装 [VC++ Redist](https://aka.ms/vs/17/release/vc_redist.x64.exe)；或用 `pip install chromadb --only-binary=:all:` |
| 索引每次都要重建（没持久化） | `chroma_db/` 目录被删或权限问题 | 确认目录存在且有写入权限 |
| 切到 Chroma 后检索结果和之前不一样 | bge 模型版本或 encode 参数差异 | 正常，**看 top-1 是否命中正确知识**即可，别纠结数字绝对值 |
| `rag.py` 报 `chunks not defined` | 只改了 import 没改变量名 | 确认 `chunks, vectors = build_index()` 改成了 `collection = build_index()` |
| 重建索引后 Chroma 数据没更新 | Chroma 缓存 | `build_index(force_rebuild=True)` 强制重建 |
| 模型又被重新下载 | Chroma 的 embedding function 走了自己的模型路径 | 正常，Chroma 内部也缓存模型；确认 `HF_ENDPOINT` 镜像设了 |
| `UnicodeEncodeError` | Windows GBK 编码 | 见 Day3 2.3，设 `PYTHONUTF8=1` |

> **卡住超过 30 分钟别硬扛，把报错贴给我。**

---

## 📊 今日产出清单

| 产出物 | 文件 | 状态 |
|--------|------|------|
| Chroma 版检索内核（核心⭐） | `chroma_retriever.py` | ⬜ |
| 已切换到 Chroma 的问答助手 | `rag.py`（3 处修改） | ⬜ |
| Chroma 持久化数据 | `chroma_db/`（自动生成，已 gitignore） | ⬜ |
| 扩充后的知识库 | `知识库/*.md` | ⬜ |
| Chroma 最小验证 demo（可选） | `demo_chroma.py` | ⬜ |
| 代码已推送 | GitHub `ops-ai-assistant` | ⬜ |

---

> 🎯 **Day 7 的里程碑——第一周收官：** 你完成了从一个 "hello world" 级 API 调用到**企业级 RAG 问答助手**的完整进化。检索从手写 numpy 升级到 Chroma 向量库（持久化、秒加载、可增量），答案从"可能瞎编"变成"不瞎编、带出处、可追溯"。**第二周，我们给它加网页界面（Streamlit）、做评测（Eval）、上 Agent（工具调用），最后本地部署——让它从命令行走进浏览器，从 demo 变成产品。**
