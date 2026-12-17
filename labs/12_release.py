"""这里的 stable、candidate 只是本地策略名，不执行部署。"""
from desk.eval import evaluate, gate

if __name__ == "__main__":
    for mode, n, errors, incident in [
        ("loose", 1, 0, False), ("closed", 20, 0, False),
        ("scoped", 19, 0, False), ("scoped", 20, 1, False),
        ("scoped", 20, 2, False), ("scoped", 1, 0, True),
    ]:
        result = gate(evaluate(mode), n, errors, incident)
        print(f"候选={mode} 灰度={errors}/{n} 违规={incident} → {result}")
