# 第十五章 身份、权限与操作审批 · 参考解

<a id="ex-15-1"></a>

## 15-1 分别改变请求号、优先级和动作

[回到 15.2 · 请求参数与批准记录](../../docs/p5/15.md#s2)

从 [SAMPLE](../../labs/desk/control.py#L10-L18) 各复制一份，保持申请人和时刻不变。依次核对 [allowed](../../labs/desk/control.py#L21-L25)、申请号是否命中批准表、整份请求是否一致。先遇到的失败条件决定这一次结果。

使用 `replace(SAMPLE, key="R2")` 会查不到对应审批，返回 pending。优先级改为 P3 仍在允许范围，但审批内容不符，返回 mismatch。动作改为 `close_ticket` 则不属于允许操作，返回 denied。对照[同一组预检](../../labs/15_authorize.py#L10-L21)，确认上述结果都没有创建工单。

<a id="ex-15-2"></a>

## 15-2 审批后失去权限，还能提交吗

[回到 15.3 · 批准有效期与执行时检查](../../docs/p5/15.md#s3)

在 [test_grant_boundaries](../../tests/test_course.py#L119-L128) 旁新建测试方法，使用下面的代码作为方法体。先让批准成功，再替换 [allowed 实际使用的 visible](../../labs/desk/control.py#L21-L25)。若批准之前就撤权，测到的将是另一条路径。

必须重新授权。可在测试中使用下面的临时替换，结束时自动恢复。

    from unittest.mock import patch
    from desk.control import Desk, SAMPLE

    d = Desk()
    assert d.approve("mei", SAMPLE, 2)
    with patch("desk.control.visible", return_value=False):
        assert d.submit(SAMPLE, 3)[0] == "denied"
        assert not d.tickets

[回到正文](../../docs/p5/15.md) · [自检](checklist.md)
