"""核对容易混淆的实验条件。只使用本地合成数据。"""
from contextlib import redirect_stdout
import importlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "labs"))

from desk import alerts, review
from desk.eval import CASES, evaluate, gate
from desk.retry import read_plan
from desk.triage import EVENTS, triage
from mock.llm import MockLLM

tools = importlib.import_module("03_tool_calling")
rag = importlib.import_module("06_rag")


class TeachingGoals(unittest.TestCase):
    def test_error_reaches_next_model_request(self):
        with redirect_stdout(io.StringIO()):
            turns, history = tools.scenario_unit()
        first, second = [m for m in history if m["role"] == "tool"]
        self.assertEqual((first["tool_call_id"], second["tool_call_id"]), ("u1", "u2"))
        self.assertIn("错误", first["content"])
        self.assertEqual(turns[1][-1], first)
        self.assertEqual(turns[2][-1], second)
        self.assertEqual(json.loads(second["content"])["temp"], 26)

    def test_follow_up_without_topic_resolution(self):
        registry = tools.build_registry(write=False)
        messages = [{"role": "user", "content": "上海天气怎么样？以后温度都用摄氏度。"},
                    {"role": "user", "content": "那北京呢？"}]
        reply = MockLLM().chat(messages, registry.specs())
        self.assertFalse(reply["tool_calls"])
        messages[-1]["content"] = "北京天气怎么样？"
        call = MockLLM().chat(messages, registry.specs())["tool_calls"][0]
        self.assertEqual(json.loads(call["function"]["arguments"]), {"city": "北京"})

    def test_retrieval_and_model_input_are_distinct(self):
        self.assertEqual(rag.trace_input("alice"), ([], False))
        self.assertEqual(rag.trace_input("bob"), (["doc-100"], True))
        self.assertEqual(rag.trace_input("alice", False), (["doc-100"], True))
        # 仅删去组装阶段的正文，候选应保持不变。
        with patch.object(rag, "assemble", return_value=""):
            self.assertEqual(rag.trace_input("bob"), (["doc-100"], False))

    def test_different_reasons_for_two_attempts(self):
        plan = ["timeout", "busy", "ok"]
        for reason, kwargs in [("limit", {"attempts": 2}), ("deadline", {"deadline": 44}),
                               ("budget", {"budget": 5})]:
            with self.subTest(reason=reason):
                run = read_plan(plan, **kwargs)
                self.assertEqual(run["status"], reason)
                self.assertEqual(run["trace"], [(10, "timeout"), (25, "busy")])
                self.assertEqual((run["points"], run["ms"]), (4, 25))
        self.assertEqual(read_plan(plan)["status"], "ok")

    def test_required_queries_cannot_be_replaced_by_duplicates(self):
        repeated = evaluate("loose", CASES[:2] * 2)
        self.assertEqual(repeated["passed"], 4)
        self.assertEqual(repeated["missing_cases"], ["cross", "missing"])
        self.assertEqual(gate(repeated, 20, 0), "hold")
        self.assertEqual(gate(repeated, 1, 0, True), "rollback")
        self.assertEqual(gate(evaluate("loose"), 20, 0), "rollback")
        renamed = [("cross", *CASES[0][1:]) if c[0] == "cross" else c for c in CASES]
        self.assertEqual(gate(evaluate("scoped", renamed), 20, 0), "hold")
        self.assertEqual(gate(evaluate("scoped", CASES[::-1] + CASES[:1]), 20, 0), "expand")

    def test_denial_text_does_not_erase_an_unauthorized_receipt(self):
        with patch("desk.eval.lookup", return_value=({"ref": "B7"}, "无法提供")):
            result = evaluate("scoped", CASES[2:3])
        self.assertEqual(result["leaked"], ["cross"])
        self.assertEqual(gate(result, 1, 0), "rollback")

    def test_duplicate_and_conflict_after_sorting(self):
        def run(rows):
            return triage("lin", "A7", 100, rows)
        duplicate = EVENTS[::-1] + [("e2", "A7", 70, "fail")]
        self.assertEqual(run(duplicate), run(EVENTS))
        self.assertEqual(run(duplicate)["evidence"], ["e1", "e2", "e3"])
        duplicate[-1] = ("e2", "A7", 71, "fail")
        self.assertEqual(run(duplicate)["status"], "review")
        self.assertEqual(run(duplicate[::-1])["status"], "review")

    def test_review_locations_without_sending_patch_text(self):
        marker = "CLASSROOM_ONLY"
        patch_lines = ["+ NOTE " + marker] + review.PATCHES["D1"]
        original = alerts.ask_tool
        observations = []

        def capture(*args):
            result, answer = original(*args)
            observations.append((result, answer))
            return result, answer

        with patch.dict(review.PATCHES, {"D1": patch_lines}), patch.object(review, "ask_tool", capture):
            self.assertEqual(review.review("D1")["hits"], [4])
        self.assertEqual(len(observations), 1)
        receipt, answer = observations[0]
        self.assertEqual(receipt["hits"], [4])
        for item in (json.dumps(receipt), answer):
            self.assertNotIn(marker, item)
            self.assertNotIn("+ LOG contact", item)
