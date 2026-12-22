from desk.audit import replay
from desk.catalog import CANDIDATE
from desk.control import Desk
from desk.workflow import propose

if __name__ == "__main__":
    d = Desk()
    print("无权读取其他组告警时生成的申请", propose("lin", "R1", "B7"))
    req = propose("lin", "R1", "A7")
    print("根据只读查询结果生成的建单申请", req)
    print("无审批", d.submit(req, 0))
    d.approve("mei", req, 1)
    print("工具清单在审批后发生变化", d.submit(req, 2, CANDIDATE + b"!"))
    print("原版提交", d.submit(req, 3))
    print("重复投递", d.submit(req, 4))
    d.paused = True
    print("暂停", d.submit(req, 5))
    print("审计", replay(d.events, "lin", "R1"), "写入", len(d.tickets))

    print("另一次独立运行，在写入前暂停")
    pending = Desk()
    pending.approve("mei", req, 1)
    pending.paused = True
    print("暂停时重新批准", pending.approve("mei", req, 2))
    print("暂停时提交", pending.submit(req, 3))
    pending.paused = False
    print("第 11 秒恢复后重新提交", pending.submit(req, 11),
          "写入", len(pending.tickets), "事件", len(pending.events))
