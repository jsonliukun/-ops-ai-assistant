# AI 应用工程 · 2 周冲刺计划（每日详版）

> 目标：14 天做出一个完整作品——**运维知识问答助手**（RAG + Eval + Agent + 本地部署）。
> 配套总览见 `AI应用工程_8周学习计划.md`，这份是它的"每日落地版"。
> **明天就从 Day 1 开始。**

---

## 怎么用这份文档

- 每天分 **🟢 核心（必做）** 和 **🔵 进阶（有空再做）**。只啃核心，14 天也能跑出完整作品。
- 每天固定节奏：**30 分钟看资料 → 大块时间动手写代码 → 10 分钟记笔记**。看是为了做，别只看不做。
- 卡住超过 **30 分钟** 别硬扛：把报错和代码贴给我，我帮你拆。
- 时间假设：平均每天 ~4 小时。完不成就顺延，**不断更是唯一的胜利标准**。
- 图标说明：📖=看什么　🛠=动手做什么　🧠=核心概念速记　⏱=预估时间

---

# 第一周：从 API 基本功到一个能用的问答助手

## 📅 Day 1（明天）— 立环境 + 大模型 API 跑通

🧠 **速记：** 大模型 API 的本质就是——你发一段消息（`messages`），它返回一段回复。`temperature` 控制随机性，要稳定就设 `0`。

- 学：`venv` 虚拟环境、环境变量存密钥、DeepSeek/OpenAI SDK、`chat.completions`、`system`/`user` 消息、`temperature`
- 📖：
  - DeepSeek 官方文档「快速开始 / 对话补全」 https://api-docs.deepseek.com
  - OpenAI Python SDK 说明 https://github.com/openai/openai-python （DeepSeek 用的就是这套，改个 `base_url`）
- 🛠 🟢 核心：
  - [ ] 作废泄露的旧 API key，重新生成，新 key 写进**环境变量**（`setx DEEPSEEK_API_KEY "xxx"`）
  - [ ] 建项目：`venv` + `.gitignore`（排除 key/缓存/xlsx）+ `requirements.txt` + GitHub 仓库 `ops-ai-assistant`
  - [ ] 写 `ask.py`：命令行输入一句话 → 调 DeepSeek → 打印回复（跑通即可）
- 🛠 🔵 进阶：
  - [ ] 让 `ask.py` 支持多轮对话（把历史 `messages` 带上）
- ⏱ ~4h　产出：一个能对话的命令行脚本 + 规范项目骨架

---

## 📅 Day 2 — 重构你的判定脚本 + 吃透结构化输出

🧠 **速记：** 让模型**只返回 JSON**，你的程序才能用它的结果。靠的是在 prompt 里把格式写死 + `temperature=0`。

- 学：把"能跑的脚本"拆成干净模块、结构化 JSON 输出、缓存为什么省钱、失败重试兜底
- 📖：（可选）DeepLearning.AI 免费短课《Building Systems with the ChatGPT API》 https://www.deeplearning.ai/short-courses/
- 🛠 🟢 核心：
  - [ ] 把 `run_for_rpa.py` 里的 AI 判定逻辑抽成独立模块 `classifier.py`，key 走环境变量
  - [ ] 写个 CLI：输入一个软件名 → 输出结构化判定（类别/版权/风险）
- 🛠 🔵 进阶：
  - [ ] 给它加缓存（复用你已有的 `ai_cache.json` 思路），笔记写清"缓存怎么省钱"
- ⏱ ~4h　产出：一个干净可复用的"AI 判定"模块

---

## 📅 Day 3 — Embedding 入门（语义检索的零件）

🧠 **速记：** Embedding 就是把一段文字变成**一串数字（向量）**；意思相近的文字，向量距离也近。用「余弦相似度」衡量近不近。
⚠️ DeepSeek 没有 embedding 接口，**我们用本地免费的中文模型 `BAAI/bge-small-zh-v1.5`**（离线、免费、中文好）。

- 学：embedding 是什么、余弦相似度、为什么向量能做"语义搜索"
- 📖：
  - `sentence-transformers` 文档快速开始 https://www.sbert.net
  - 模型卡 https://huggingface.co/BAAI/bge-small-zh-v1.5
  - （理解概念）B 站搜「embedding 词向量 原理」看一个 10 分钟的讲解
- 🛠 🟢 核心：
  - [ ] `pip install sentence-transformers`，加载 `bge-small-zh-v1.5`
  - [ ] 把一句话变成向量打印出来，看看它长什么样
  - [ ] 算两句话的余弦相似度（如"网卡坏了"和"网络适配器故障"应该很高）
- ⏱ ~3-4h　产出：能把文字变向量、能比相似度

---

## 📅 Day 4 — 手写语义检索内核

🧠 **速记：** 检索 = 把所有笔记段落都变成向量存好，来了一个问题也变成向量，找出**距离最近的几段**。

- 学：文本切分（按段/按标题）、批量 embedding、top-k 检索
- 🛠 🟢 核心：
  - [ ] 把 `网络基础.md` 按标题/段落切成若干块
  - [ ] 全部算 embedding，存进一个列表
  - [ ] 输入一句话（如"能 ping 通但打不开网页"）→ 返回最相关的 3 段
- 🛠 🔵 进阶：
  - [ ] 用 numpy 手写余弦相似度排序（别用现成库，理解原理）
- ⏱ ~4h　产出：**问答助手的检索内核**（这是整个项目的心脏）

---

## 📅 Day 5 — RAG v1：让它基于你的笔记回答

🧠 **速记：** RAG = 先用 Day4 的检索找到相关笔记，再把这几段**塞进 prompt** 让模型照着回答，而不是凭记忆瞎编。

- 学：RAG 完整链路（切分→检索→拼进 prompt→生成）、prompt 模板
- 📖：DeepLearning.AI 免费短课《LangChain: Chat with Your Data》——**只看原理，不必真用 LangChain**；或 B 站搜「RAG 原理」
- 🛠 🟢 核心：
  - [ ] 把 Day4 检索 + Day1 问答拼起来：问"某办公室多台电脑上不了网怎么查" → 它基于你的笔记给排障步骤
- ⏱ ~4-5h　产出：命令行版「运维问答助手 v1」——**你简历上的第二个 AI 作品（雏形）**

---

## 📅 Day 6 — 防瞎编 + 标注出处

🧠 **速记：** 企业最怕 AI 一本正经地胡说。两个办法：① prompt 里规定"只能根据给的资料回答，没有就说不知道"；② 回答里标出处。

- 学：prompt 约束、引用来源
- 🛠 🟢 核心：
  - [ ] 回答末尾标注"参考了笔记的哪几段"
  - [ ] prompt 加约束，再拿几个资料里没有的刁钻问题测它会不会硬编
- ⏱ ~3h　产出：一个**不瞎编、带出处**的助手

---

## 📅 Day 7（周末，可多投入）— 上向量库 Chroma + 扩充知识库

🧠 **速记：** 笔记多了，每次都重算向量太慢。向量数据库（Chroma）帮你**存好向量、快速检索、还能持久化**。

- 学：Chroma 的 collection、持久化、为什么需要专门的向量库
- 📖：Chroma 官方文档 Getting Started https://docs.trychroma.com
- 🛠 🟢 核心：
  - [ ] 把检索换成 Chroma
  - [ ] 知识库扩到你所有运维/网络笔记（`网络故障/`、`运维/` 都塞进去）
- ⏱ ~4h　产出：检索更快、知识更全的 v2 内核

---

## 🏁 第一周里程碑
做完 Day 7，你已经有一个**基于真实笔记、不瞎编、带出处的命令行问答助手**。这本身就能写进简历了。

---

# 第二周：做成产品 + 三个让你脱颖而出的能力

## 📅 Day 8（周末）— Streamlit 做网页界面

🧠 **速记：** Streamlit 让你用纯 Python 几十行写出网页，**完全不用学前端**。

- 学：Streamlit 基本组件、聊天界面
- 📖：Streamlit 文档《Build a basic LLM chat app》 https://docs.streamlit.io
- 🛠 🟢 核心：
  - [ ] 做一个网页：输入框提问 → 显示答案 + 引用来源
- ⏱ ~4-5h　产出：**浏览器里能点的「运维问答助手」**🎉

---

## 📅 Day 9 — Eval 上：构造评测集 ⭐ 你的分水岭

🧠 **速记：** 没有评测 = 不知道好坏 = 玩具。先要有一套"标准答案"。这一步 90% 的人跳过，所以你做了就赢。

- 学：怎么写评测集、检索命中率（正确那段有没有被检索到）
- 🛠 🟢 核心：
  - [ ] 写 20 个真实运维问答对（你太懂这个了，这是你的优势）
  - [ ] 写脚本测："每个问题，正确的那段笔记在不在检索出的 top3 里"
- ⏱ ~3-4h　产出：一个评测集 + 检索命中率数字

---

## 📅 Day 10 — Eval 下：跑分 + 找翻车原因

🧠 **速记：** 回答好不好可以"让另一个大模型当裁判"（LLM-as-judge），但更重要的是**找出它在哪类问题上翻车、为什么**。

- 学：回答质量评估、定位失败模式
- 🛠 🟢 核心：
  - [ ] 跑全量评测，统计准确率
  - [ ] 记录哪 3 类问题会翻车、原因是什么 → 写一份《评测报告》
- ⏱ ~4h　产出：一份评测报告——**面试时最能体现工程成熟度的东西**

---

## 📅 Day 11 — Agent 上：function calling 原理

🧠 **速记：** Function calling = 你告诉模型"我有这些工具"，模型**自己决定**要不要调、调哪个、传什么参数。它从"会说"变成"会动手"。

- 学：tools 定义、调用流程
- 📖：DeepSeek 文档 Function Calling 章节 https://api-docs.deepseek.com ；（可选）短课《Functions, Tools and Agents with LangChain》
- 🛠 🟢 核心：
  - [ ] 给助手加一个工具：查软件资产表（用 pandas 查你的 xlsx，如"研发部装了哪些高风险软件"）
- ⏱ ~4h　产出：一个会"查数据"的助手

---

## 📅 Day 12 — Agent 下：让模型自己选工具

- 🛠 🟢 核心：
  - [ ] 再加一个工具（如"查某软件是否需要授权"）
  - [ ] 让模型根据问题**自己决定调哪个工具**，跑通完整对话
- 🛠 🔵 进阶：
  - [ ] 把问答（RAG）和查数据（工具）合到同一个助手里
- ⏱ ~3-4h　产出：一个又能答、又能动手的助手

---

## 📅 Day 13 — 本地部署 Ollama（企业最值钱的一环）

🧠 **速记：** 制造业 + IPO 对数据安全极敏感，"能让 AI 在内网离线跑"很稀缺。你毕设用过 Ollama，已经入门。

- 学：Ollama 跑开源模型、把 RAG 切换成本地模型、本地 vs 云 API 的取舍
- 📖：Ollama 官网 https://ollama.com （下载 + `ollama run qwen2.5`）
- 🛠 🟢 核心：
  - [ ] Ollama 跑通一个本地模型，让助手**不联网也能回答**
- 🛠 🔵 进阶：
  - [ ] 写一段对比："本地模型 vs DeepSeek API" 在效果/速度/成本/安全上的差异
- ⏱ ~4h　产出：一个**内网可离线运行**的版本

---

## 📅 Day 14 — 沉淀输出：把作品变成名片

🧠 **速记：** 双非逆袭靠作品绕过学历筛选。做完不写出来 = 白做。

- 🛠 🟢 核心：
  - [ ] 写一份像样的 GitHub README：截图 + 能干什么 + 技术架构图 + 怎么跑
- 🛠 🔵 进阶：
  - [ ] 把 14 天的笔记整理成一篇技术复盘文，发掘金/公众号
- ⏱ ~4h　产出：**一个公开作品 + 一篇文章**——你的第二张名片 🎉

---

## 🏁 两周后你会有
- 一个完整的 AI 应用：RAG 问答 + 引用防瞎编 + 评测报告 + Agent 工具调用 + 本地离线部署
- 一个公开的 GitHub 项目 + 一篇技术文章
- 一套能讲清楚的能力：**"我独立做过一个能落地的企业级 AI 应用"**

---

## 📚 资源总清单（收藏这一处就够）

| 用途 | 资源 | 链接 |
|---|---|---|
| 大模型 API | DeepSeek 官方文档 | https://api-docs.deepseek.com |
| SDK | OpenAI Python SDK | https://github.com/openai/openai-python |
| 系统课（免费） | DeepLearning.AI 短课合集 | https://www.deeplearning.ai/short-courses/ |
| Embedding | sentence-transformers | https://www.sbert.net |
| 中文向量模型 | BAAI bge-small-zh | https://huggingface.co/BAAI/bge-small-zh-v1.5 |
| 向量库 | Chroma 文档 | https://docs.trychroma.com |
| 网页界面 | Streamlit 文档 | https://docs.streamlit.io |
| 本地模型 | Ollama | https://ollama.com |

---

## 红线（别碰，省下来的时间是你的）
- ❌ 不同时学全栈（前端+后端+算法+大数据）
- ❌ 不为大厂梦死磕刷题
- ❌ 不追新框架热闹——先用原生 SDK 把原理搞透，框架两天就会

> 卡住、报错、想不通，随时把代码贴给我。我们一天一天来。
