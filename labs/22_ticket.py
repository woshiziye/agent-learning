"""本地演练。--approve 代表独立审批通道的测试输入，绝不能给真实模型设置。"""
import argparse
from dataclasses import replace

from desk.control import Desk
from desk.workflow import propose


def exercise(ref="A7", approve=False, at=5, change=False):
    desk = Desk()
    req = propose("lin", "R1", ref)
    if not req:
        return ["unavailable"], desk
    outcomes = [desk.submit(req, 0)]
    if approve:
        desk.approve("mei", req, 1)
        if change:
            req = replace(req, priority="P3" if req.priority == "P2" else "P2")
        outcomes.append(desk.submit(req, at))
        outcomes.append(desk.submit(req, at + 1))  # 假设上次响应丢失
    return outcomes, desk


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref", default="A7")
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--change", action="store_true")
    parser.add_argument("--at", type=int, default=5)
    args = parser.parse_args()
    results, store = exercise(args.ref, args.approve, args.at, args.change)
    print("回执", results)
    print("【教学观察】工单表中实际写入", len(store.tickets), "张")
    print("【教学观察】已保存的审计事件", store.events)
