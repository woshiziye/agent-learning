# 第二十一章 项目 B：代码审查与漏洞线索 Agent · 参考解

<a id="ex-21-1"></a>

## 21-1 把 duration_ms 加入允许记录的字段

在许可字段元组中加入 `"duration_ms"`。D5 的 hits 应为 [3]，unknown 为 [2]，status 为 review。遗漏许可字段更新时会多报第 1 行。

<a id="ex-21-2"></a>

## 21-2 写一条作者可以照着修改的意见

示例意见：“D1 第 3 行会记录联系字段，违反 LOG-01。若只为追踪工单，可改为 ticket_id。请补一条输出只含工单号的测试。” `assess(["+ LOG ticket_id"])` 返回的 `status` 应为 `no_hit`，两个列表为空。

<a id="ex-21-3"></a>

## 21-3 变更新增一行，原来的行号还对吗

对 `assess(["+ NOTE revised"] + PATCHES["D1"])` 断言 hits 等于 [4]。实际使用时把结论绑定到变更版本和位置。内容变化后重新检查，不能用旧批准覆盖新内容。

[回到正文](../../docs/p6/21.md) · [自检](checklist.md)
