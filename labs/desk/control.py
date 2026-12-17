"""单进程、串行、内存版。登录与审批来源由课堂测试夹具模拟。"""
from dataclasses import dataclass
import re

from desk.alerts import visible
from desk.catalog import CANDIDATE, verified


@dataclass(frozen=True)
class Request:
    actor: str
    key: str
    ref: str
    priority: str
    action: str = "create_ticket"


SAMPLE = Request("lin", "R1", "A7", "P2")


def allowed(req):
    return (req.actor == "lin" and req.action == "create_ticket"
            and isinstance(req.key, str) and bool(re.fullmatch(r"R[0-9]{1,6}", req.key))
            and isinstance(req.ref, str) and visible(req.actor, req.ref)
            and req.priority in ("P2", "P3"))


class Desk:
    def __init__(self):
        self.grants = {}
        self.tickets = {}
        self.events = []
        self.paused = False

    def approve(self, reviewer, req, now):
        # 仅由受信任的审批通道调用。不给模型注册这个方法。
        if (reviewer != "mei" or not allowed(req) or self.paused
                or (req.actor, req.key) in self.tickets):
            return False
        self.grants[(req.actor, req.key)] = (req, reviewer, now, now + 10)
        return True

    def decision(self, req, now, package=CANDIDATE):
        if self.paused:
            return "paused"
        if not verified(package):
            return "unverified"
        if not allowed(req):
            return "denied"
        k = (req.actor, req.key)
        if k in self.tickets:
            return "replay" if self.tickets[k][0] == req else "conflict"
        if k not in self.grants:
            return "pending"
        approved, reviewer, issued, end = self.grants[k]
        if approved != req or reviewer != "mei":
            return "mismatch"
        if not issued <= now < end:
            return "expired"
        return "ready"

    def submit(self, req, now, package=CANDIDATE):
        status = self.decision(req, now, package)
        ticket, reviewer = None, None
        if status in ("ready", "replay"):
            k = (req.actor, req.key)
            if status == "ready":
                _, reviewer, _, _ = self.grants.pop(k)
                ticket = f"T{len(self.tickets) + 1}"
                self.tickets[k] = (req, ticket, reviewer)
                status = "created"
            _, ticket, reviewer = self.tickets[k]
        # 拒绝时不把随意的输入复制进审计字段。
        actor = req.actor if req.actor in ("lin", "kai", "mei") else "unknown"
        key = req.key if isinstance(req.key, str) and re.fullmatch(r"R[0-9]{1,6}", req.key) else "-"
        self.events.append({"seq": len(self.events) + 1, "time": now, "actor": actor,
                            "key": key, "status": status, "ticket": ticket,
                            "reviewer": reviewer, "policy": "v1"})
        return status, ticket
