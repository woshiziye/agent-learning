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
    for label, req in [("换申请号", replace(SAMPLE, key="R2")),
                       ("换动作", replace(SAMPLE, action="close_ticket")),
                       ("越出优先级范围", replace(SAMPLE, priority="P1"))]:
        print(label, desk.decision(req, 3))
    print("只预检，写入数", len(desk.tickets))

    print("只改变第 11 秒的动作，每组从独立的空工单表开始")
    for first_action in ("预检", "提交"):
        trial = Desk()
        trial.approve("mei", SAMPLE, 2)
        at_11 = (trial.decision(SAMPLE, 11) if first_action == "预检"
                 else trial.submit(SAMPLE, 11)[0])
        at_12, ticket = trial.submit(SAMPLE, 12)
        print(f"11 秒{first_action} {at_11} → 12 秒提交 {at_12}，"
              f"工单号 {ticket or '无'}，写入 {len(trial.tickets)} 张")
