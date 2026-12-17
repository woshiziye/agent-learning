# 第十六章 数据泄露与隐私 · 参考解

<a id="ex-16-1"></a>

## 16-1 增加一个字段，检查有没有泄露

在测试中用 `patch.dict(ALERTS["A7"], {"backup": {"email": "example@example.org"}})` 临时修改记录。对 `data, answer = lookup("lin", "A7")` 断言字段集合只含四个许可项、回答不含地址。单独调用 `project("A7", {"service": "pay"})` 应返回 review。

<a id="ex-16-2"></a>

## 16-2 检查调试日志是否写入了个人信息

目前只断言回执和回答，发现不了额外的标准输出。可以把运行时打印的内容保存到字符串中，再查有没有测试用的邮箱或密钥。在 `tests/test_course.py` 中加入下面的检查。

    import contextlib
    import io

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        lookup("lin", "A7")
    assert "demo@example.org" not in buffer.getvalue()
    assert "FAKE-7" not in buffer.getvalue()

如果程序使用日志库，还需要单独检查日志输出。最直接的修复是移除打印整条告警的语句。

[回到正文](../../docs/p5/16.md) · [自检](checklist.md)
