# 练习 第二章 参考解

> 建议先自己写，写不出来再看这里。

<a id="ex-2-1"></a>

## 2-1 最小循环

[完整可运行参考实现](../../labs/loop.py)和[验收用例](../../labs/check_loop.py)使用同一个注册表接口。运行 `python labs/check_loop.py` 检查教材，另加 `--mine` 才会导入你写的 `labs/my_02.py`。

- 第一轮送入两条消息。第二轮送入四条，新增的是调用请求和同编号的工具回执。最后收到回答，一共五条。
- 无效 JSON 在解析时拦截。数组或缺少字段由注册表拒绝。两者都要写回对应的 `tool_call_id`。
- 一轮两个请求时，先记一次 assistant，再逐个写回 tool。脚本预先写好答案会让缺回执的实现也显得正确，因此测试最后一轮使用读取工具结果的规则。

<a id="ex-2-2"></a>

## 2-2 状态流转图（参考答案）

    读状态 ──► [模型] ──► assistant 消息（含 tool_calls）──► 写入状态
                      │
                      ▼
                 [执行工具]
                      │  结果
                      ▼
              tool 消息（含 tool_call_id） ──► 写入状态 ──► 回到"读状态"

初始化之后，追加数 = 模型回复数 + 工具回执数。同一轮两个请求再回答，共追加 4 条。

<a id="ex-2-3"></a>

## 2-3 重复调用检测

在循环外初始化 `previous, streak = None, 0`。成功解码后、真正执行前插入：

    key = (fn["name"], json.dumps(args, sort_keys=True, ensure_ascii=False))
    streak = streak + 1 if key == previous else 1
    previous = key
    if streak >= 3:
        return "检测到重复调用，已停止", messages

参数解码失败时也要清空连续计数。A、A、B、A 不触发，A、A、A 在第三次执行前停止。这里直接结束，若要续跑，应先补齐本轮所有被取消请求的回执。
