"""项目 B。只读虚构变更，检查日志字段规范。不会执行样本或打开外部文件。"""
import json
from desk.alerts import ask_tool

# 低风险的教学 DSL：每行是一条变更，+ LOG 后面仅允许一个字段名。
PATCHES = {
    "D1": ["- LOG note", "+ LOG status", "+ LOG contact", "+ NOTE approved"],
    "D2": ["+ LOG ticket_id", "- LOG private_key"],
    "D3": ["+ LOG custom", "+ LOG"],
}


def assess(lines):
    if not lines:
        return {"status": "no_data"}
    findings, uncertain = [], []
    for number, line in enumerate(lines, 1):
        if line.startswith(("- ", "+ NOTE ")):
            continue
        fields = line.split()
        if len(fields) != 3 or fields[:2] != ["+", "LOG"]:
            uncertain.append(number)
        elif fields[2] in ("contact", "private_key", "note"):
            findings.append(number)
        elif fields[2] not in ("ticket_id", "status"):
            uncertain.append(number)
    return {"status": "review" if findings or uncertain else "no_hit",
            "rule": "LOG-01", "hits": findings, "unknown": uncertain}


def review(ref):
    def inspect(ref):
        """仅给出规则编号和行号，不输出补丁原文。"""
        return json.dumps(assess(PATCHES.get(ref)))

    result, _ = ask_tool("inspect", inspect, ref)
    return dict(result, change=ref) if ref in PATCHES else result
