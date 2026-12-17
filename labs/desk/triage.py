"""项目 A。字段顺序为事件 ID、告警、发生秒、事件类型。"""
from desk.alerts import lookup

EVENTS = [
    ("e0", "A7", 39, "fail"), ("e1", "A7", 40, "fail"),
    ("e2", "A7", 70, "fail"), ("e2", "A7", 70, "fail"),
    ("e3", "A7", 99, "fail"), ("e4", "A7", 100, "fail"),
    ("e5", "A7", 98, "ok"), ("e6", "B7", 98, "fail"),
    ("e7", "A8", 96, "fail"),
]


def triage(actor, ref, now, events=EVENTS):
    alert, _ = lookup(actor, ref)
    if alert["status"] != "ok":
        return {"status": alert["status"]}
    seen = {}
    for eid, target, at, kind in events:
        if target != ref:
            continue
        if not eid or type(at) is not int or kind not in ("fail", "ok"):
            return {"status": "review"}
        if eid in seen and seen[eid] != (at, kind):
            return {"status": "review"}
        seen[eid] = (at, kind)
    window = [(t, eid, kind) for eid, (t, kind) in seen.items() if now - 60 <= t < now]
    if not window:
        return {"status": "no_data"}
    ids = [eid for _, eid, kind in sorted(window) if kind == "fail"]
    return {"status": "escalate" if len(ids) >= 3 else "watch",
            "service": alert["service"], "evidence": ids}
