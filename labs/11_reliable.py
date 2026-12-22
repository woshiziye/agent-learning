import argparse

from desk.retry import read_plan

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--budget", type=int, default=6)
    parser.add_argument("--deadline", type=int, default=45)
    parser.add_argument("--attempts", type=int, default=3, help="含首次请求在内的总次数上限")
    args = parser.parse_args()
    for plan in (["timeout", "busy", "ok"], ["denied", "ok"], []):
        print(plan, read_plan(plan, args.budget, args.deadline, args.attempts))
