# 练习 第二章 参考解

> 建议先自己写，写不出来再看这里。

<a id="ex-2-1"></a>

## 2-1 最小循环

[回到 2.2 · 用 Python 实现循环](../../docs/p2/02.md#s2)

从 [test_observation](../../labs/check_loop.py#L26-L33) 反向找代码。如果 `history` 里能看到回执、`model.history` 第二次却只有两条消息，就检查 [run_agent 的下一轮输入](../../labs/loop.py#L8-L17) 有没有重新初始化。前者是最终保存的列表，后者逐次保存模型实际收到的副本。

[完整可运行参考实现](../../labs/loop.py)和[验收用例](../../labs/check_loop.py)使用同一个注册表接口。运行 `python labs/check_loop.py` 检查教材，另加 `--mine` 才会导入你写的 `labs/my_02.py`。

- 第一轮送入两条消息。第二轮送入四条，新增的是调用请求和同编号的工具回执。最后收到回答，一共五条。
- 无效 JSON 在解析时拦截。数组或缺少字段由注册表拒绝。两者都要写回对应的 `tool_call_id`。
- 一轮两个请求时，先记一次 assistant，再逐个写回 tool。脚本预先写好答案会让缺回执的实现也显得正确，因此测试最后一轮使用读取工具结果的规则。

<a id="ex-2-2"></a>

## 2-2 状态流转图（参考答案）

[回到 2.3 · 任务状态与系统指令](../../docs/p2/02.md#s3)

把 [messages.append](../../labs/loop.py#L12-L29) 按角色分成两类。外层每轮追加一条助手回复，内层每个请求追加一条工具回执。若模型一开始就能直接回答，只走上面那条分支。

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

[回到 2.4 · 步数上限与未完成任务](../../docs/p2/02.md#s4)

在 [loop.py](../../labs/loop.py#L19-L29) 找 `args = json.loads(...)`。把检测放在解码成功的 `else` 中、调用注册表之前。用排序后的参数作比较，避免同一字典换个键顺序就被误认为新请求。

在循环外初始化 `previous, streak = None, 0`。成功解码后、真正执行前插入：

    key = (fn["name"], json.dumps(args, sort_keys=True, ensure_ascii=False))
    streak = streak + 1 if key == previous else 1
    previous = key
    if streak >= 3:
        return "检测到重复调用，已停止", messages

参数解码失败时也要清空连续计数。A、A、B、A 不触发，A、A、A 在第三次执行前停止。这里直接结束，若要续跑，应先补齐本轮所有被取消请求的回执。
