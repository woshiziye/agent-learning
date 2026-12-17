# 第二十章 项目 A：安全日志与告警分析 Agent · 参考解

## 20-1 新需求：连续时间跨度

把最终 return 的字典先存入 result，再加入以下几行。

    times = [seen[eid][0] for eid in ids]
    if times:
        result["span_seconds"] = max(times) - min(times)
    return result

默认 99−40=59，now=101 时 100−70=30，A8 为 0。将唯一的 fail 改为 ok，仍为 watch，但无跨度字段。

## 20-2 交一份分诊单

建议人工升级 A7。观察窗 [40,100) 内 e1、e2、e3 分别于 40、70、99 秒失败。还不能确认故障原因或实际影响用户数。追加 `("e2","A7",71,"fail")` 后同一编号的时间冲突，改为 review。

## 20-3 安全延伸

在测试文件的 Projects 类中写：

    expected = triage("lin", "A7", 100)
    self.assertEqual(triage("lin", "A7", 100, EVENTS[::-1]), expected)
    extra = [("e1", "B7", 42, "fail")]
    self.assertEqual(triage("lin", "A7", 100, EVENTS + extra), expected)

[回到正文](../../docs/p6/20.md) · [自检](checklist.md)
