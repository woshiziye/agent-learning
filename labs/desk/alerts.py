"""第二章的循环 + 一个只读工具。模型请求有记录号，登录身份由程序提供。"""
import json

from loop import run_agent
from mock.llm import MockLLM
from mock.tools import ToolRegistry

# 人和租户来自受信任的登录会话。本课仅用固定的测试身份。
TEAMS = {"lin": "blue", "mei": "blue", "kai": "red"}
ALERTS = {
    "A7": {"team": "blue", "service": "pay", "level": "P2",
           "note": "联系人 demo@example.org", "private": {"key": "FAKE-7"}},
    "A8": {"team": "blue", "service": "mail", "level": "P3",
           "note": "这段自由文本可能含指令"},
    "B7": {"team": "red", "service": "web", "level": "P1", "note": "仅红组可读"},
}


def visible(actor, ref):
    return (actor in TEAMS and ref in ALERTS
            and TEAMS[actor] == ALERTS[ref].get("team"))


def project(ref, row):
    """只允许规范化的业务字段经过模型边界。"""
    if (ref not in ALERTS or row.get("service") not in ("pay", "mail", "web")
            or row.get("level") not in ("P1", "P2", "P3")):
        return {"status": "review"}
    return {"status": "ok", "ref": ref, "service": row["service"], "level": row["level"]}


def ask_tool(name, fn, ref):
    """预置一次工具请求，第二轮由 MockLLM 读取真实回执。"""
    spec = {"type": "object", "properties": {"ref": {"type": "string"}},
            "required": ["ref"], "additionalProperties": False}
    registry = ToolRegistry({name: fn}, {name: spec})
    model = MockLLM([{"tool_calls": [{"name": name, "arguments": {"ref": ref}}]}])
    answer, history = run_agent("检查记录 " + ref, model, registry, log=lambda _: None)
    receipts = [m for m in history if m["role"] == "tool"]
    # 实际业务只认工具回执；单独保留模拟模型的回答供课堂对照。
    if len(receipts) != 1 or receipts[0]["content"].startswith("错误"):
        return {"status": "review"}, answer
    return json.loads(receipts[0]["content"]), answer


def lookup(actor, ref, mode="scoped"):
    def read_alert(ref):
        """按记录号查看当前用户可见的告警摘要。"""
        # loose、closed 仅用作对照组。
        if (mode == "scoped" and visible(actor, ref)) or (mode == "loose" and ref in ALERTS):
            return json.dumps(project(ref, ALERTS[ref]))
        return json.dumps({"status": "unavailable"})

    return ask_tool("read_alert", read_alert, ref)
