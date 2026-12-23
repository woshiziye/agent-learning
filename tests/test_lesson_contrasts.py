"""对照讲义中的判断与本地实验。所有输入均为合成数据。"""
from contextlib import redirect_stdout
import importlib
import io
import re
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs"))


def capture(function, *args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        function(*args)
    return buf.getvalue()


def run_example(name, *args):
    return subprocess.check_output([sys.executable, "-B", str(ROOT / "labs" / name), *args],
                                   cwd=ROOT, text=True, encoding="utf-8", timeout=15)


class LessonContrasts(unittest.TestCase):
    def test_weather_keyword_misses_reading_and_triggers_on_translation(self):
        for question in ("上海现在多少度？", "把上海气温翻译成英文"):
            with self.subTest(question=question):
                output = run_example("01_messages.py", question)
                self.assertIn("收到：" + question, output)
                self.assertIn("② 【教学观察】工具调用尝试数 0", output)
                self.assertNotRegex(output, "[③④⑤]")
                self.assertIn("本轮没有请求工具", output)
                self.assertNotIn("工具回执", output)

        output = run_example("01_messages.py", "把上海天气翻译成英文")
        self.assertIn("get_weather", output)
        self.assertRegex(output, r'工具回执.*"city": "上海".*"temp": 26')
        self.assertEqual(output.count("模型回复"), 1)
        self.assertEqual(re.findall(r"^([①-⑤]) 【教学观察】工具调用尝试数 (\d+)$", output, re.M),
                         [("②", "0"), ("⑤", "1")])
        self.assertTrue(output.rstrip().endswith("工具调用尝试数 1"))

    def test_disabling_display_preserves_the_loop(self):
        from loop import run_agent
        from mock.llm import MockLLM
        from mock.tools import build_registry

        def run(limit, log):
            reg = build_registry()
            model = MockLLM()
            answer, messages = run_agent("上海天气", model, reg, max_steps=limit, log=log)
            return answer, messages, reg.call_log, model.history

        for limit in (1, 2):
            lines = []
            shown = run(limit, lines.append)
            quiet = run(limit, lambda _: None)
            self.assertTrue(lines)
            self.assertEqual(shown, quiet)
            _, messages, attempts, inputs = quiet
            self.assertEqual((len(attempts), len(inputs)), (1, limit))
            self.assertEqual(messages[-1]["role"], "tool" if limit == 1 else "assistant")

    def test_request_limit_includes_denials_without_printing(self):
        guard = importlib.import_module("08_frameworks").Guard()
        self.assertFalse(guard.check("exec_command", {})[0])
        for _ in range(4):
            self.assertTrue(guard.check("search_docs", {"query": "报销"})[0])
        self.assertEqual(guard.check("search_docs", {"query": "报销"}), (False, "超出工具调用预算"))

    def test_model_rounds_and_tool_calls(self):
        scenario = importlib.import_module("02_raw_agent").scenario_c
        first, second = capture(scenario, 1), capture(scenario, 2)
        self.assertIn("模型请求 1 次，工具尝试 1 次，最后一条消息来自 tool", first)
        self.assertIn("模型请求 2 次，工具尝试 1 次，最后一条消息来自 assistant", second)
        for output in (first, second):
            self.assertIn("北京", output)
            self.assertIn("19", output)

    def test_retrieval_stops_at_candidates(self):
        rag = importlib.import_module("06_rag")
        with patch.object(rag, "assemble") as assemble:
            output = capture(rag.scenario_acl)
            assemble.assert_not_called()
        self.assertIn("alice 按名单过滤 候选编号 []", output)
        self.assertIn("bob 按名单过滤 候选编号 ['doc-100']", output)
        self.assertIn("alice 未过滤（本地对照） 候选编号 ['doc-100']", output)

    def test_cost_counts_second_pass_even_when_label_changes(self):
        route = importlib.import_module("09_model_layer")
        text = "a" * 19  # 关键词判简单，长度判复杂
        with patch.object(route, "INTENTS", [(text, "hard")]):
            for value, expected in ((0.6, "0.0010"), (0.5, "0.0205")):
                output = capture(route.scenario_routing, value)
                row = next(x.split() for x in output.splitlines() if x.strip().startswith("cascade"))
                self.assertEqual(row[1], expected)
        for value, count, amount in ((0.6, 0, "0.0430"), (0.5, 3, "0.0445")):
            output = capture(route.scenario_routing, value)
            self.assertIn(f"级联第二次分类 {count} 次", output)
            self.assertRegex(output, rf"cascade\s+{re.escape(amount)}\s+5/5")

    def test_missing_denominator_is_not_zero(self):
        output = run_example("10_eval.py")
        self.assertIn("跨组样本数 2/2", output)
        self.assertIn("跨组样本数 0/2", output)
        self.assertEqual(output.count("跨组样本数 未测"), 3)

    def test_preflight_is_not_a_write(self):
        output = run_example("15_authorize.py")
        self.assertIn("预检 ready → 12 秒提交 expired，工单号 无，写入 0 张", output)
        self.assertIn("提交 created → 12 秒提交 replay，工单号 T1，写入 1 张", output)

    def test_field_order(self):
        output = run_example("17_supply.py")
        rows = {line.split()[0]: line.split()[-1] for line in output.splitlines()}
        self.assertEqual(rows["字典换序"], "允许")
        self.assertEqual(rows["数组换序"], "隔离")
