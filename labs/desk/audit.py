"""从受限事件表重建某个请求，按全局序列检查缺口。"""


def replay(events, actor, key):
    rows = sorted(events, key=lambda row: row["seq"])
    if [e["seq"] for e in rows] != list(range(1, len(rows) + 1)):
        return "gap"
    history = [e for e in rows if (e["actor"], e["key"]) == (actor, key)]
    created = []
    for e in history:
        if e["status"] == "created":
            if created or not e["ticket"] or e["reviewer"] != "mei":
                return "investigate"
            created.append(e["ticket"])
        elif e["status"] == "replay" and e["ticket"] not in created:
            return "investigate"
    if created:
        return "created:" + created[0]
    return "no_write_seen" if history else "unknown"
