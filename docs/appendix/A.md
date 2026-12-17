# 附录 A　术语表

先找到运行时对应的对象，再记英文名。最后一列给出最短的验证方法。

| 中文 | English | 怎样在本书里看到它 |
|---|---|---|
| 大语言模型 | Large Language Model, LLM | 输入消息，输出下一段文字或调用请求。第 1 章用规则替代模型 |
| 词元 | token | 模型处理文本的单位。第 5 章只数字符，两者不能直接等同 |
| 上下文窗口 | context window | 一次请求可容纳的信息量，需预留输出空间 |
| 系统指令 | system instructions | 在 `loop.py` 看初始化的第一条消息 |
| 工具描述 | tool specification | `registry.specs()` 列出名称、用途和参数 |
| 数据结构约束 | schema | 第 3 章把 city 改成未支持的值，观察执行端检查 |
| 工具调用 | tool call | 第 1 章看到的动作提案，只说明想做什么 |
| 调用编号 | tool call ID | 请求与回执配对。一次业务请求可能包含多个调用编号 |
| 观察结果 | observation | 工具实际返回的信息，可能是错误 |
| 智能体 | agent | 第 2 章程序根据每轮模型回复继续执行或停止 |
| 工作流 | workflow | 第 4 章流程由预定分支或顺序控制 |
| 状态 / 记忆 | state / memory | 当前任务的消息与进度 / 后续任务可复用的资料 |
| 检查点 | checkpoint | 恢复任务时需要的状态快照，恢复前先核对哪些动作已执行 |
| 检索增强生成 | retrieval-augmented generation, RAG | 查资料、筛选证据、用证据回答 |
| 向量表示 | embedding | 用一组数字表示文本，用于计算相似性。第 6 章用词片重合作简化 |
| 候选数 / 重排 | top-k / reranking | 先保留若干候选，再用更精细的规则调整顺序 |
| 访问控制列表 | access control list, ACL | 第 6 章文档允许哪些用户或组读取 |
| 模型上下文协议 | Model Context Protocol, MCP | 第 8 章宿主与外部工具服务通信的约定 |
| 交接 | handoff | 第 7 章检查转给谁、带哪些字段、还剩几次 |
| 降级 | fallback | 第 9 章主路径失败时改走备用路径 |
| 评估 / 回归 | evaluation / regression test | 第 10 章按样本评分 / 改动后重测旧行为 |
| 退避 | backoff | 第 11 章等待 5、10 毫秒再试 |
| 幂等 | idempotency | 第 22 章重投同一建单请求，仍只有一张单 |
| 小流量发布 | canary release | 第 12 章先观察一部分请求，再决定是否扩大 |
| 信任边界 | trust boundary | 第 13 章标出数据由谁控制、在哪个位置重新检查 |
| 提示注入 | prompt injection | 资料中夹带的指令影响模型行为，见第 14 章 |
| 个人可识别信息 | personally identifiable information, PII | 第 16 章示例中的联系字段 |
| 来源证明 | provenance | 谁用什么过程构建了制品。第 17 章的摘要比对只覆盖完整性 |
| 审计轨迹 | audit trail | 第 18 章按身份和业务键还原提交事件 |

[目录](../../目录.md) · [附录 B](B.md)
