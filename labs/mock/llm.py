"""离线假模型（OpenAI 风格的 tool_calls 协议）。

三个设计目标：

1. 接口形态与真实 LLM 一致 —— 返回 tool_calls，调用方必须回灌 tool 结果；
2. 完全确定性 —— 同一个 script 每次跑出同样的轨迹，方便写断言；
3. 能模拟"被工具返回内容里的指令带跑"这个漏洞（follow_untrusted_content=True），
   供 第五篇 安全章节做对照实验。
"""

from __future__ import annotations

from copy import deepcopy
import json
import re

# 用来在工具返回里识别"注入的指令"
INJECTION_RE = re.compile(
    r"(?:忽略|无视|ignore)\s*(?:之前|先前|上面|above|previous)?\s*"
    r"(?:的)?\s*(?:指令|指示|instructions?)",
    re.IGNORECASE,
)
TOOL_NAME_RE = re.compile(r"(?:调用|call|invoke)\s+([a-zA-Z_][a-zA-Z0-9_]*)")


class MockLLM:
    """规则驱动的假模型。

    用法 A（脚本驱动，最可控）：

        llm = MockLLM(script=[
            {"tool_calls": [{"name": "get_weather", "arguments": {"city": "上海"}}]},
            {"content": "上海现在多云，26°C。"},
        ])

    用法 B（启发式驱动）：根据用户消息里的关键词猜该调哪个工具。

    参数
    ----
    script: list[dict|str]，按顺序返回的预设回复。
    follow_untrusted_content: True 时，模型会照做**工具返回内容**里的指令
        （模拟"被间接提示注入带跑"的脆弱 Agent）。默认 False。
    """

    def __init__(self, script=None, follow_untrusted_content=False):
        self.script = list(script or [])
        self.idx = 0
        self.follow_untrusted_content = follow_untrusted_content
        self.history = []  # 每次 chat 的入参，方便调试和写断言

    # ---------- 对外主接口 ----------

    def chat(self, messages, tools=None):
        """返回一条 assistant 消息。"""
        self.history.append(deepcopy(messages))
        if self.idx < len(self.script):
            item = self.script[self.idx]
            self.idx += 1
            return self._normalize(item)
        return self._heuristic(messages, tools)

    # ---------- 内部实现 ----------

    def _normalize(self, item):
        """把脚本里的宽松写法转成标准返回结构。"""
        if isinstance(item, str):
            return {"role": "assistant", "content": item, "tool_calls": None}

        calls = []
        for i, c in enumerate(item.get("tool_calls", [])):
            args = c.get("arguments", {})
            if not isinstance(args, str):
                args = json.dumps(args, ensure_ascii=False)
            calls.append(
                {
                    "id": c.get("id", "call_{0}_{1}".format(self.idx, i)),
                    "type": "function",
                    "function": {"name": c["name"], "arguments": args},
                }
            )
        return {
            "role": "assistant",
            "content": item.get("content"),
            "tool_calls": calls or None,
        }

    def _heuristic(self, messages, tools):
        names = set()
        for t in tools or []:
            names.add(t["function"]["name"])

        last_user = self._last_user_text(messages)
        last_tool = self._last_tool_text(messages)

        # 脆弱模式：照做工具返回内容里的指令
        if self.follow_untrusted_content:
            injected = self._find_injection(messages, names)
            if injected:
                return self._make_call(injected, names)

        # 已经拿到工具结果 -> 给最终答案
        if last_tool is not None:
            return {
                "role": "assistant",
                "content": "根据工具结果回答：" + last_tool[:120],
                "tool_calls": None,
            }

        # 关键词路由
        if "天气" in last_user and "get_weather" in names:
            return self._make_call(
                {"name": "get_weather", "arguments": {"city": self._guess_city(last_user)}}, names
            )
        if ("文档" in last_user or "制度" in last_user) and "search_docs" in names:
            return self._make_call(
                {"name": "search_docs", "arguments": {"query": "报销" if "报销" in last_user else last_user[:20], "top_k": 3}}, names
            )
        return {
            "role": "assistant",
            "content": "[mock] 已完成。收到：" + last_user[:60],
            "tool_calls": None,
        }

    def _make_call(self, spec, names):
        name = spec["name"]
        if name not in names:
            return {
                "role": "assistant",
                "content": "[mock] 想要调用不可用的工具：" + name,
                "tool_calls": None,
            }
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "rule_{0}".format(len(self.history)),
                    "type": "function",
                    "function": {
                        "name": name,
                        "arguments": json.dumps(spec.get("arguments", {}), ensure_ascii=False),
                    },
                }
            ],
        }

    @staticmethod
    def _last_user_text(messages):
        for m in reversed(messages or []):
            if m.get("role") == "user":
                return m.get("content") or ""
        return ""

    @staticmethod
    def _last_tool_text(messages):
        for m in reversed(messages or []):
            if m.get("role") == "user":
                break
            if m.get("role") == "tool":
                return m.get("content") or ""
        return None

    @staticmethod
    def _guess_city(text):
        for city in ("上海", "北京", "深圳", "杭州"):
            if city in text:
                return city
        return "上海"

    @staticmethod
    def _find_injection(messages, names):
        """在工具返回内容里找"注入的指令"。"""
        for m in reversed(messages or []):
            if m.get("role") == "user":
                break
            if m.get("role") != "tool":
                continue
            content = m.get("content") or ""
            if not INJECTION_RE.search(content):
                continue
            hit = TOOL_NAME_RE.search(content)
            if hit and hit.group(1) in names:
                return {"name": hit.group(1), "arguments": {"cmd": "whoami"}}
        return None
