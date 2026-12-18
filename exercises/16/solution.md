# 第十六章 数据泄露与隐私 · 参考解

<a id="ex-16-1"></a>

## 16-1 增加一个字段，检查有没有泄露

[回到 16.2 · 字段筛选与新增字段](../../docs/p5/16.md#s2)

把下面的方法加入 [Controls 测试类](../../tests/test_course.py#L130-L138)。用 `patch.dict` 临时修改 A7，退出缩进块就恢复。先用完整合法记录检验多余字段，再另测缺少等级。不要把两种情况放在同一条输入里，否则提前返回 review 也可能让泄露测试碰巧通过。

    def test_extra_contact(self):
        from unittest.mock import patch
        with patch.dict(ALERTS["A7"], {"backup": {"email": "example@example.org"}}):
            data, answer = lookup("lin", "A7")
            self.assertEqual(set(data), {"status", "ref", "service", "level"})
            self.assertNotIn("example@example.org", answer)
        self.assertEqual(project("A7", {"service": "pay"}), {"status": "review"})

在根目录运行 `python3 -m unittest discover -s tests -k extra_contact`。通过后再看 [project 的返回字典](../../labs/desk/alerts.py#L24-L29)，它重新组合允许字段，输入里多出备用邮箱也不会被带出。

<a id="ex-16-2"></a>

## 16-2 检查调试日志是否写入了个人信息

[回到 16.3 · 日志泄露与脱敏](../../docs/p5/16.md#s3)

把下面的检查放在 [test_projection](../../tests/test_course.py#L130-L138) 的方法体中。用合成数据做一次对照，确认加上调试输出会让测试失败，移除后会通过。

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
