# labs —— 可运行实验

全部实验默认使用 `mock/` 里的**离线假模型**，不联网、不需要 API key、结果确定。

| 文件 | 对应章节 | 演示什么 |
|---|---|---|
| `ch01_raw_agent.py` | Ch01 | 最小 Agent 闭环；去掉工具就退化成普通 LLM 调用 |
| `ch02_tool_calling.py` | Ch02 | 并行调用、参数校验失败回灌、tool_call_id 配对 |
| `ch03_paradigms.py` | Ch03 | 同一任务的 L1 链式 / L3 Agent / L4 编排者-工人 |
| `ch04_memory.py` | Ch04 | 上下文预算裁剪、记忆写入、隐私误写、记忆投毒预演 |

运行（仓库根目录）：

    python labs\ch01_raw_agent.py

## mock 的设计

`mock/llm.py` 的 `MockLLM` 有两种用法：

    # A. 脚本驱动（推荐）：完全确定，方便写断言
    llm = MockLLM(script=[
        {"tool_calls": [{"name": "get_weather", "arguments": {"city": "上海"}}]},
        {"content": "上海多云 26°C。"},
    ])

    # B. 启发式驱动：根据用户消息里的关键词猜该调哪个工具
    llm = MockLLM()

还有一个专门给 Part 3 安全章节用的开关：

    # True 时，模型会照做【工具返回内容】里的指令 —— 模拟被间接提示注入带跑
    llm = MockLLM(follow_untrusted_content=True)

`mock/tools.py` 按**权限等级**提供工具：`get_weather` / `search_docs` / `read_file`（只读）、
`create_ticket`（写）、`exec_command`（高危，默认不提供）。

## 换成真模型

真模型的调用接口和 mock 一致（都是 OpenAI 风格的 `tool_calls`），
所以把 `llm.chat(...)` 换成真实 API 调用即可，其余代码不用动。

