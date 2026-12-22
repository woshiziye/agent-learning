# 第二十一章 项目 B：代码审查与漏洞线索 Agent · 参考解

<a id="ex-21-1"></a>

## 21-1 把 duration_ms 加入允许记录的字段

[回到 21.1 · 代码变更与证据定位](../../docs/p6/21.md#s1)

在 [PATCHES](../../labs/desk/review.py#L6-L10) 里新增 `"D5": ["+ LOG duration_ms", "+ LOG extra", "+ LOG note"]`。先运行 `python3 labs/21_review.py D5`，再改 [assess 的允许列表](../../labs/desk/review.py#L20-L28) 重跑。只应该有第 1 行从未知列表消失。

在许可字段元组中加入 `"duration_ms"`。D5 的 hits 应为 [3]，unknown 为 [2]，status 为 review。遗漏许可字段更新时会多报第 1 行。

<a id="ex-21-2"></a>

## 21-2 写一条作者可以照着修改的意见

[回到 21.2 · 未知结果与人工复核](../../docs/p6/21.md#s2)

回到 [D1 的原始四行](../../labs/desk/review.py#L5-L10)，核对第 3 行的字段与 [LOG-01 的判定](../../labs/desk/review.py#L17-L28)。意见里留下能定位的版本和行号，让作者知道改完要用哪一项测试核实。

示例意见：“D1 第 3 行会记录联系字段，违反 LOG-01。若只为追踪工单，可改为 ticket_id。请补一条输出只含工单号的测试。” `assess(["+ LOG ticket_id"])` 返回的 `status` 应为 `no_hit`，两个列表为空。

<a id="ex-21-3"></a>

## 21-3 变更新增一行，原来的行号还对吗

[回到 21.3 · 版本与行号映射](../../docs/p6/21.md#s3)

在 [test_review](../../tests/test_course.py#L183-L188) 里先加入 `from desk.review import PATCHES`。原测试只导入了 assess 和 review。新增说明行仍占一个编号，旧版第 3 行因此变成第 4 行。

对 `assess(["+ NOTE revised"] + PATCHES["D1"])` 断言 hits 等于 [4]。实际使用时把结论绑定到变更版本和位置。内容变化后重新检查，不能用旧批准覆盖新内容。

再对照[同时检查行号与输出的测试](../../tests/test_teaching_goals.py#L90-L108)。临时给 D1 开头增加 `+ NOTE CLASSROOM_ONLY`，通过 `review` 跑完整查询。`hits` 必须为 `[4]`，同时检查工具回执和助手回复都没有带出说明标记或原始日志行。只测 `assess` 看不到后两处输出。

[回到正文](../../docs/p6/21.md) · [自检](checklist.md)
