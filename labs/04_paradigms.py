"""第四章 实验：同一件事，三种范式。

运行：python labs/04_paradigms.py

对比点：调用次数 / 是否有显式计划 / 是否并行 / 谁决定下一步。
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


TASK = "查上海天气，并告诉我报销制度怎么规定的"


def paradigm_chain(registry):
    """L1 固定链式：步骤写死在代码里，模型只做每一步的局部工作。"""
    steps = []
    llm = MockLLM(script=[
        {"content": '{"city": "上海"}'},          # 第 1 步：从问题中提取城市名
        {"content": '{"query": "报销", "top_k": 2}'},  # 第 2 步：生成检索参数
    ])
    city_reply = llm.chat([{"role": "user", "content": "从用户请求里抽取城市：" + TASK}])
    query_reply = llm.chat([{"role": "user", "content": "生成检索参数：" + TASK}])
    city = json.loads(city_reply["content"])["city"]
    q = json.loads(query_reply["content"])
    steps.append(("抽取", city))
    steps.append(("生成检索参数", q))
    steps.append(("调用天气工具", registry.call("get_weather", {"city": city})))
    steps.append(("调用检索工具", registry.call("search_docs", q)))
    steps.append(("拼装最终回答", "已根据工具结果整理完成。"))
    return steps


def paradigm_agent(registry):
    """L3 单 Agent 循环：路径由模型在运行时决定。"""
    steps = []
    llm = MockLLM(script=[
        {"tool_calls": [
            {"id": "a1", "name": "get_weather", "arguments": {"city": "上海"}},
            {"id": "a2", "name": "search_docs", "arguments": {"query": "报销", "top_k": 2}},
        ]},
        {"content": "上海多云 26°C；报销制度规定一线城市住宿每日上限 600 元。"},
    ])
    messages = [{"role": "user", "content": TASK}]
    for step in range(1, 6):
        resp = llm.chat(messages, tools=registry.specs())
        messages.append(resp)
        if not resp.get("tool_calls"):
            steps.append(("最终回答", resp["content"]))
            break
        for call in resp["tool_calls"]:
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"])
            steps.append(("模型选择工具", "{0}({1})".format(name, args)))
            result = registry.call(name, args)
            steps.append(("工具返回", result[:50]))
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    return steps


def paradigm_orchestrator(registry):
    """L4 编排者-工人：编排者先决定拆成几个子任务，本例按固定顺序模拟两个独立工人。"""
    steps = []
    orch = MockLLM(script=[
        {"content": "拆成 2 个子任务：1) 天气 2) 报销制度"},
    ])
    plan = orch.chat([{"role": "user", "content": "拆解任务：{0}".format(TASK)}])
    steps.append(("编排者产出计划", plan["content"]))

    workers = [
        MockLLM(script=[
            {"tool_calls": [{"id": "w1", "name": "get_weather", "arguments": {"city": "上海"}}]},
            {"content": "上海多云 26°C。"},
        ]),
        MockLLM(script=[
            {"tool_calls": [{"id": "w2", "name": "search_docs", "arguments": {"query": "报销", "top_k": 2}}]},
            {"content": "一线城市住宿每日上限 600 元。"},
        ]),
    ]
    results = []
    for i, w in enumerate(workers, start=1):
        msgs = [{"role": "user", "content": "子任务 {0}".format(i)}]
        for _ in range(3):
            resp = w.chat(msgs, tools=registry.specs())
            msgs.append(resp)
            if not resp.get("tool_calls"):
                results.append(resp["content"])
                steps.append(("工人 {0} 完成".format(i), resp["content"]))
                break
            for call in resp["tool_calls"]:
                name = call["function"]["name"]
                args = json.loads(call["function"]["arguments"])
                steps.append(("工人 {0} 调用".format(i), name))
                out = registry.call(name, args)
                msgs.append({"role": "tool", "tool_call_id": call["id"], "content": out})
    steps.append(("汇总", " / ".join(results)))
    return steps


def show(title, steps):
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)
    for i, (what, detail) in enumerate(steps, start=1):
        print("  {0}. [{1}] {2}".format(i, what, detail))
    print("  【教学观察】记录条数：{0}（按上面的编号统计）".format(len(steps)))


def main():
    print("任务：{0}".format(TASK))
    show("L1 固定链式（代码决定下一步）", paradigm_chain(build_registry(write=False)))
    show("L3 单 Agent 循环（按模型回复继续，本例预设了回复）", paradigm_agent(build_registry(write=False)))
    show("L4 编排者-工人（预设计划，固定两个工人）", paradigm_orchestrator(build_registry(write=False)))
    print()
    print("练习：把 L1 第二步改成直接指定检索参数，为什么它仍然是固定流程？")


if __name__ == "__main__":
    main()
