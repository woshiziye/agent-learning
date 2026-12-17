"""虚拟时钟。每个只读请求预留 2 点和 10 毫秒，退避 5、10……毫秒。"""


def read_plan(outcomes, budget=6, deadline=45, attempts=3):
    spent = elapsed = 0
    trace = []
    status = "exhausted"
    for i, outcome in enumerate(outcomes):
        if i >= attempts:
            status = "limit"
            break
        delay = 0 if i == 0 else 5 * 2 ** (i - 1)
        if spent + 2 > budget:
            status = "budget"
            break
        if elapsed + delay + 10 > deadline:
            status = "deadline"
            break
        spent += 2
        elapsed += delay + 10
        trace.append((elapsed, outcome))
        if outcome not in ("timeout", "busy"):
            status = outcome if outcome in ("ok", "denied", "invalid") else "unknown"
            break
    return {"status": status, "points": spent, "ms": elapsed, "trace": trace}
