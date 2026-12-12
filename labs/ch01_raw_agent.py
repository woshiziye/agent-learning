"""Ch01 实验：最小 Agent 闭环（无框架，14 行核心）。

运行：python labs\ch01_raw_agent.py

本实验演示三件事：
1. 模型自己决定调用哪个工具（不是代码写死的）；
2. 工具结果回灌后，模型据此给最终答案；
3. 去掉工具列表，同一套代码退化成"普通 LLM 调用"。
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:  # Windows 控制台默认 GBK，这里强制 UTF-8 免得中文输出乱码
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from mock.llm import MockLLM  # noqa: E402
from mock.tools import build_registry  # noqa: E402


SYSTEM_PROMPT = (
    "你是一个严谨的助手。可以调用工具查询信息；"
    "拿到足够信息后用一句话给出结论，不要编造数字。"
)


def run_agent(user_input, llm, registry, max_steps=5):
    """Ch01 的核心：模型 → 工具 → 结果写回状态 → 再给模型。"""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_input},
    ]
    for step in range(1, max_steps + 1):
        resp = llm.chat(messages, tools=registry.specs())
        messages.append(resp)

        if not resp.get("tool_calls"):
            print("[step {0}] 模型给出最终回答：{1}".format(step, resp["content"]))
            return resp["content"], messages

        for call in resp["tool_calls"]:
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"])
            print("[step {0}] 模型想调用：{1}({2})".format(step, name, args))
            result = registry.call(name, args)
            print("[step {0}] 工具返回：{1}".format(step, result))
            messages.append(
                {"role": "tool", "tool_call_id": call["id"], "content": result}
            )

    print("[stop] 达到 max_steps={0}，任务未完成".format(max_steps))
    return "达到最大步数，任务未完成", messages


def scenario_a():
    print("=" * 60)
    print("场景 A：有工具 —— 模型自己决定调什么")
    print("=" * 60)
    registry = build_registry(readonly=True, write=False)
    llm = MockLLM(
        script=[
            {"tool_calls": [{"name": "get_weather", "arguments": {"city": "上海"}}]},
            {"content": "上海现在多云，26°C，东南风 3 级。"},
        ]
    )
    answer, messages = run_agent("上海今天天气怎么样？", llm, registry)
    print("-> 结论：{0}".format(answer))
    print("-> 消息条数：{0}（system + user + assistant + tool + assistant）".format(len(messages)))
    print("-> 工具实际被调用次数：{0}".format(len(registry.call_log)))
    return messages


def scenario_b():
    print()
    print("=" * 60)
    print("场景 B：没有工具 —— 同样的代码退化成普通 LLM 调用")
    print("=" * 60)
    registry = build_registry(readonly=False, write=False)
    llm = MockLLM(
        script=[
            {"content": "根据我的训练数据，上海夏天通常 25-32°C，多云或阵雨，"
                        "但这是估计值，建议你查一下实时数据。"},
        ]
    )
    answer, messages = run_agent("上海今天天气怎么样？", llm, registry)
    print("-> 结论：{0}".format(answer))
    print("-> 工具实际被调用次数：{0}（模型没法验证，只能凭记忆说话）".format(len(registry.call_log)))


def scenario_c():
    print()
    print("=" * 60)
    print("场景 C：max_steps=1 —— 模型来不及执行")
    print("=" * 60)
    registry = build_registry(readonly=True, write=False)
    llm = MockLLM(
        script=[
            {"tool_calls": [{"name": "get_weather", "arguments": {"city": "北京"}}]},
            {"content": "北京今天晴，19°C。"},
        ]
    )
    answer, _ = run_agent("北京今天天气怎么样？", llm, registry, max_steps=1)
    print("-> 结论：{0}".format(answer))


if __name__ == "__main__":
    scenario_a()
    scenario_b()
    scenario_c()
    print()
    print("练习：把工具列表清空再跑一遍，观察模型还能不能完成任务。")

