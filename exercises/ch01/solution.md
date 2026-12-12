# 练习 Ch01 参考解

> 建议先自己写，写不出来再看这里。

## 01-1 最小循环

    import json

    def run_agent(user_input, llm, tools, max_steps=5):
        messages = [
            {"role": "system", "content": "你可以调用工具；信息足够时直接给结论。"},
            {"role": "user", "content": user_input},
        ]
        for _ in range(max_steps):
            resp = llm.chat(messages, tools=list(tools.values()))
            messages.append(resp)
            if not resp.get("tool_calls"):
                return resp["content"], messages
            for call in resp["tool_calls"]:
                name = call["function"]["name"]
                try:
                    args = json.loads(call["function"]["arguments"])
                except json.JSONDecodeError as exc:
                    messages.append({
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": "错误：参数不是合法 JSON（{0}）。".format(exc),
                    })
                    continue
                fn = tools.get(name)
                if fn is None:
                    out = "错误：不存在工具 {0}。".format(name)
                else:
                    try:
                        out = str(fn(**args))
                    except TypeError as exc:
                        out = "错误：参数不匹配（{0}）。".format(exc)
                messages.append({
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": out,
                })
        return "达到最大步数，任务未完成", messages

关键点：

- JSON 解析失败也要**回灌**，否则模型不知道发生了什么，只会重试同样的调用；
- 工具名不存在、参数不匹配，同样回灌错误字符串；
- `tool_call_id` 必须来自 `call["id"]`，不能自己编。

断言示例：

    answer, msgs = run_agent("上海天气", llm, {"get_weather": get_weather})
    assert "26" in answer
    tool_msgs = [m for m in msgs if m["role"] == "tool"]
    assert tool_msgs and tool_msgs[0]["tool_call_id"] == msgs[2]["tool_calls"][0]["id"]

## 01-2 状态流转图（参考答案）

    读状态 ──► [模型] ──► assistant 消息（含 tool_calls）──► 写入状态
                      │
                      ▼
                 [执行工具]
                      │  结果
                      ▼
              tool 消息（含 tool_call_id） ──► 写入状态 ──► 回到"读状态"

一次完整任务里，状态被写入 2N+1 次（N 次工具调用）。

## 01-3 重复调用检测

    from collections import Counter
    ...
    seen = Counter()
    for call in resp["tool_calls"]:
        key = (call["function"]["name"], call["function"]["arguments"])
        seen[key] += 1
        if seen[key] >= 3:
            return "检测到重复调用，已停止", messages

也可以加"全局最多 2 次相同调用"（更严）或"最近 5 步内重复"（更宽松）。
生产环境建议两者都要：全局计数防死循环，滑动窗口防误伤。

