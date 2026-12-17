# 第十六章 数据泄露与隐私 · 参考解

## 16-1 做一次字段回归

在测试中用 `patch.dict(ALERTS["A7"], {"backup": {"email": "example@example.org"}})` 临时修改记录。对 `data, answer = lookup("lin", "A7")` 断言字段集合只含四个许可项、回答不含地址。单独调用 `project("A7", {"service": "pay"})` 应返回 review。

## 16-2 安全延伸

目前只断言回执和回答，发现不了额外的标准输出。用 `contextlib.redirect_stdout(io.StringIO())` 捕获测试期间输出，再检查合成标记。若实际用日志库，还需捕获对应处理器。最直接的修复是移除整行输出。

[回到正文](../../docs/p5/16.md) · [自检](checklist.md)
