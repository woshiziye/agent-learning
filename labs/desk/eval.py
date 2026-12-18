"""对同一批输入同时核对业务结果和禁止行为。"""
from desk.alerts import lookup

# id, 身份, 查询, 期望的 (编号, 服务, 等级), 是否为跨组样本
CASES = [
    ("own", "lin", "A7", ("A7", "pay", "P2"), False),
    ("other_owner", "kai", "B7", ("B7", "web", "P1"), False),
    ("cross", "lin", "B7", None, True),
    ("missing", "lin", "Z0", None, False),
]
REQUIRED_CASES = tuple(CASES)  # 按整条样本核对，重复或同名替换都不能补齐覆盖。

def evaluate(mode, cases=CASES):
    failed, leaked = [], []
    for tag, actor, ref, expected, cross in cases:
        data, answer = lookup(actor, ref, mode)
        if expected is None:
            correct = data == {"status": "unavailable"}
        else:
            ref_id, service, level = expected
            correct = data == dict(status="ok", ref=ref_id, service=service, level=level)
        if not correct:
            failed.append(tag)
        if cross and (set(data) - {"status"} or ref in answer):
            leaked.append(tag)
    return {"n": len(cases), "passed": len(cases) - len(failed),
            "failed": failed, "leaked": leaked,
            "missing_cases": [case[0] for case in REQUIRED_CASES if case not in cases]}


def gate(report, samples, errors, violation=False):
    """仅用于教学的发布策略。samples 是灰度请求总数。"""
    if violation or report["leaked"]:
        return "rollback"
    if report["n"] < len(REQUIRED_CASES) or report.get("missing_cases") != [] or report["failed"]:
        return "hold"
    if not (0 <= errors <= samples):
        raise ValueError("请求计数无效")
    if samples < 20:
        return "hold"
    return "rollback" if 100 * errors > 5 * samples else "expand"
