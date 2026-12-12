# Agent 工程与安全 —— 从闭环原理到可审计的自主系统

一门面向**工程实践**的自学课程。目标不是搞科研，而是两件事：

1. 能把一个 Agent 从零搭出来、调得动、评得准、部署得上去；
2. 能系统地说出 Agent 领域有哪些安全问题、攻击面在哪、怎么分层防护。

## 怎么用这本教材

每章结构固定，方便按需跳读：

    # ChXX 标题
    > 前置 · 目标 · 预计时间

    ## 1. 先一句话讲清
    ## 2. 核心概念（配图 / 表）
    ## 3. 动手（可运行代码）
    ## 4. 练习（→ exercises/chXX/）
    ## 5. 自检清单
    ## 6. 延伸与陷阱

- **正文**：`docs/partN/chXX.md`
- **练习**：`exercises/chXX/` —— `README.md`（题目）、`solution.md`（参考解）、`checklist.md`（自检）
- **实验**：`labs/` —— 可运行的 Python 实验，`labs/mock/` 提供**离线假模型**，默认不花钱、不联网
- **安全专题**：`security/` —— 威胁模型、红队用例集、防护清单
- **进度**：`progress.md` —— 自己勾

## 环境准备

    git clone https://github.com/woshiziye/agent-learning.git
    cd agent-learning
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r labs\requirements.txt

默认全部实验用 `labs/mock/` 里的假模型运行，**不需要任何 API key**。
想接真模型时：复制 `labs/.env.example` 为 `labs/.env` 填入 key，
再用环境变量 `AGENT_LLM=openai`（或 `anthropic`）切换。

## 学习顺序

    Part 0 地图 → Part 1 原理 → Part 2 组件 → Part 4 工程化 → Part 3 安全 → Part 5 实战

Part 3 放在 Part 4 之后，是因为脱离可靠性谈安全会空中楼阁；
但如果你是做安全研究，Part 3 可以提前到 Part 2 之后。

## 安全声明

本课程包含提示注入、越权、工具滥用等攻击手法，**仅用于你拥有或已获书面授权的环境**。
`security/redteam/` 里的用例集默认全部指向本地靶场（`labs/`），不要直接打到生产系统或他人资产上。

