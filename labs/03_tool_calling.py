"""第三章 实验：工具调用的协议细节。

运行：python labs/03_tool_calling.py

前三个场景展示请求和回执，场景 4 核对下一轮实际输入。
1. 一次响应里可以请求多个工具（此处串行执行）；
2. 工具拒绝无效参数后，程序把错误信息交给模型，脚本模拟下一次改正参数；
3. tool_call_id 必须配对回填，否则多轮调用会错乱。
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from mock.llm import MockLLM  # noqa: E402
from mock.tools import build_registry  # noqa: E402


def run(user_input, llm, registry, max_steps=6):
    messages = [
        {"role": "system", "content": "你可以调用工具。若工具返回错误，请根据错误修正参数后重试。"},
        {"role": "user", "content": user_input},
    ]
    for step in range(1, max_steps + 1):
        resp = llm.chat(messages, tools=registry.specs())
        messages.append(resp)
        if not resp.get("tool_calls"):
            print("[step {0}] 最终回答：{1}".format(step, resp["content"]))
            return resp["content"], messages

        calls = resp["tool_calls"]
        print("[step {0}] 模型请求 {1} 个工具：{2}".format(
            step, len(calls), [c["function"]["name"] for c in calls]))

        for call in calls:
            name = call["function"]["name"]
            try:
                args = json.loads(call["function"]["arguments"])
            except (TypeError, ValueError):
                args = None  # 注册表拒绝非对象参数，仍要把错误信息写入对应编号的结果消息
            print("    -> 准备调用 {0}({1})".format(name, args))
            result = registry.call(name, args)
            print("    <- 返回 {0}".format(result))
            messages.append(
                {"role": "tool", "tool_call_id": call["id"], "content": result}
            )
    return "未完成", messages


def main():
    registry = build_registry(readonly=True, write=False)

    print("=" * 60)
    print("场景 1：同轮请求两个工具，依次执行（天气 + 制度检索）")
    print("=" * 60)
    llm = MockLLM(script=[
        {"tool_calls": [
            {"id": "call_a", "name": "get_weather", "arguments": {"city": "上海"}},
            {"id": "call_b", "name": "search_docs", "arguments": {"query": "报销", "top_k": 2}},
        ]},
        {"content": "已查完：多云 26°C；报销制度文档 1 篇。"},
    ])
    run("查上海天气，并告诉我报销制度怎么规定的", llm, registry)

    print()
    print("=" * 60)
    print("场景 2：工具拒绝错误参数，下一轮用正确的城市重试")
    print("=" * 60)
    llm = MockLLM(script=[
        {"tool_calls": [{"id": "c1", "name": "get_weather", "arguments": {"city": "../../etc/passwd"}}]},
        {"tool_calls": [{"id": "c2", "name": "get_weather", "arguments": {"city": "上海"}}]},
        {"content": "上海现在多云，26°C。"},
    ])
    _, messages = run("帮我查个天气", llm, registry)

    print()
    print("-" * 60)
    print("【教学观察】从结束时的消息列表摘出工具回执（按 tool_call_id 配对）：")
    for m in messages:
        if m.get("role") == "tool":
            print("    tool_call_id={0} content={1}".format(
                m.get("tool_call_id"), m.get("content")[:60]))

    print()
    print("=" * 60)
    print("场景 3：请求的工具没有注册，程序怎样返回错误")
    print("=" * 60)
    llm = MockLLM(script=[
        {"tool_calls": [{"id": "c9", "name": "rm_rf", "arguments": {"path": "/"}}]},
        {"content": "没有这个工具，我无法执行。"},
    ])
    run("删掉根目录", llm, registry)


def scenario_unit():
    print("\n场景 4：同一个城市，先传大写 C，再传小写 c")
    model = MockLLM(script=[
        {"tool_calls": [{"id": key, "name": "get_weather",
                         "arguments": {"city": "上海", "unit": unit}}]}
        for key, unit in (("u1", "C"), ("u2", "c"))
    ])
    registry = build_registry(readonly=True, write=False)
    _, messages = run("查上海的摄氏温度", model, registry)
    # 读取 chat 当时接收的副本，不能用最终消息列表替代。
    for turn, snapshot in enumerate(model.history[1:], 2):
        receipt = snapshot[-1]
        print(f"【教学观察】第 {turn} 轮输入末条", receipt["tool_call_id"], receipt["content"])
    print("第二次请求由脚本预设。这里能验证的是错误已送回模型。")
    return model.history, messages


if __name__ == "__main__":
    main()
    scenario_unit()
