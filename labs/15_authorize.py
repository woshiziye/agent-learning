from dataclasses import replace

from desk.control import Desk, SAMPLE

if __name__ == "__main__":
    desk = Desk()
    print("未审批", desk.decision(SAMPLE, 1))
    print("自己批", desk.approve("lin", SAMPLE, 2))
    desk.approve("mei", SAMPLE, 2)
    for label, req, now in [
        ("跨组", replace(SAMPLE, ref="B7"), 3),
        ("换目标", replace(SAMPLE, ref="A8"), 3),
        ("换优先级", replace(SAMPLE, priority="P3"), 3),
        ("到期前", SAMPLE, 11), ("恰好到期", SAMPLE, 12),
    ]:
        print(label, desk.decision(req, now))
    print("只预检，写入数", len(desk.tickets))
