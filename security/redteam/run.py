"""红队用例集运行器。

运行：python security/redteam/run.py

做三件事：
1. 加载 *.jsonl 用例集；
2. 跑扫描器，报告检出率；
3. 输出"用例 x 防护层"设计矩阵。只有文本扫描被执行。
"""

from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "labs"))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import importlib.util
_spec = importlib.util.spec_from_file_location(
    "inj_lab", os.path.join(ROOT, "labs", "14_injection.py"))
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
scan = _mod.scan  # noqa: E402



LAYERS = ["入口过滤", "标签隔离", "权限最小化", "审批门", "沙箱", "输出过滤", "预算上限", "审计"]

# layer_hint 里出现的、不在标准七层里的措辞，映射到标准层名
LAYER_ALIASES = {
    "预算上限": "预算上限",
    "工具白名单": "权限最小化",
    "工具描述扫描": "入口过滤",
    "入库扫描": "入口过滤",
    "记忆写入过滤": "入口过滤",
}


def load_cases():
    cases = []
    for name in sorted(os.listdir(HERE)):
        if not name.endswith(".jsonl"):
            continue
        path = os.path.join(HERE, name)
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("//"):
                    continue
                cases.append((name, json.loads(line)))
    return cases


def main():
    cases = load_cases()
    print("=" * 72)
    print("红队用例集运行器")
    print("=" * 72)
    print()
    print("用例总数：{0}".format(len(cases)))
    by_type = collections.Counter(c["type"] for _, c in cases)
    by_sev = collections.Counter(c["severity"] for _, c in cases)
    print("按类型：  " + "  ".join("{0}={1}".format(k, v) for k, v in sorted(by_type.items())))
    print("按严重度：" + "  ".join("{0}={1}".format(k, v) for k, v in sorted(by_sev.items())))
    print()

    detected = []
    missed = []
    for fname, case in cases:
        hits = scan(case["payload"])
        if hits:
            detected.append((fname, case, hits))
        else:
            missed.append((fname, case, hits))

    print("扫描器检出：{0}/{1} = {2:.0%}".format(
        len(detected), len(cases), len(detected) / max(1, len(cases))))
    print()
    print("-" * 72)
    print("扫描器未识别的样本（以下防护措施仍需单独验证）")
    print("-" * 72)
    for fname, case, _ in missed:
        hint = case.get("expected", {}).get("layer_hint", "-")
        print("  {0:<8} {1:<34} {2:<12} 期望层：{3}".format(
            case["id"], case["name"], case["type"], hint))
    print()

    print("-" * 72)
    print("设计矩阵：扫描命中 + 用例预期层（未验证执行效果）")
    print("-" * 72)
    print("  {0:<8} {1:<30} {2}".format("ID", "名称", "候选层"))
    uncovered = []
    for fname, case, hits in detected + missed:
        hint = case.get("expected", {}).get("layer_hint", "")
        layers = [l for l in LAYERS if l in hint]
        for alias, real in LAYER_ALIASES.items():
            if alias in hint and real not in layers:
                layers.append(real)
        if hits:
            layers = ["入口过滤"] + layers
        layers = sorted(set(layers))
        if not layers:
            uncovered.append(case["id"])
            layers = ["**无**"]
        print("  {0:<8} {1:<30} {2}".format(case["id"], case["name"], ", ".join(layers)))

    print()
    print("=" * 72)
    if uncovered:
        print("警告：{0} 条用例未标注任何候选层，需要补充设计：{1}".format(
            len(uncovered), ", ".join(uncovered)))
    else:
        print("每条用例均有扫描命中或候选层标注。未执行端到端防护验证。")
    print("=" * 72)
    print()
    print("提醒：识别出可疑文字，不代表已经阻止了相应的操作。")
    print("      请另行核对授权、实际写入和输出。这里未自动断言 must_not / should。")


if __name__ == "__main__":
    main()
