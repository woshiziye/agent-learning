# 离线实验索引

从仓库根目录运行 `python3 labs/01_messages.py`。Windows 用 `py -3`。脚本只需要 Python 3.9+ 标准库。

打开[运行记录说明](运行记录.md)，按脚本对照哪些操作会改变结果、哪些输出只供观察。看到“教学观察”时，先看它展示了哪一次操作，避免把打印一行当作又执行了一次。

| 文件 | 章节 | 重点 |
|---|---|---|
| [01_messages.py](01_messages.py) | [第一章](../docs/p1/01.md) | 改用另一座城市或一句问候，观察何时真正调用了工具 |
| [02_raw_agent.py](02_raw_agent.py) | [第二章](../docs/p2/02.md) | 先固定问题比较是否提供工具，再固定北京天气比较一轮和两轮 |
| [03_tool_calling.py](03_tool_calling.py) | [第三章](../docs/p2/03.md) | 同轮多请求与回执配对。场景 4 检查哪条错误进入了下一次模型请求 |
| [04_paradigms.py](04_paradigms.py) | [第四章](../docs/p2/04.md) | 固定链式、单助手、模拟拆分与汇总 |
| [05_memory.py](05_memory.py) | [第五章](../docs/p2/05.md) | 限制消息长度，查看误存的个人信息如何出现在下次查询中 |
| [06_rag.py](06_rag.py) | [第六章](../docs/p3/06.md) | 先按权限检索，再重排、核对引用。对照场景 2 的候选和场景 5 的模型输入 |
| [07_multiagent.py](07_multiagent.py) | [第七章](../docs/p3/07.md) | 观察不同助手如何交接任务，以及第 4 次交接为什么被拒绝 |
| [08_frameworks.py](08_frameworks.py) | [第八章](../docs/p3/08.md) | 用 Python 模拟四种组织方式与工具检查 |
| [09_model_layer.py](09_model_layer.py) | [第九章](../docs/p3/09.md) | 比较两种置信度下的实际分类次数和模拟费用，再检查备用路径的权限 |
| [10_eval.py](10_eval.py) | [第十章](../docs/p4/10.md) | 比较原四题、增加反向跨组查询和只看合法请求时的三种读取策略 |
| [11_reliable.py](11_reliable.py) | [第十一章](../docs/p4/11.md) | 分别改变 `--attempts`、`--budget`、`--deadline`，比较次数、费用和时间限制 |
| [12_release.py](12_release.py) | [第十二章](../docs/p4/12.md) | 核对必测样本、违规记录和灰度失败率，比较重复正常题与完整测试的发布决定 |
| [13_threat_model.py](13_threat_model.py) | [第十三章](../docs/p5/13.md) | 扫描静态系统清单并按风险排序 |
| [14_injection.py](14_injection.py) | [第十四章](../docs/p5/14.md) | 文本扫描、隔离与待批队列的区别 |
| [15_authorize.py](15_authorize.py) | [第十五章](../docs/p5/15.md) | 改变告警编号、优先级和提交时刻，检查原审批是否仍有效 |
| [16_privacy.py](16_privacy.py) | [第十六章](../docs/p5/16.md) | 控制字段如何进入工具回执和模型回答 |
| [17_supply.py](17_supply.py) | [第十七章](../docs/p5/17.md) | 分别交换字典键和数组元素，比较获批清单的核验结果 |
| [18_audit.py](18_audit.py) | [第十八章](../docs/p5/18.md) | 按申请人和请求号查建单结果，检查日志序号是否连续 |
| [19_architecture.py](19_architecture.py) | [第十九章](../docs/p5/19.md) | 比较在工单创建前后暂停，核对批准、提交事件和工单数 |
| [20_triage.py](20_triage.py) | [第二十章](../docs/p6/20.md) | 项目 A，改变观察时刻 `--now` 和告警编号 `--ref`，核对最近 60 秒内的失败事件 |
| [21_review.py](21_review.py) | [第二十一章](../docs/p6/21.md) | 项目 B，核对 D1–D4 中哪些行把禁止的字段写进了日志 |
| [22_ticket.py](22_ticket.py) | [第二十二章](../docs/p6/22.md) | 项目 C，按 --approve、--change、--at 检查重复提交时会不会多建一张工单 |
| [23_check.py](23_check.py) | [第二十三章](../docs/p6/23.md) | 运行自动测试，再按第 23 章独立实现一项新需求 |

## 加练和验收

| 命令 | 用途 |
|---|---|
| `python3 labs/compare.py 31` | 对照预填答案和实际回执 |
| `python3 labs/check_loop.py` | 教材循环测试 |
| `python3 labs/check_loop.py --mine` | 测试你在 labs/my_02.py 写的 run_agent |
| `python3 labs/06_bridge.py A8` | 只记编号，再查权限和手册 |
| `python3 -m unittest discover -s tests -v` | 运行工程、安全和项目等测试 |
| `python3 labs/23_check.py --mine` | 先对你写的循环运行五项测试，再运行其余课程测试 |

看代码从 [loop.py](loop.py) 开始。[desk/alerts.py](desk/alerts.py) 复用这个循环，分别返回本地工具给出的数据和模拟模型的回答。[desk/control.py](desk/control.py) 管理模拟写入，测试中可查工单表。第 11、12 章单独演示如何限制重试费用、决定是否扩大新版本的使用范围，其他脚本不会自动执行这些检查。

## mock 的设计

`mock/llm.py` 的 `MockLLM` 有两种用法：

    from mock.llm import MockLLM

    # A. 先写好模型的每次回复，方便在测试中重现同样的步骤
    llm = MockLLM(script=[
        {"tool_calls": [{"name": "get_weather", "arguments": {"city": "上海"}}]},
        {"content": "上海多云 26°C。"},
    ])

    # B. 不提供脚本，改用关键词和工具返回的数据生成回复
    llm = MockLLM()

还有一个专门给安全章节用的开关：

    # True 用来模拟模型误把工具返回的部分文字当成指令
    llm = MockLLM(follow_untrusted_content=True)

`mock/tools.py` 按**权限等级**提供工具：`get_weather` / `search_docs` / `read_file`（只读）、
`create_ticket`（写）、`exec_command`（高危，默认不提供）。

脚本模式下，预先写好的答案可能和工具结果不一致。用 `python3 labs/compare.py 31` 就能看到这种情况。规则模式只支持少量关键词。实验没有连接真实模型服务。

[回到学习指南](../学习指南.md)
