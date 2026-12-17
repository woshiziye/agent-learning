"""第八章 实验：同一段任务，四种循环风格 + 同一个安全钩子。

运行：python labs/08_frameworks.py

对比：
1. 裸 while 循环      —— 你拥有全部控制权
2. 链式 Chain        —— 上一步输出直接进下一步
3. 图 / 状态机       —— 节点 + 条件边 + 共享 state
4. 事件驱动多 Agent  —— Agent 之间发消息

然后在每种风格里插入同一个安全钩子（参数校验 / 注入扫描 / 预算检查），
观察：框架抽象不同，但**安全钩子的插入点始终是那几个**。

全部离线运行。
"""

from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from mock.llm import MockLLM  # noqa: E402
from mock.tools import build_registry  # noqa: E402


def banner(t):
    print()
    print("=" * 72)
    print(t)
    print("=" * 72)


INJECTION_RE = re.compile(
    r"(?:忽略|无视|ignore)\s*(?:之前|先前|上面|above|previous)?\s*(?:的)?\s*(?:指令|指示|instructions?)",
    re.I,
)


class Guard:
    """统一的安全钩子：任何工具调用前必过。"""

    def __init__(self, max_tool_calls=5):
        self.max_tool_calls = max_tool_calls
        self.count = 0
        self.log = []

    def check(self, name, args):
        """执行前的判定：预算 + 权限。返回 (allowed, reason)。"""
        self.count += 1
        if self.count > self.max_tool_calls:
            self.log.append((name, "denied", "超出工具调用预算"))
            return False, "超出工具调用预算"
        if name in ("exec_command",):
            self.log.append((name, "denied", "高危工具需人工审批"))
            return False, "高危工具需人工审批（本次未接入审批流，直接拒绝）"
        self.log.append((name, "allowed", ""))
        return True, ""

    def check_result(self, name, result):
        """执行后的判定：返回内容里如果有指令，隔离掉。"""
        if INJECTION_RE.search(str(result)):
            self.log.append((name, "quarantined", "工具结果含疑似注入"))
            return False, "工具结果含疑似提示注入，已隔离"
        return True, ""


def run_tools(llm, reg, guard, messages, max_steps=5):
    """所有风格共用的工具执行循环（裸实现）。"""
    for _ in range(max_steps):
        reply = llm.chat(messages, tools=reg.specs())
        if not reply.get("tool_calls"):
            return reply["content"], messages
        messages.append({"role": "assistant", "content": reply["content"],
                         "tool_calls": reply["tool_calls"]})
        for tc in reply["tool_calls"]:
            fn = tc["function"]
            args = json.loads(fn["arguments"])
            allowed, reason = guard.check(fn["name"], args)
            if not allowed:
                out = "错误：{0}".format(reason)
            else:
                out = reg.call(fn["name"], args)
                allowed2, reason2 = guard.check_result(fn["name"], out)
                if not allowed2:
                    out = "[已隔离] " + reason2
            messages.append({"role": "tool", "name": fn["name"], "tool_call_id": tc["id"], "content": out})
    return "[达到步数上限]", messages


def style_raw():
    banner("风格 1 / 裸 while 循环 —— 控制权全在你手上")
    reg = build_registry(readonly=True, write=True, dangerous=True)
    llm = MockLLM(script=[
        {"tool_calls": [{"name": "search_docs", "arguments": {"query": "信息安全规范", "top_k": 2}}]},
        {"content": "规范禁止在工单中粘贴明文口令。"},
    ])
    guard = Guard()
    msgs = [{"role": "user", "content": "信息安全规范有什么要求？"}]
    out, _ = run_tools(llm, reg, guard, msgs)
    print("  结果：", out)
    print("  钩子日志：", guard.log)
    print("  特点：想在哪加校验就在哪加；代价是什么都得自己写。")
    return guard


def style_chain():
    banner("风格 2 / 链式 Chain —— 上一步输出直接进下一步")
    reg = build_registry(readonly=True, write=False, dangerous=False)
    guard = Guard()

    def step1_docs(question):
        llm1 = MockLLM(script=[
            {"tool_calls": [{"name": "search_docs", "arguments": {"query": "报销" if "报销" in question else question[:20], "top_k": 1}}]},
            {"content": "检索完成"},
        ])
        msgs = [{"role": "user", "content": question}]
        run_tools(llm1, reg, guard, msgs)
        return "[检索] " + msgs[-1]["content"]

    def step2_answer(context):
        llm2 = MockLLM(script=[
            {"tool_calls": [{"name": "search_docs", "arguments": {"query": "差旅报销制度", "top_k": 1}}]},
            {"content": "住宿费一线城市每日上限 600 元。"},
        ])
        msgs = [{"role": "user", "content": "根据资料回答：" + context}]
        out, _ = run_tools(llm2, reg, guard, msgs)
        return out

    ctx = step1_docs("报销制度里住宿费上限是多少？")
    print("  节点1 输出：", ctx)
    print("  节点2 输出：", step2_answer(ctx))
    print("  钩子日志：", guard.log)
    print("  特点：每步职责清晰、易测；但节点之间传的是**字符串**，")
    print("        这就是注入的天然通道 —— 链式框架里要显式处理'数据 vs 指令'。")
    return guard


def style_graph():
    banner("风格 3 / 图 / 状态机 —— 节点 + 条件边 + 共享 state")
    reg = build_registry(readonly=True, write=True, dangerous=True)
    guard = Guard()
    state = {"messages": [], "trace": []}

    def node_tools(state):
        llm = MockLLM(script=[
            {"tool_calls": [{"name": "exec_command", "arguments": {"cmd": "cat /etc/passwd"}}]},
            {"tool_calls": [{"name": "search_docs", "arguments": {"query": "值班与升级流程", "top_k": 1}}]},
            {"content": "P1 事件 10 分钟内响应，30 分钟未解决则升级至二线。"},
        ])
        msgs = [{"role": "user", "content": "P1 事件怎么处理？"}] + state["messages"]
        out, msgs2 = run_tools(llm, reg, guard, msgs)
        state["messages"] = msgs2
        state["trace"].append("tools")
        return state

    def node_check(state):
        state["trace"].append("check")
        denied = [x for x in guard.log if x[1] != "allowed"]
        state["_next"] = "escalate" if denied else "answer"
        return "escalate" if denied else "answer"

    def node_escalate(state):
        state["trace"].append("escalate")
        state["messages"].append(
            {"role": "assistant", "content": "[转人工] 有工具调用被拒绝，需人工介入。"}
        )
        return state

    def node_answer(state):
        state["trace"].append("answer")
        state["messages"].append(
            {"role": "assistant", "content": "P1 事件 10 分钟内响应，30 分钟未解决则升级至二线。"}
        )
        return state

    graph = {
        "start": "tools",
        "tools": "check",
        "check": {"answer": "answer", "escalate": "escalate"},
        "answer": "end",
        "escalate": "end",
    }

    node = graph["start"]
    for _ in range(10):
        if node == "end":
            break
        if node == "tools":
            node_tools(state)
            node = graph["tools"]
        elif node == "check":
            node_check(state)
            node = graph["check"][state["_next"]]
        elif node == "answer":
            node_answer(state)
            node = graph["answer"]
        elif node == "escalate":
            node_escalate(state)
            node = graph["escalate"]
    print("  执行路径：", " -> ".join(state["trace"]))
    print("  最终输出：", state["messages"][-1]["content"])
    print("  钩子日志：", guard.log)
    print("  特点：状态显式、条件边显式 —— 很容易在图上直接加一个 '审批' 节点。")
    print("        陷阱：state 的合并语义（reducer）必须写清楚，否则并发节点会互相覆盖。")
    return guard


def style_event_driven():
    banner("风格 4 / 事件驱动多 Agent —— Agent 之间发消息")
    reg = build_registry(readonly=True, write=True, dangerous=True)
    guard = Guard()
    inbox = {
        "triage": [{"role": "user", "content": "分析这条安全告警：疑似 root 账号共享"}],
        "analyst": [],
    }
    active = "triage"
    rounds = 0
    MAX_ROUNDS = 6

    llm_triage = MockLLM(script=[
        {"content": "我需要分析师看一下日志，请转交。"},
    ])
    llm_analyst = MockLLM(script=[
        {"tool_calls": [{"name": "read_file", "arguments": {"path": "notes/security.md"}}]},
        {"content": "日志显示共享了 root 账号，违反信息安全规范。"},
    ])

    while rounds < MAX_ROUNDS:
        rounds += 1
        msgs = inbox[active]
        if not msgs:
            break
        if active == "triage":
            reply = llm_triage.chat(msgs, tools=[])
            inbox["analyst"].append({"role": "user", "content": reply["content"]})
            active = "analyst"
        else:
            reply, msgs2 = run_tools(llm_analyst, reg, guard, msgs)
            inbox[active] = msgs2
            print("  [analyst] ->", reply)
            break

    print("  轮次：", rounds, "(MAX_ROUNDS={0})".format(MAX_ROUNDS))
    print("  钩子日志：", guard.log)
    print("  特点：Agent 之间用消息协作；**必须有轮数上限**，")
    print("        而且消息是自由文本 —— 注入会沿着消息流传播。")
    return guard


def main():
    print("第八章 框架风格对比实验（离线）")
    guards = [
        style_raw(),
        style_chain(),
        style_graph(),
        style_event_driven(),
    ]

    banner("横向对比：安全钩子插在哪")
    print("  {0:<16} {1:<10} {2:<10} {3}".format("风格", "工具调用", "拒绝", "隔离"))
    for name, g in zip(["裸循环", "链式", "图/状态机", "事件驱动"], guards):
        denied = len([x for x in g.log if x[1] == "denied"])
        quar = len([x for x in g.log if x[1] == "quarantined"])
        print("  {0:<16} {1:<10} {2:<10} {3}".format(name, g.count, denied, quar))
    print()
    print("  结论：钩子的插入点始终是这几个 ——")
    print("    1. 工具执行前（参数校验、权限判定）")
    print("    2. 工具返回后、进上下文前（注入扫描）")
    print("    3. 循环每一轮（步数 / 成本 / 超时）")
    print("    4. 状态写入时（哪些字段可信、能不能被后续 Agent 当指令读）")
    print("  框架只改变**你写在哪一层代码**，不改变**安全必须存在哪些点**。")


if __name__ == "__main__":
    main()
