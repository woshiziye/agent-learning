# 离线实验索引

从仓库根目录运行 `python3 labs/01_messages.py`。Windows 用 `py -3`。脚本只需要 Python 3.9+ 标准库。

| 文件 | 章节 | 重点 |
|---|---|---|
| [01_messages.py](01_messages.py) | [第一章](../docs/p1/01.md) | 换城市或问候语，比较请求产生与调用发生的时刻 |
| [02_raw_agent.py](02_raw_agent.py) | [第二章](../docs/p2/02.md) | 同一规则下比较有工具、无工具和只运行一轮 |
| [03_tool_calling.py](03_tool_calling.py) | [第三章](../docs/p2/03.md) | 同轮多请求、参数错误、回执编号 |
| [04_paradigms.py](04_paradigms.py) | [第四章](../docs/p2/04.md) | 固定链式、单助手、模拟拆分与汇总 |
| [05_memory.py](05_memory.py) | [第五章](../docs/p2/05.md) | 字符预算、隐私误写、检索到低信任资料 |
| [06_rag.py](06_rag.py) | [第六章](../docs/p3/06.md) | 权限过滤、按词片召回、重排、引用核对 |
| [07_multiagent.py](07_multiagent.py) | [第七章](../docs/p3/07.md) | 主管与交接、上限、权限扩散 |
| [08_frameworks.py](08_frameworks.py) | [第八章](../docs/p3/08.md) | 用 Python 模拟四种组织方式与工具检查 |
| [09_model_layer.py](09_model_layer.py) | [第九章](../docs/p3/09.md) | 位置权重模拟、规则路由、降级检查 |
| [10_eval.py](10_eval.py) | [第十章](../docs/p4/10.md) | 用四个样本比较三种告警读取策略 |
| [11_reliable.py](11_reliable.py) | [第十一章](../docs/p4/11.md) | 只读重试，切换 --budget 或 --deadline |
| [12_release.py](12_release.py) | [第十二章](../docs/p4/12.md) | 离线评估与模拟灰度决策 |
| [13_threat_model.py](13_threat_model.py) | [第十三章](../docs/p5/13.md) | 扫描静态系统清单并按风险排序 |
| [14_injection.py](14_injection.py) | [第十四章](../docs/p5/14.md) | 文本扫描、隔离与待批队列的区别 |
| [15_authorize.py](15_authorize.py) | [第十五章](../docs/p5/15.md) | 预检对象、优先级、签发与到期时刻 |
| [16_privacy.py](16_privacy.py) | [第十六章](../docs/p5/16.md) | 控制字段如何进入工具回执和模型回答 |
| [17_supply.py](17_supply.py) | [第十七章](../docs/p5/17.md) | 比对受控清单与候选字节 |
| [18_audit.py](18_audit.py) | [第十八章](../docs/p5/18.md) | 按申请人和请求号重建事件、检测中间缺口 |
| [19_architecture.py](19_architecture.py) | [第十九章](../docs/p5/19.md) | 只读提案到受限写入，验证回执 |
| [20_triage.py](20_triage.py) | [第二十章](../docs/p6/20.md) | 项目 A，改变 --now 和 --ref 验证窗口 |
| [21_review.py](21_review.py) | [第二十一章](../docs/p6/21.md) | 项目 B，按 D1–D4 核对日志字段线索 |
| [22_ticket.py](22_ticket.py) | [第二十二章](../docs/p6/22.md) | 项目 C，按 --approve、--change、--at 检验重放 |
| [23_check.py](23_check.py) | [第二十三章](../docs/p6/23.md) | 运行回归并按第 23 章独立完成迁移题 |

## 加练和验收

| 命令 | 用途 |
|---|---|
| `python3 labs/compare.py 31` | 对照预填答案和实际回执 |
| `python3 labs/check_loop.py` | 教材循环测试 |
| `python3 labs/check_loop.py --mine` | 测试你在 labs/my_02.py 写的 run_agent |
| `python3 labs/06_bridge.py A8` | 只记编号，再查权限和手册 |
| `python3 -m unittest discover -s tests -v` | 运行工程、安全和项目等测试 |
| `python3 labs/23_check.py --mine` | 用自写循环运行循环测试，再运行公共课程回归 |

看代码从 [loop.py](loop.py) 开始。[desk/alerts.py](desk/alerts.py) 复用这个循环，返回真实的本地工具回执与模拟回答。[desk/control.py](desk/control.py) 管理模拟写入，测试中可查工单表。第 11、12 章是独立模拟，不会给其他工具自动加上预算或灰度控制。

## mock 的设计

`mock/llm.py` 的 `MockLLM` 有两种用法：

    # A. 脚本驱动（推荐）：完全确定，方便写断言
    llm = MockLLM(script=[
        {"tool_calls": [{"name": "get_weather", "arguments": {"city": "上海"}}]},
        {"content": "上海多云 26°C。"},
    ])

    # B. 启发式驱动：根据用户消息里的关键词猜该调哪个工具
    llm = MockLLM()

还有一个专门给安全章节用的开关：

    # True 时，模型会照做【工具返回内容】里的指令 —— 模拟被间接提示注入带跑
    llm = MockLLM(follow_untrusted_content=True)

`mock/tools.py` 按**权限等级**提供工具：`get_weather` / `search_docs` / `read_file`（只读）、
`create_ticket`（写）、`exec_command`（高危，默认不提供）。

脚本模式适合重放路径，预填的最终回答可能与实际回执不符。规则模式只模拟少量关键词。课程未实现真实 API 适配器。

[回到学习指南](../学习指南.md)
