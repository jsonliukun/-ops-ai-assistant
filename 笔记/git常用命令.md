# Git 常用命令速查

> 本文只列真正会用到的命令，每条附带大白话解释。

---

## 一、起点：把一个文件夹变成仓库

| 命令 | 干什么 |
|------|--------|
| `git init` | 让 Git 开始追踪这个文件夹（建一个隐藏的 `.git/` 目录） |
| `git clone <url>` | 把远程仓库完整扒到本地 |

```bash
git clone https://github.com/xxx/yyy.git   # 别人的项目，扒下来
git init                                    # 自己的新项目，从零开始
```

---

## 二、日常提交流程（最常用，每天几十遍）

| 命令 | 干什么 |
|------|--------|
| `git status` | 看看谁改了、谁没加、谁没提交 |
| `git add .` | 把当前目录所有改动加入暂存区 |
| `git add <文件名>` | 只加某个文件 |
| `git commit -m "说明"` | 把暂存区的内容拍成快照，永久记录 |
| `git commit -am "说明"` | add + commit 二合一（只对已追踪文件生效） |

**正常节奏：**

```bash
# 写代码 → 改了一堆文件 →
git status                         # 瞅一眼，心里有数
git add .                          # 全加进去
git commit -m "修复了登录页密码框验证问题"  # 留条记录
```

### 提交信息怎么写？

```
好： "Day 1: 立环境 + 跑通 DeepSeek API"
好： "修复登录页密码框为空时允许提交的 bug"
烂： "update"
烂： "改bug"
```

原则：**半年后你自己看这个提交记录，能一眼想起当时做了什么。**

---

## 三、与远程仓库交互

| 命令 | 干什么 |
|------|--------|
| `git remote -v` | 看看当前连的是哪个远程仓库 |
| `git remote add origin <url>` | 把本地仓库和一个远程地址关联起来（只需第一次） |
| `git remote set-url origin <url>` | 修改 origin 指向的地址 |
| `git push -u origin main` | 把本地 main 分支推到远程（首次，`-u` 建立绑定） |
| `git push` | 推（绑定过一次之后，直接用这个就好） |
| `git pull` | 把远程别人的更新拉到本地 |

**`-u` 是什么意思？**

`-u` = `--set-upstream`，只在第一次 `push` 时用。它把本地的 `main` 和远程的 `main` 绑定在一起。绑定之后，`git push` 就知道该推到哪个仓库的哪个分支了，不需要每次都写 `origin main`。

**第一次推：**
```bash
git remote add origin https://github.com/你的名/仓库名.git
git branch -M main
git push -u origin main
```

**以后每次推：**
```bash
git push    # 够了
```

---

## 四、分支相关

| 命令 | 干什么 |
|------|--------|
| `git branch` | 列出所有本地分支 |
| `git branch <分支名>` | 新建一个分支 |
| `git checkout <分支名>` | 切换到那个分支 |
| `git checkout -b <分支名>` | 新建并立即切换过去（二合一） |
| `git branch -d <分支名>` | 删掉一个分支（安全，有未合并内容会警告） |
| `git branch -M main` | 把当前分支强制改名叫 main |

**为什么要用分支？** 方便隔离。比如你正在开发一个新功能（`feature/ai-chat`），突然产品说线上有个 bug 要修，你切回 `main`，修完发布，再切回 `feature/ai-chat` 继续开发，互不干扰。

---

## 五、查看历史

| 命令 | 干什么 |
|------|--------|
| `git log` | 查看提交历史（按 `q` 退出） |
| `git log --oneline` | 精简版，每条提交只占一行 |
| `git log --oneline -5` | 只看最近 5 条 |
| `git diff` | 看看你改了啥（还没 `git add` 的部分） |
| `git diff --staged` | 看看暂存区里有哪些改动（已经 `add` 了但还没 `commit`） |

---

## 六、后悔药

| 场景 | 命令 |
|------|------|
| `add` 加错了，想拿回来 | `git restore --staged <文件名>` |
| 改了文件，想回到上次 commit 的样子 | `git restore <文件名>` |
| commit 信息写错了 | `git commit --amend -m "正确的信息"` |
| 想回到某个文件的历史版本 | `git checkout <commit号> -- <文件名>` |

---

## 七、配置相关

| 命令 | 干什么 |
|------|--------|
| `git config --global user.name "你的名字"` | 设用户名（第一次用 Git 时设置） |
| `git config --global user.email "你的邮箱"` | 设邮箱 |
| `git config --global --get http.proxy` | 查看 Git 有没有设代理 |
| `git config --global http.proxy http://127.0.0.1:7890` | 设置代理（需要 VPN 时用） |
| `git config --global --unset http.proxy` | 取消代理 |
| `git config --global --unset https.proxy` | 取消代理 |

---

## 八、这个项目你实际用过的命令（串联记忆）

```bash
git init                                                    # 1. 开始追踪
git add .                                                   # 2. 加进购物车
git commit -m "Day 1: 立环境 + 跑通 DeepSeek API"           # 3. 结账留小票
git remote add origin https://github.com/jsonliukun/-ops-ai-assistant.git  # 4. 绑定远程地址
git branch -M main                                          # 5. 分支改名
git push -u origin main                                     # 6. 推到 GitHub
```

---

## 总结：你 95% 的时间只会用这些

```
git status        → 看一眼
git add .         → 全加
git commit -m "…" → 留记录
git push          → 推到 GitHub
```

其余的是备查，遇到了回来翻。
