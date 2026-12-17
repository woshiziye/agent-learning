"""把只读回执转换成受约束的工单提案，执行权始终在 Desk。"""
from desk.alerts import lookup
from desk.control import Request


def propose(actor, key, ref):
    data, _ = lookup(actor, ref)
    if data.get("status") != "ok" or data.get("ref") != ref:
        return None
    return Request(actor, key, data["ref"], data["level"])
