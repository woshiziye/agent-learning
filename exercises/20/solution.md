# 第二十章 项目 A：安全日志与告警分析 Agent · 参考解

<a id="ex-20-1"></a>

## 20-1 计算首次和末次失败的时间差

[回到 20.2 · 时间窗口与事件去重](../../docs/p6/20.md#s2)

在 [triage 返回之前](../../labs/desk/triage.py#L25-L31) 找 `ids`。它只含去重后的失败编号。`seen[eid]` 的第一个值是时刻，第二个是事件类型。先把编号换回时间，再求首尾差。

把最终 return 的字典先存入 result，再加入以下几行。

    times = [seen[eid][0] for eid in ids]
    if times:
        result["span_seconds"] = max(times) - min(times)
    return result

默认 99−40=59，now=101 时 100−70=30，A8 为 0。将唯一的 fail 改为 ok，仍为 watch，但无跨度字段。

<a id="ex-20-2"></a>

## 20-2 根据事件编号写一份处理建议

[回到 20.3 · 判定依据与事件编号](../../docs/p6/20.md#s3)

按 [合成事件表](../../labs/desk/triage.py#L4-L10) 核对每个编号。观察时刻为 100，因此 e4 还不属于本次统计，e2 虽有两行也只有一个编号。记录冲突时先转人工，再查哪条原始记录可靠。

建议人工升级 A7。观察窗 [40,100) 内 e1、e2、e3 分别于 40、70、99 秒失败。还不能确认故障原因或实际影响用户数。追加 `("e2","A7",71,"fail")` 后同一编号的时间冲突，改为 review。

<a id="ex-20-3"></a>

## 20-3 检验其他告警和到达顺序的影响

[回到 20.4 · 冲突与迟到事件](../../docs/p6/20.md#s4)

把下面三条检查放到 [Projects.test_window](../../tests/test_course.py#L173-L181) 方法体里。[triage](../../labs/desk/triage.py#L17-L25) 应先筛选告警，再核对事件编号。否则即使 B7 不在当前统计范围内，也可能错误触发 A7 的冲突。

    expected = triage("lin", "A7", 100)
    self.assertEqual(triage("lin", "A7", 100, EVENTS[::-1]), expected)
    extra = [("e1", "B7", 42, "fail")]
    self.assertEqual(triage("lin", "A7", 100, EVENTS + extra), expected)

[回到正文](../../docs/p6/20.md) · [自检](checklist.md)
