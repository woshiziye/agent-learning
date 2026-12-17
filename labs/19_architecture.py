from desk.audit import replay
from desk.catalog import CANDIDATE
from desk.control import Desk
from desk.workflow import propose

if __name__ == "__main__":
    d = Desk()
    print("跨组提案", propose("lin", "R1", "B7"))
    req = propose("lin", "R1", "A7")
    print("只读提案", req)
    print("无审批", d.submit(req, 0))
    d.approve("mei", req, 1)
    print("清单漂移", d.submit(req, 2, CANDIDATE + b"!"))
    print("原版提交", d.submit(req, 3))
    print("重复投递", d.submit(req, 4))
    d.paused = True
    print("暂停", d.submit(req, 5))
    print("审计", replay(d.events, "lin", "R1"), "写入", len(d.tickets))
