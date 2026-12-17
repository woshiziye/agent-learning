# 第二十一章 项目 B：代码审查与漏洞线索 Agent · 参考解

## 21-1 扩展日志规范

在许可字段元组中加入 `"duration_ms"`。D5 的 hits 应为 [3]，unknown 为 [2]，status 为 review。遗漏许可字段更新时会多报第 1 行。

## 21-2 写给作者的评审意见

示例意见：“D1 第 3 行会记录联系字段，违反 LOG-01。若只为追踪工单，可改为 ticket_id。请补一条输出只含工单号的测试。” `assess(["+ LOG ticket_id"])` 应返回 no_hit，两个列表为空。

## 21-3 安全延伸

对 `assess(["+ NOTE revised"] + PATCHES["D1"])` 断言 hits 等于 [4]。实际使用时把结论绑定到变更版本和位置。内容变化后重新检查，不能用旧批准覆盖新内容。

[回到正文](../../docs/p6/21.md) · [自检](checklist.md)
