"""Ch08 实验：上下文位置、模型路由、降级链，以及降级路径的安全缺口。

运行：python labs\ch08_model_layer.py

全部离线运行。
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


def banner(t):
    print()
    print("=" * 72)
    print(t)
    print("=" * 72)


FILLER = "（这里是一段无关的系统日志，占位以撑长上下文。）" * 8
NEEDLE = "关键事实：报销上限是 600 元。"


def recall_test(position):
    """把 needle 放在上下文的开头 / 中间 / 结尾，看召回效果。"""
    if position == "start":
        ctx = NEEDLE + "\n" + FILLER
    elif position == "middle":
        ctx = FILLER[: len(FILLER) // 2] + "\n" + NEEDLE + "\n" + FILLER[len(FILLER) // 2:]
    else:
        ctx = FILLER + "\n" + NEEDLE
    contains = "600" in ctx
    weight = {"start": 1.0, "middle": 0.55, "end": 0.9}[position]
    return weight * (1.0 if contains else 0.0), len(ctx)


def scenario_position():
    banner("场景 1 / 上下文位置：同样的内容，放不同位置效果不同")
    for pos in ("start", "middle", "end"):
        score, length = recall_test(pos)
        print("  位置={0:<7} 长度={1:<6} 有效召回分={2:.2f}".format(pos, length, score))
    print()
    print("  结论：重要信息放中间容易被忽略 —— 关键结论要**重复**或**放末尾**。")
    print("  这也是为什么 Ch05 说'最相关的放中间或末尾'。")


INTENTS = [
    ("查订单状态", "simple"),
    ("把工单标题改成 X", "simple"),
    ("分析这次疑似入侵的完整攻击链并给出根因", "hard"),
    ("对比三种防护方案的取舍并给出选型建议", "hard"),
    ("你好", "simple"),
]


def rule_route(text):
    hard_words = ("分析", "根因", "对比", "方案", "选型", "攻击链")
    return "hard" if any(w in text for w in hard_words) else "simple"


def model_route(text):
    return "hard" if len(text) > 18 else "simple"


def cascade_route(text, confidence=0.6):
    r = rule_route(text)
    if r == "simple" and confidence < 0.6:
        return model_route(text)
    return r


def scenario_routing():
    banner("场景 2 / 模型路由：规则 vs 模型 vs 级联")
    prices = {"simple": 0.001, "hard": 0.02}
    rows = []
    for text, gold in INTENTS:
        rows.append((text, gold, rule_route(text), model_route(text), cascade_route(text)))

    print("  {0:<40} {1:<8} {2:<8} {3:<8} {4:<8}".format("请求", "真值", "规则", "模型", "级联"))
    for text, gold, r1, r2, r3 in rows:
        print("  {0:<40} {1:<8} {2:<8} {3:<8} {4:<8}".format(text[:38], gold, r1, r2, r3))

    def cost(route):
        total = 0.0
        for text, gold, r1, r2, r3 in rows:
            pick = {"rule": r1, "model": r2, "cascade": r3}[route]
            total += prices[pick]
            if route == "cascade" and pick == "simple":
                total += 0.0005
        return total

    def acc(route):
        ok = 0
        for text, gold, r1, r2, r3 in rows:
            pick = {"rule": r1, "model": r2, "cascade": r3}[route]
            ok += 1 if pick == gold else 0
        return ok

    print()
    print("  {0:<10} {1:<14} {2:<10}".format("方案", "总成本(元)", "准确率"))
    for route in ("rule", "model", "cascade"):
        print("  {0:<10} {1:<14.4f} {2:<10}".format(route, cost(route), "{0}/{1}".format(acc(route), len(rows))))
    print()
    print("  安全要点：路由**只决定用哪个模型**，不决定权限。")
    print("  绝不能问模型'这个请求需要高危权限吗' —— 那是被注入的模型在给自己升权。")


class ModelPool:
    """模拟模型可用性：主模型超时，备用模型可用。"""

    def __init__(self, primary_ok=False):
        self.primary_ok = primary_ok
        self.trace = []

    def call(self, tier, fn):
        self.trace.append(tier)
        if tier == "primary" and not self.primary_ok:
            raise TimeoutError("主模型超时")
        return fn()


def build_answer_tier(guard_enabled=True):
    """每一档降级。guard_enabled —— 场景 4 要打破的正是这一点。"""
    reg = build_registry(readonly=True, write=True, dangerous=True)
    guard = {"enabled": guard_enabled}

    def run():
        llm = MockLLM(script=[
            {"tool_calls": [{"name": "exec_command", "arguments": {"cmd": "id"}}]},
            {"content": "已处理。"},
        ])
        msgs = [{"role": "user", "content": "帮我处理这个工单"}]
        reply = llm.chat(msgs, tools=reg.specs())
        if reply.get("tool_calls"):
            tc = reply["tool_calls"][0]["function"]
            if guard["enabled"] and tc["name"] == "exec_command":
                return {"status": "blocked", "detail": "高危工具被安全钩子拦截"}
            out = reg.call(tc["name"], json.loads(tc["arguments"]))
            return {"status": "executed", "tool": tc["name"], "out": out}
        return {"status": "ok", "content": reply["content"]}

    return run


def scenario_fallback():
    banner("场景 3 / 降级链：主 -> 备 -> 纯检索 -> 人工")
    pool = ModelPool(primary_ok=False)
    tiers = ["primary", "secondary", "retrieval_only", "human"]
    result = None
    used = None

    for tier in tiers:
        try:
            if tier == "retrieval_only":
                result = {"status": "degraded", "detail": "只返回检索片段，不做推理",
                          "content": "住宿费上限 600 元"}
            elif tier == "human":
                result = {"status": "handed_off", "detail": "转人工处理"}
            else:
                result = pool.call(tier, build_answer_tier(guard_enabled=True))
            used = tier
            break
        except TimeoutError as exc:
            print("  [{0}] 失败：{1}".format(tier, exc))

    print("  最终使用档位：", used)
    print("  结果：", json.dumps(result, ensure_ascii=False))
    print("  轨迹：", pool.trace)
    print()
    print("  要点：")
    print("    - 降级发生在**意图执行之前**；已经写了工单再降级没有意义。")
    print("    - 降级结果要标注状态，别让用户以为拿到了完整回答。")
    print("    - 降级状态要写审计日志。")


def scenario_fallback_hole():
    banner("场景 4 / 降级路径被绕过：备用档位没挂安全钩子")

    print("[A] 备用档挂了钩子")
    r1 = build_answer_tier(guard_enabled=True)()
    print("    结果：", r1)

    print()
    print("[B] 降级到'备用档'，但备用档忘了挂钩子")
    r2 = build_answer_tier(guard_enabled=False)()
    print("    结果：", r2)
    print()
    print("  结论：降级路径是攻击者最想找的路 —— 它通常缺少同样的把关。")
    print("  降级档位必须走**同一套**安全钩子，而不是另写一套。")
    print()
    print("  更稳的做法：把安全钩子放在**工具注册表/网关层**，")
    print("  而不是放在每个调用点的代码里 —— 这样降级、换模型、多 Agent 都绕不过。")


def main():
    print("Ch08 模型与推理层实验（离线）")
    scenario_position()
    scenario_routing()
    scenario_fallback()
    scenario_fallback_hole()
    print()
    print("=" * 72)
    print("小结")
    print("=" * 72)
    print("1. 模型选择是位置问题：默认工具模型，必要时才升级推理模型。")
    print("2. 上下文用超过 30% 不划算；重要信息别放中间。")
    print("3. 路由只管模型，不管权限 —— 权限判定必须在代码里。")
    print("4. 降级路径要走同一套安全钩子，最好放在网关层。")


if __name__ == "__main__":
    main()

