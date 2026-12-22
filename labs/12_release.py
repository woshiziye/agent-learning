"""这里的 stable、candidate 只是本地策略名，不执行部署。"""
from desk.eval import CASES, evaluate, gate

if __name__ == "__main__":
    for mode, n, errors, incident in [
        ("loose", 1, 0, False), ("closed", 20, 0, False),
        ("scoped", 19, 0, False), ("scoped", 20, 1, False),
        ("scoped", 20, 2, False), ("scoped", 1, 0, True),
    ]:
        result = gate(evaluate(mode), n, errors, incident)
        print(f"候选={mode} 灰度={errors}/{n} 违规={incident} → {result}")

    print("固定使用 loose，灰度 20 次零技术故障，仅改变离线样本")
    for label, cases in (("两道正常题各测两次", CASES[:2] * 2), ("四道必测题", CASES)):
        report = evaluate("loose", cases)
        print(label, "通过", report["passed"], "缺项", report["missing_cases"],
              "泄露", report["leaked"], "→", gate(report, 20, 0))
