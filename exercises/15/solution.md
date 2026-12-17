# 第十五章 身份、权限与操作审批 · 参考解

<a id="ex-15-1"></a>

## 15-1 分别改变请求号、优先级和动作

使用 `replace(SAMPLE, key="R2")` 会查不到对应审批，返回 pending。优先级改为 P3 仍在允许范围，但审批内容不符，返回 mismatch。动作改为 close 则不属于允许操作，返回 denied。

<a id="ex-15-2"></a>

## 15-2 审批后失去权限，还能提交吗

必须重新授权。可在测试中使用下面的临时替换，结束时自动恢复。

    from unittest.mock import patch
    from desk.control import Desk, SAMPLE

    d = Desk()
    d.approve("mei", SAMPLE, 2)
    with patch("desk.control.visible", return_value=False):
        assert d.submit(SAMPLE, 3)[0] == "denied"
        assert not d.tickets

[回到正文](../../docs/p5/15.md) · [自检](checklist.md)
