"""把第五章的会话记忆接到第六章的制度检索。"""
import json
import sys
from desk.alerts import ask_tool, lookup

GUIDE = (
    ("D1", "pay", "P2", "查支付错误率"),
    ("D2", "mail", "P3", "查投递延迟"),
)
memory = {}


def reply(actor, session, ref=None):
    key = (actor, session)
    if ref is None:
        ref = memory.get(key)
    if ref is None:
        return "请提供记录号"
    alert, _ = lookup(actor, ref)  # 每轮重新检查权限
    if alert["status"] != "ok":
        memory.pop(key, None)
        return "无法提供该记录"
    memory[key] = ref
    hits = [d for d in GUIDE if d[1:3] == (alert["service"], alert["level"])]
    if len(hits) != 1:
        return "没有唯一匹配的手册，请人工核对"
    doc, _, _, advice = hits[0]

    def read_guide(ref):
        """只读取本次已匹配的手册。"""
        return json.dumps({"doc": doc, "advice": advice} if ref == doc else {})

    result, _ = ask_tool("read_guide", read_guide, doc)
    return f"{ref} → {result['advice']} [{result['doc']}]"


if __name__ == "__main__":
    for who, session, target in [("lin", "s1", sys.argv[1] if len(sys.argv) > 1 else "A7"),
                                 ("lin", "s1", None), ("kai", "s1", None),
                                 ("lin", "s2", None), ("lin", "s1", "B7"), ("lin", "s1", None)]:
        print(who, session, target or "继续", reply(who, session, target))
