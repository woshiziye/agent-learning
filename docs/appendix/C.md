# 附录 C　故障排查手册

先在包含 README.md 的项目根目录运行下面两条命令。macOS 和 Linux 可把 `python` 换成 `python3`，Windows 可换成 `py -3`。

    python -c "import sys, pathlib; print(sys.version, sys.executable, pathlib.Path.cwd())"
    python labs/01_messages.py 北京天气

| 症状 | 先查哪里 | 怎样恢复、如何验证 |
|---|---|---|
| 找不到 python | 解释器名称和版本 | 尝试上面的平台命令，确认 Python ≥ 3.9 |
| 找不到脚本 | 当前目录或路径斜杠 | 路径中应有 `labs/01_messages.py`，从项目根目录运行，不要重复进入 labs |
| 导入 mock、desk 或 loop 失败 | 是否把单文件复制到了外面 | 保留完整目录，直接执行 `python labs/10_eval.py` |
| 中文乱码 | 终端和文件编码 | 使用 UTF-8 终端与编辑器，试 `python -X utf8 labs/01_messages.py` |
| 改城市后回答没变 | 是规则路由还是脚本预填 | 对比 `MockLLM()` 和带 script 的写法，核对 tool 消息，别只看最后一行 |
| 第一轮有工具结果却显示未完成 | 步数按模型回复计 | 第 2 章场景 C 把上限改成 2 |
| --mine 找不到 my_02 | 未创建自己的实现 | 按第 2 章在 labs 内放置 my_02.py。教材测试可以不加 --mine |
| 配对测试报错 | assistant、tool 的先后和编号 | 同轮多个请求只记一次 assistant，每项回执复用自己对应的 id |
| 无权记录返回 unavailable | 身份和所属组 | 用 lin 查 A7 做正例，查 B7 做反例，不要靠关闭过滤“修复” |
| 没有触发审批 | 查询或入口过滤已结束 | 先看隔离记录，再对比第 14 章场景 C 和 D |
| 工单一直 pending 或 expired | 独立审批、提交时刻 | 对比 `python3 labs/22_ticket.py --approve --at 10` 和 `python3 labs/22_ticket.py --approve --at 11`，检查首次建单时批准是否还有效 |
| 多次运行都是 T1 | 进程退出后内存清空 | 在同一个 `Desk` 实例上提交同一请求两次，核对首次创建（`created`）与再次返回原工单号（`replay`）后仍只有一张工单 |
| 测试通过但自己的改动无效 | 测试到底导入了哪个实现 | 自写循环要加 --mine，新增测试以 test_ 开头，检查测试名实际出现在输出里 |
| 设置 AGENT_LLM 没变化 | 实验调用本地 MockLLM | 现有代码没有网络适配器，不需要密钥。真实集成的边界见[附录 D](D.md) |

定位时只保留 Python 版本、最短命令、预期和首条错误，使用合成输入重现问题。练习时建议每次只改一个条件，再运行相关测试。

[附录 B](B.md) · [目录](../../目录.md) · [附录 D](D.md)
