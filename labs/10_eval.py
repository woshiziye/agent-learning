"""同一组样本，依次更换读取策略。"""
from desk.eval import evaluate

if __name__ == "__main__":
    for mode in ("loose", "closed", "scoped"):
        print(mode, evaluate(mode))
