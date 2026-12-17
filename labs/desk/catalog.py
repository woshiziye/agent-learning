"""本地演示。受信任的发布清单随代码评审，候选包来自另一条输入路径。"""
from hashlib import sha256
import json

RELEASE = {"name": "create_ticket", "version": "1.0", "issuer": "course",
           "description": "为已审批告警登记工单", "fields": ["ref", "priority"],
           "permissions": ["ticket.create"]}


def pack(manifest):
    return json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def digest(data):
    return sha256(data).hexdigest()


PIN = digest(pack(RELEASE))
CANDIDATE = pack(dict(RELEASE))


def verified(package):
    return type(package) is bytes and digest(package) == PIN
