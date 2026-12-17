import argparse

from desk.triage import triage

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref", default="A7")
    parser.add_argument("--now", type=int, default=100)
    args = parser.parse_args()
    print(triage("lin", args.ref, args.now))
