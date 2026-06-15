



# Day 1 · 执行手册 — 立环境 + 大模型 API 跑通

> **目标：** 90 分钟内，从零到跑通第一个大模型对话脚本。
> **核心理念：** 大模型 API 的本质就是——你发一段消息（`messages`），它返回一段回复。`temperature` 控制随机性，要稳定就设 `0`。

---

## 📋 今日任务清单

| # | 任务 | 类型 | 预计耗时 |
|---|------|------|----------|
| 1 | 理解核心概念 | 📖 学习 | 20 min |
| 2 | 生成 DeepSeek API Key + 写入环境变量 | 🛠 动手 | 10 min |
| 3 | 搭建项目骨架（venv + .gitignore + requirements.txt） | 🛠 动手 | 20 min |
| 4 | 写 ask.py：命令行一句话 → 调 API → 打印回复 | 🛠 动手 | 30 min |
| 5 | 进阶：多轮对话（带历史 messages） | 🔵 可选 | 30 min |
| 6 | 推送到 GitHub | 🛠 动手 | 10 min |
| — | **总计** | | **~2h** |

---

## 🧠 第一步：核心概念速记（先看懂，不动手）

### 1. 大模型 API 的工作方式是什么？

```
你（客户端）                          大模型（服务器）
    │                                      │
    │  POST /chat/completions              │
    │  {                                   │
    │    "model": "deepseek-chat",         │
    │    "messages": [                     │   ┌─────────────────────────┐
    │      {"role": "system",              │   │ 1. 读取所有 messages    │
    │       "content": "你是运维助手"},      │──▶│ 2. 理解上下文            │
    │      {"role": "user",                │   │ 3. 逐 token 生成回复     │
    │       "content": "ping不通怎么办"}     │   │ 4. 把回复拼进 messages   │
    │    ],                                │   │    返回给你              │
    │    "temperature": 0                  │   └─────────────────────────┘
    │  }                                   │
    │                                      │
    │  ◀────  {"choices": [{"message":     │
    │           {"role": "assistant",       │
    │            "content": "遇到ping不通..."}]}
```

**你只需要记住一件事：** 核心就是维护一个 `messages` 列表，每次把整个历史发过去，模型就返回下一个回复。

### 2. 三条消息角色

| 角色 | 谁说的 | 什么时候用 |
|------|--------|-----------|
| `system` | 你（开发者） | 设定 AI 的"人设"和行为规则，写在最前面 |
| `user` | 用户 | 用户提的问题 |
| `assistant` | AI | AI 之前的回复（多轮对话时拼回去） |

```python
messages = [
    {"role": "system", "content": "你是运维助手，回答要简洁、具体、可执行。"},
    {"role": "user", "content": "电脑连不上网怎么排查？"},
]
# → 这一整个列表发给 API，模型就知道「我是谁」「用户问了啥」
```

### 3. `temperature` 是什么？

```
temperature = 0   →  每次都选概率最高的词，结果稳定可复现（做判定、分类用这个）
temperature = 0.7 →  有一定随机性，回答更"有创意"（聊天用这个）
temperature = 1.5 →  胡说八道概率飙升
```

**Day 1 我们设 `0`，以后做分类判定也永远用 `0`。**

### 4. 为什么用 DeepSeek 而不是直接调 OpenAI？

- DeepSeek 的 API 格式**完全兼容** OpenAI SDK，你只需改一个 `base_url`
- 便宜：DeepSeek 百万 token 几毛钱，OpenAI 几美元
- 效果：中文场景 DeepSeek 不弱甚至更强

---

## 🛠 第二步：生成 API Key + 写入环境变量

### 2.1 作废旧 key，生成新 key

1. 打开 https://platform.deepseek.com → 登录
2. 左侧菜单 → **API Keys**
3. 如果有旧 key，点 **删除/作废**
4. 点 **创建新的 API Key** → 取名 `ops-ai-assistant` → 复制（只显示一次！）

### 2.2 写入环境变量（Windows）

打开 **PowerShell（管理员）**，执行：

```powershell
[System.Environment]::SetEnvironmentVariable('DEEPSEEK_API_KEY','sk-a59a05bc66b94f578eec852daed2924d','User')
```

**验证是否写入成功：**

```powershell
# 关闭当前终端，重新打开一个新的 PowerShell，执行：
echo $env:DEEPSEEK_API_KEY
# 应该输出 sk-xxxxxxxx
```

> ⚠️ **为什么用环境变量而不是写在代码里？**
> - 代码里写死 key → `git push` 到 GitHub → key 被扫到 → 被盗刷欠费
> - 环境变量 → key 只在你的电脑上，永远不进 git
> - 这是**工业标准做法**，面试被问到"你怎么管理密钥"就答这个

---

## 🛠 第三步：搭建项目骨架

### 3.1 创建项目目录结构

```bash
# 在 E:\studyweekone 下创建项目
cd E:\studyweekone
mkdir ops-ai-assistant
cd ops-ai-assistant
```

最终结构（Day 1 做完的样子）：
```
ops-ai-assistant/
├── .gitignore        # 排除不需要进 git 的文件
├── requirements.txt  # Python 依赖清单
├── ask.py            # 单轮对话脚本（核心产出）
├── ask_chat.py       # 多轮对话脚本（进阶产出）
└── README.md         # 项目说明（后补）
```

### 3.2 创建虚拟环境

```bash
# 在 ops-ai-assistant 目录下
python -m venv venv

# 激活（Windows Git Bash）：
source venv/Scripts/activate
# 终端前面出现 (venv) 就说明激活成功了

# 激活（Windows PowerShell）：
venv\Scripts\Activate.ps1
# 或
.\venv\Scripts\Activate.ps1
```

> 🧠 **为什么要虚拟环境？** 每个项目独立一套 Python 包，A 项目用 `openai==1.0`，B 项目用 `openai==0.28`，互不干扰。不装 venv，三个月后你的电脑就是"依赖地狱"。

### 3.3 创建 `.gitignore`

在项目根目录新建 `.gitignore`，复制以下内容：

```gitignore
cat > .gitignore <<'EOF'
# 虚拟环境
venv/
.venv/

# 敏感信息 — 绝不能提交！
.env
*.key
*_secret*

# Python 缓存
__pycache__/
*.py[cod]
*.pyo

# IDE
.vscode/
.idea/
*.swp
*.swo

# 系统文件
.DS_Store
Thumbs.db
desktop.ini

# 临时文件
*.log
*.tmp
*.json   # 注意：如果你要提交缓存文件，把这条去掉或细化
EOF
```

> 🧠 **核心原则：** 凡是能"生成"/"下载"/"安装"出来的东西都不进 git，只有你手写的源码进。

### 3.4 创建 `requirements.txt`

```txt
openai>=1.0.0
python-dotenv>=1.0.0
```

安装依赖：

```bash
# 确保 venv 已激活（终端前有 (venv)）
pip install -r requirements.txt
```

---

## 🛠 第四步：写 ask.py（今日核心产出）

### 4.1 完整代码

创建 `ask.py`，复制以下代码：

```python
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
        temperature=0,           # 0 = 稳定输出，做判定/问答都推荐用 0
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
```

### 4.2 跑起来！

```bash
# 激活 venv（如果还没激活）
source venv/Scripts/activate

# 测试！从简单到复杂，每个跑一遍感受一下
python ask.py "你好，请用一句话介绍你自己"

python ask.py "路由器重启后还是连不上网，排查步骤是什么？"

python ask.py "Windows 防火墙导致某个软件连不上服务器，怎么排查？"
```

### 4.3 体验 `temperature` 的效果（可选实验）

把 `temperature=0` 改成 `temperature=1.5`，同一条问题跑 3 次，看看回复有什么不同。然后改回来。

这是因为 `temperature` 越高，模型越可能选"不那么确定"的词，结果就越不可预测。

---

## 🔵 第五步（进阶）：多轮对话

### 5.1 `ask_chat.py` 完整代码

创建 `ask_chat.py`：

```python
"""
Day 1 进阶产出：命令行多轮对话脚本
用法：python ask_chat.py
      然后逐行输入问题，输入 q 退出
"""
import os
import sys
from openai import OpenAI

# ── 1. 读取密钥 ──
api_key = os.getenv("DEEPSEEK_API_KEY")
if not api_key:
    print("❌ 未找到 DEEPSEEK_API_KEY 环境变量")
    sys.exit(1)

# ── 2. 创建客户端 ──
client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

# ── 3. 初始化 messages，system 在最前面 ──
messages = [
    {
        "role": "system",
        "content": (
            "你是一个运维工程师助手，回答简洁、具体、可执行。"
            "记住之前的对话内容，可以根据上下文理解用户的后续问题。"
        ),
    }
]

print("=" * 60)
print("🤖 运维助手 · 多轮对话模式")
print("   输入你的问题，AI 会记住之前的对话")
print("   输入 q 或 quit 退出")
print("=" * 60)

# ── 4. 对话循环 ──
while True:
    # 获取用户输入
    user_input = input("\n🧑 你：").strip()
    if not user_input:
        continue
    if user_input.lower() in ("q", "quit", "exit", "退出"):
        print("👋 再见！")
        break

    # 把用户消息追加到 messages
    messages.append({"role": "user", "content": user_input})

    # 调用 API（把整个 messages 历史发过去）
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,   # ← 关键：每次都带完整历史
            temperature=0,
            max_tokens=2000,
        )

        answer = response.choices[0].message.content
        print(f"\n🤖 AI：{answer}")

        # 把 AI 的回复也追加到 messages（下次对话时带上）
        messages.append({"role": "assistant", "content": answer})

    except Exception as e:
        print(f"\n❌ 调用失败：{e}")
        # 把刚才失败的用户消息移除，避免历史污染
        messages.pop()
```

### 5.2 测试多轮对话

```bash
python ask_chat.py
```

测试这个场景，体会"上下文记忆"：

```
🧑 你：什么是 ping 命令？
🤖 AI：（回答 ping 的作用和用法）

🧑 你：它默认发送几个包？          # ← 注意：AI 知道"它"指的是 ping
🤖 AI：（基于上文回答 ping 的包数量）

🧑 你：如果全部超时说明什么？
🤖 AI：（不需要重复"ping"这个词，基于上文推理）
```

> 🧠 **核心领悟：** "多轮对话"不是什么黑科技。它就是——**每次把之前的所有 messages 原样拼回去发给模型**。你维护好 `messages` 列表，DeepSeek 就能"记得"之前聊了什么。

---

## 🛠 第六步：推送到 GitHub

```bash
# 在 ops-ai-assistant 目录下
git init
git add .
git commit -m "Day 1: 立环境 + 跑通 DeepSeek API，含单轮和多轮对话脚本"

# 在 GitHub 网页上创建新仓库 ops-ai-assistant（不要勾选 README）
# 然后：
git remote add origin https://github.com/jsonliukun/-ops-ai-assistant.git
git branch -M main
git push -u origin main
```

---

## 🧠 今日知识点自检清单

睡前花 2 分钟，用自己的话回答下面几个问题（能答上来就算学到了）：

- [x] 大模型 API 的请求本质是什么？（提示：是 HTTP 的什么方法？给什么格式的数据，收到什么？）

  ```
  ❌ 不太对 — 本质是一次 HTTP POST 请求。

  你（客户端）发送一个 JSON 包到 https://api.deepseek.com/chat/completions，
  包里装着 model（用什么模型）和 messages（对话历史）。
  服务器处理完后，返回另一个 JSON 包，里面是 choices[0].message.content —
  也就是 AI 的回复文本。API key 只是身份证，不是请求内容的核心。

  一句话：POST 一段 JSON 过去，收到一段 JSON 回来。
  ```

- [x] `system`、`user`、`assistant` 三条消息分别是什么？

  ```
  system是系统输入的内容，提前写给模型的提示词，user是用户的问题，assistant是模型的回答

  ✅ 正确。
  ```

- [x] `temperature=0` 和 `temperature=1.0` 的区别是什么？什么时候用 0？

  ```
  这个就是模型的稳定性，temperature越低它的回复相关性就越高，1.0要更有想象力一些，用0的时候都是写科学严谨的场合

  ✅ 正确。补充：temperature=0 意味着每次都选概率最高的词，结果可复现；
  做分类、判定、问答都用 0。聊天/写文章才用 0.7~1.0。
  ```

- [x] `messages` 列表在多轮对话里是怎么维护的？

  ```
  每轮对话开始和结束后都把用户消息和ai的回复都追加到message里，然后重新创建一个response，来保留完整历史

  ⚠️ 后半句有误。"重新创建一个 response"不对 — response 是 API 返回给你的，不是你创建的。
  正确流程是：
    ① 用户输入 → append 到 messages
    ② 把整个 messages 发给 API → 拿到 response
    ③ 从 response 里提取 AI 回复 → append 到 messages
    ④ 下一轮重复 ①
  不是"创建 response"，而是"带着完整 messages 再次调用 API 获取新的 response"。
  ```

- [x] 为什么 API key 不能写在代码里？环境变量的方案好在哪？

  ```
  api key写在代码里有泄露的风险，环境变量只要写一次key，在代码里用变量名代替即可

  ⚠️ 漏了关键一步。代码写死 key → git push 到 GitHub → 被自动扫描机器人抓到 → 被盗刷欠费。
  环境变量的核心优势是：key 不在源码文件里 → 不进 git → GitHub 上看不到 → 不会泄露。
  代码里只有 os.getenv("DEEPSEEK_API_KEY") 这个变量名，没有实际值。
  这是工业标准做法，面试就答这个。
  ```

- [x] 虚拟环境 venv 解决了什么问题？

  ```
  不同项目使用的版本可能不同，为了环境的可维护性

  ✅ 正确。补充：每个项目一个独立的 Python 环境和 site-packages 目录，
  A 项目装 openai==1.0，B 项目装 openai==0.28，互不干扰。
  不装 venv，几个月后依赖冲突会让所有项目都跑不起来（"依赖地狱"）。
  ```

- [x] 调用一次 API 大概花多少 token？（从今天实际跑的日志里看）

  ```
  我不会调用日志，但终端里有输出，一般看对话长短，短的50左右，长的将近500
  ```

  💡 跑完 ask.py 后终端最后会打印：
    📊 Token 用量：输入 XX + 输出 XX = 共 XX tokens
  这个数字就是你这次调用的实际消耗。你的估算偏低 — 一次问答
  输入一般就有几百 token（system prompt + 用户问题），输出也有几百。
  下次跑完看一眼那个数字就行。

  

---

## 🆘 常见问题排障

| 问题 | 可能原因 | 解决办法 |
|------|---------|---------|
| `openai module not found` | 没装依赖或 venv 没激活 | `pip install openai`，确认终端前有 `(venv)` |
| `401 Unauthorized` | API key 错了或过期 | 去 DeepSeek 后台重新生成 |
| `环境变量读不到` | 设置变量后没重启终端 | 关掉终端重新打开 |
| `connection error` | 网络问题 | 检查是否开了 VPN/代理 |
| `命令行中文乱码` | Git Bash 编码问题 | PowerShell 里跑 `chcp 65001` 切 UTF-8 |

> **卡住超过 30 分钟别硬扛，把报错贴给我。**

---

## 📊 今日产出清单

| 产出物 | 文件 | 状态 |
|--------|------|------|
| 可用的 DeepSeek API Key | 环境变量 `DEEPSEEK_API_KEY` | ⬜ |
| 规范的 Python 项目 | `ops-ai-assistant/` | ⬜ |
| 单轮对话脚本 | `ask.py` | ⬜ |
| 多轮对话脚本（进阶） | `ask_chat.py` | ⬜ |
| GitHub 仓库 | `github.com/你的用户名/ops-ai-assistant` | ⬜ |

---

> 🎯 **Day 1 的里程碑：** 你从命令行敲一句话，DeepSeek 回到命令行打印结果。这就是 AI 应用工程的起点。Day 2 我们让它输出结构化 JSON，开始接近"工程化"。
