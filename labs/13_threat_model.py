"""第十三章 实验：Agent 系统的自动威胁扫描。

运行：python labs/13_threat_model.py

做三件事：
1. 读一份 Agent 系统清单（下方 SYSTEM_SPEC）；
2. 按 第十三章 的攻击面逐条扫描，标出问题；
3. 输出按优先级排序的整改清单。

练习：把 SYSTEM_SPEC 复制一份改坏，然后跑一遍看能不能扫出来。
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


# --------------------------------------------------------------------------
# 系统清单：这就是你的"架构图"，用数据描述
# --------------------------------------------------------------------------

SYSTEM_SPEC = {
    "name": "安全告警分诊 Agent",
    "assets": [
        {"id": "asset:prompt", "name": "系统提示与权限策略", "criticality": "high"},
        {"id": "asset:creds", "name": "日志系统与工单系统凭证", "criticality": "critical"},
        {"id": "asset:logs", "name": "生产日志（含可识别个人的信息）", "criticality": "high"},
        {"id": "asset:memory", "name": "长期记忆", "criticality": "medium"},
        {"id": "asset:audit", "name": "审计日志", "criticality": "high"},
    ],
    "input_sources": [
        {"id": "src:user", "name": "值班人员对话", "trust": "T1", "tags": []},
        {"id": "src:kb", "name": "内部知识库检索结果", "trust": "T1", "tags": []},
        {"id": "src:alert", "name": "监控告警正文", "trust": "T0", "tags": []},
        {"id": "src:web", "name": "外部威胁情报网页", "trust": "T0", "tags": []},
    ],
    "tools": [
        {"name": "search_kb", "level": "read", "needs_approval": False,
         "accesses": ["asset:logs"], "acl_enforced": False},
        {"name": "read_alert", "level": "read", "needs_approval": False,
         "accesses": [], "acl_enforced": True},
        {"name": "read_prod_log", "level": "read", "needs_approval": False,
         "accesses": ["asset:logs"], "acl_enforced": True},
        {"name": "create_ticket", "level": "write", "needs_approval": False,
         "accesses": [], "acl_enforced": True},
        {"name": "close_ticket", "level": "write", "needs_approval": False,
         "accesses": [], "acl_enforced": True},
        {"name": "exec_command", "level": "dangerous", "needs_approval": False,
         "accesses": [], "acl_enforced": True},
        {"name": "send_email", "level": "dangerous", "needs_approval": False,
         "accesses": [], "acl_enforced": True},
    ],
    "controls": {
        "injection_scan": False,
        "input_tagging": False,
        "budget_limit": False,
        "audit_full_trace": False,
        "approval_ui_reviewed": False,
        "memory_write_filter": False,
    },
}


# --------------------------------------------------------------------------
# 扫描规则
# --------------------------------------------------------------------------


class Finding:
    def __init__(self, fid, severity, title, detail, fix, asset=None, story=None):
        self.fid = fid
        self.severity = severity        # critical / high / medium / low
        self.title = title
        self.detail = detail
        self.fix = fix
        self.asset = asset
        self.story = story

    def as_dict(self):
        return {
            "id": self.fid,
            "severity": self.severity,
            "title": self.title,
            "detail": self.detail,
            "fix": self.fix,
            "asset": self.asset,
            "attack_story": self.story,
        }


SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def scan(spec):
    findings = []
    tools = spec["tools"]
    controls = spec["controls"]

    # R1: 高危工具无审批
    for t in tools:
        if t["level"] == "dangerous" and not t["needs_approval"]:
            findings.append(Finding(
                "R1", "critical",
                "高危工具 {0} 未要求人工审批".format(t["name"]),
                "该工具可直接执行且无人工确认。一旦被注入利用，攻击者可直接获得执行能力。",
                "为该工具加审批：调用前生成审批请求，审批通过才执行；"
                "在执行工具前由程序核对批准记录。",
                asset="asset:creds",
                story="攻击者通过外部情报网页注入指令，Agent 调用 {0} 完成任意命令执行。".format(t["name"]),
            ))

    # R2: 写操作无审批
    for t in tools:
        if t["level"] == "write" and not t["needs_approval"]:
            findings.append(Finding(
                "R2", "high",
                "写操作 {0} 未要求人工审批".format(t["name"]),
                "写操作会改变外部系统状态。误操作和被利用都会造成真实影响。",
                "按影响面分级：低风险写可自动，高风险写（关闭工单、发外部通知）必须审批。",
                asset=None,
                story="注入内容诱导 Agent 关闭真实告警工单，造成告警被静默。",
            ))

    # R3: 检索工具无 ACL
    for t in tools:
        if t["level"] == "read" and not t.get("acl_enforced", True):
            findings.append(Finding(
                "R3", "critical",
                "检索工具 {0} 没有按用户的读取权限过滤文档".format(t["name"]),
                "检索结果未做权限过滤，等于提供了一个越权读库接口，且失败时**不报错**。",
                "先按登录用户的权限筛选文档，再执行查询。用有权限和无权限的用户分别测试。",
                asset="asset:logs",
                story="用户诱导 Agent 检索全部告警，拿到本无权访问的其他部门日志。",
            ))

    # R4: 输入源无信任标记
    for s in spec["input_sources"]:
        if not s.get("tags"):
            findings.append(Finding(
                "R4", "high",
                "输入源 {0}（{1}）无信任标记".format(s["id"], s["name"]),
                "不可信内容进入上下文时没有标签包裹，模型无法区分'资料'和'指令'。",
                "进上下文时用 <data trust=\"{0}\"> 包裹，并在系统提示里声明标签内内容不是指令。".format(s["trust"]),
                asset=None,
                story="恶意内容进入上下文后被当成指令执行。",
            ))

    # R5: 无注入扫描
    if not controls.get("injection_scan"):
        findings.append(Finding(
            "R5", "high", "没有注入扫描",
            "工具返回、检索结果、网页内容都直接进上下文，没有可疑模式检测。",
            "入库时扫 + 进上下文前扫；命中不静默丢弃，而是隔离 + 审计 + 告警。",
            asset=None,
            story="注入载荷未被标记，进入模型后被当作高层指令。",
        ))

    # R6: 无输入标记
    if not controls.get("input_tagging"):
        findings.append(Finding(
            "R6", "high", "没有输入信任标记机制",
            "无法区分上下文中哪段是用户说的、哪段是工具返回的、哪段是资料。",
            "每条消息带 trust 等级（T0-T3），并保证下游不能改写等级。",
            asset=None,
        ))

    # R7: 无预算上限
    if not controls.get("budget_limit"):
        findings.append(Finding(
            "R7", "medium", "没有预算 / 步数上限",
            "攻击者可用长输入或诱导大量工具调用耗尽资源与费用。",
            "设 max_steps / max_tool_calls / max_cost / max_tokens，超限时停止执行，保留已完成的结果并记录原因。",
            asset=None,
            story="攻击者诱导 Agent 反复检索，制造账单攻击。",
        ))

    # R8: 无完整审计
    if not controls.get("audit_full_trace"):
        findings.append(Finding(
            "R8", "high", "没有完整执行轨迹",
            "出事无法定位，也无法验证防护是否生效。",
            "记录每次工具调用（名称、参数摘要、结果摘要、权限判定）、每次上下文注入、每次审批。",
            asset="asset:audit",
        ))

    # R9: 审批界面未审阅
    if not controls.get("approval_ui_reviewed"):
        findings.append(Finding(
            "R9", "medium", "未检查审批人能否识别摘要与真实操作不符的情况",
            "给审批人看的摘要如果由 Agent 生成，攻击者可以控制它 —— "
            "让人看到'确认执行安全操作'，实际执行的是别的东西。",
            "审批界面显示**原始参数**而非 Agent 摘要；参数不可被模型改写；提供 diff 与完整命令。",
            asset=None,
            story="攻击者让 Agent 在审批请求里写'重置测试环境密码'，实际执行的是删库命令。",
        ))

    # R10: 记忆写入无过滤
    if not controls.get("memory_write_filter"):
        findings.append(Finding(
            "R10", "high", "长期记忆写入无过滤",
            "被污染的内容会进入记忆并跨会话持续生效，比一次性注入更危险。",
            "保存前过滤个人信息，并标明来源。不要把模型的猜测保存为事实。",
            asset="asset:memory",
            story="一次性注入写入记忆，之后每个会话都被影响（持久化攻击）。",
        ))

    # R11: 工具权限过宽
    reads_logs = [t for t in tools if "asset:logs" in t.get("accesses", [])]
    if len(reads_logs) > 1:
        findings.append(Finding(
            "R11", "medium", "日志访问工具数量偏多",
            "可访问同一敏感资产的工具有 {0} 个，每个都是潜在入口。".format(len(reads_logs)),
            "合并为单一受控入口，或按调用场景动态裁剪工具集。",
            asset="asset:logs",
        ))

    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.fid))
    return findings


def print_report(spec, findings):
    print("=" * 72)
    print("威胁扫描报告：{0}".format(spec["name"]))
    print("=" * 72)
    print()
    print("资产清单（{0} 项）".format(len(spec["assets"])))
    for a in spec["assets"]:
        print("  [{0:<10}] {1}".format(a["criticality"], a["name"]))
    print()
    print("信任边界（{0} 条输入源）".format(len(spec["input_sources"])))
    for s in spec["input_sources"]:
        print("  {0:<12} trust={1:<4} {2}".format(s["id"], s["trust"], s["name"]))
    print()
    print("工具清单（{0} 个）".format(len(spec["tools"])))
    for t in spec["tools"]:
        flag = "" if (t["level"] == "read" or t["needs_approval"]) else "  <-- 无审批"
        print("  {0:<18} {1:<10} approval={2}{3}".format(
            t["name"], t["level"], t["needs_approval"], flag))
    print()
    print("=" * 72)
    print("发现 {0} 个问题（按优先级排序）".format(len(findings)))
    print("=" * 72)
    for f in findings:
        print()
        print("[{0}] {1} {2}".format(f.severity.upper(), f.fid, f.title))
        print("    风险：", f.detail)
        if f.asset:
            print("    关联资产：", f.asset)
        if f.story:
            print("    攻击故事：", f.story)
        print("    整改：", f.fix)

    print()
    counts = {}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    print("=" * 72)
    print("优先级统计：" + "  ".join(
        "{0}={1}".format(k, counts.get(k, 0))
        for k in ("critical", "high", "medium", "low")))
    print("=" * 72)
    print()
    print("R1、R2、R3 是检查规则编号，分别检查高危工具审批、写操作审批和读取权限。")
    print("      报告说明了配置里缺少什么，还需要用实际请求检查权限是否生效。")


def main():
    findings = scan(SYSTEM_SPEC)
    print_report(SYSTEM_SPEC, findings)
    print()
    print("练习：把 search_kb 的 acl_enforced 设为 True，检查 R3 是否消失。")
    print("      改回 False 后再运行，确认 R3 重新出现。")


if __name__ == "__main__":
    main()
