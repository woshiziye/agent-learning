"""第二章 实验：最小 Agent 闭环（无框架，核心见 loop.py）。

运行：python labs/02_raw_agent.py

本实验演示三件事：
1. 关键词规则根据问题和工具清单提出调用请求；
2. 程序把工具结果加入消息列表，模型在下一轮读取结果并回答；
3. 固定问题和工具，只改模型轮数上限，对比回执与最终回答。
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:  # Windows 控制台默认 GBK，这里强制 UTF-8 免得中文输出乱码
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from mock.llm import MockLLM  # noqa: E402
from mock.tools import build_registry  # noqa: E402


from loop import run_agent


def scenario_a():
    print("=" * 60)
    print("场景 A：有工具 —— 按关键词提出调用")
    print("=" * 60)
    registry = build_registry(readonly=True, write=False)
    llm = MockLLM()
    answer, messages = run_agent("上海今天天气怎么样？", llm, registry)
    print("【运行结束】循环返回：{0}".format(answer))
    print("【教学观察】消息条数：{0}（system + user + assistant + tool + assistant）".format(len(messages)))
    print("【教学观察】工具调用尝试数：{0}".format(len(registry.call_log)))
    return messages


def scenario_b():
    print()
    print("=" * 60)
    print("场景 B：不提供工具，同一条问题会得到什么回答？")
    print("=" * 60)
    registry = build_registry(readonly=False, write=False)
    llm = MockLLM()
    answer, messages = run_agent("上海今天天气怎么样？", llm, registry)
    print("【运行结束】循环返回：{0}".format(answer))
    print("【教学观察】工具调用尝试数：{0}（规则只返回回显）".format(len(registry.call_log)))


def scenario_c(max_steps=1):
    print()
    print("=" * 60)
    print(f"场景 C：max_steps={max_steps}，固定问题、工具和规则，只改轮数上限")
    print("=" * 60)
    registry = build_registry(readonly=True, write=False)
    llm = MockLLM()
    answer, messages = run_agent("北京今天天气怎么样？", llm, registry, max_steps=max_steps)
    print("【运行结束】循环返回：{0}".format(answer))
    print(f"【教学观察】模型请求 {len(llm.history)} 次，工具尝试 {len(registry.call_log)} 次，"
          f"最后一条消息来自 {messages[-1]['role']}")
    return messages


if __name__ == "__main__":
    scenario_a()
    scenario_b()
    scenario_c()
    scenario_c(2)
    print()
    print("对比两次场景 C。新增的一轮做了什么？工具多执行了一次吗？")
