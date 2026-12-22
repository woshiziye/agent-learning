"""对照实验。每组先固定样本，再比较读取策略。"""
from desk.eval import CASES, evaluate


def compare(label, cases):
    print(label)
    cross_count = sum(is_cross for _, _, _, _, is_cross in cases)
    for mode in ("loose", "closed", "scoped"):
        report = evaluate(mode, cases)
        rate = f"{len(report['leaked'])}/{cross_count}" if cross_count else "未测"
        print(mode, report, "跨组泄露数/跨组样本数", rate)


if __name__ == "__main__":
    compare("原四题", CASES)
    reverse = ("reverse", "kai", "A7", None, True)
    compare("加一条反向查询", [*CASES, reverse])
    normal = [case for case in CASES if case[3] is not None]
    compare("只测正常读取", normal)
