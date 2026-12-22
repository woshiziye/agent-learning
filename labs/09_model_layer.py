"""第九章 实验：上下文位置、模型路由、降级链，以及降级路径的安全缺口。

运行：python labs/09_model_layer.py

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
    banner("场景 1 / 位置权重由代码指定，未测量任何模型")
    for pos in ("start", "middle", "end"):
        score, length = recall_test(pos)
        print("  位置={0:<7} 长度={1:<6} 预设模拟分={2:.2f}".format(pos, length, score))
    print()
    print("  改 weight 就会改变排名。实际测试应固定任务与模型，轮换位置并核对答案。")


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


def cascade_route(text, confidence=0.6, second_passes=None):
    r = rule_route(text)
    if r == "simple" and confidence < 0.6:
        if second_passes is not None:
            second_passes.append(text)
        return model_route(text)
    return r


def scenario_routing(confidence=0.6):
    banner("场景 2 / 模型路由：规则 vs 模型 vs 级联")
    prices = {"simple": 0.001, "hard": 0.02}
    rows, second_passes = [], []
    for text, gold in INTENTS:
        cascade = cascade_route(text, confidence, second_passes)
        rows.append((text, gold, rule_route(text), model_route(text), cascade))

    print("  {0:<40} {1:<8} {2:<8} {3:<8} {4:<8}".format("请求", "预期分类", "关键词", "长度模拟", "级联"))
    for text, gold, r1, r2, r3 in rows:
        print("  {0:<40} {1:<8} {2:<8} {3:<8} {4:<8}".format(text[:38], gold, r1, r2, r3))

    def cost(route):
        total = 0.0
        for text, gold, r1, r2, r3 in rows:
            pick = {"rule": r1, "model": r2, "cascade": r3}[route]
            total += prices[pick]
        if route == "cascade":
            total += 0.0005 * len(second_passes)
        return total

    def acc(route):
        ok = 0
        for text, gold, r1, r2, r3 in rows:
            pick = {"rule": r1, "model": r2, "cascade": r3}[route]
            ok += 1 if pick == gold else 0
        return ok

    print()
    print("  {0:<10} {1:<14} {2:<10}".format("方案", "模拟总成本(元)", "准确率"))
    for route in ("rule", "model", "cascade"):
        print("  {0:<10} {1:<14.4f} {2:<10}".format(route, cost(route), "{0}/{1}".format(acc(route), len(rows))))
    print()
    print(f"  置信度 {confidence}，级联第二次分类 {len(second_passes)} 次，附加费用 {len(second_passes) * 0.0005:.4f} 元")
    print("  进入第二次分类的请求：", second_passes)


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
    """guard_enabled 决定执行工具前是否检查工具名称。场景 4 对比两种结果。"""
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
                return {"status": "blocked", "detail": "调用前的检查拒绝了高危工具"}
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

    print("  最终采用的处理方式：", used)
    print("  结果：", json.dumps(result, ensure_ascii=False))
    print("  轨迹：", pool.trace)
    print()
    print("  要点：")
    print("    - 如果建单请求已经发出，切换备用方案前先核对工单状态。")
    print("    - 降级结果要标注状态，别让用户以为拿到了完整回答。")
    print("    - 降级状态要写审计日志。")


def scenario_fallback_hole():
    banner("场景 4 / 备用模型也会检查工具权限吗？")

    print("[A] 备用方案在执行前检查工具名")
    r1 = build_answer_tier(guard_enabled=True)()
    print("    结果：", r1)

    print()
    print("[B] 备用方案跳过了工具名检查")
    r2 = build_answer_tier(guard_enabled=False)()
    print("    结果：", r2)
    print()
    print("  A 返回 blocked，B 返回 executed。两次都是同一个请求，只有执行前的检查不同。")
    print("  让主模型和备用模型都通过统一的工具入口，避免切换时遗漏权限检查。")


def main():
    print("第九章 模型与推理层实验（离线）")
    scenario_position()
    scenario_routing()
    scenario_routing(0.5)
    scenario_fallback()
    scenario_fallback_hole()
    print()
    print("=" * 72)
    print("小结")
    print("=" * 72)
    print("1. 用相同的问题比较不同模型的准确率、等待时间和费用。")
    print("2. 位置分数由代码指定，实际效果要用同一份资料在不同位置分别测试。")
    print("3. 路由只管模型，不管权限 —— 权限判定必须在代码里。")
    print("4. 主模型和备用模型都必须通过相同的工具权限检查。")


if __name__ == "__main__":
    main()
