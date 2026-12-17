"""给第二章自己的 run_agent 打分。默认检验教材实现，加 --mine 检验 my_02.py。"""
import sys
import unittest

from mock.llm import MockLLM
from mock.tools import build_registry

if "--mine" in sys.argv:
    sys.argv.remove("--mine")
    from my_02 import run_agent
else:
    from loop import run_agent


def weather(args, ident="weather"):
    return {"name": "get_weather", "arguments": args, "id": ident}


class LoopTests(unittest.TestCase):
    def setUp(self):
        self.reg = build_registry(write=False)

    def test_direct(self):
        answer, _ = run_agent("你好", MockLLM(["你好"]), self.reg)
        self.assertEqual((answer, self.reg.call_log), ("你好", []))

    def test_observation(self):
        # 没有预填最终答案。只有写入工具结果，第二轮才能读到查询返回的温度。
        model = MockLLM()
        answer, history = run_agent("北京天气", model, self.reg)
        self.assertIn("19", answer)
        self.assertEqual([len(turn) for turn in model.history], [2, 4])
        self.assertEqual(history[3]["tool_call_id"], history[2]["tool_calls"][0]["id"])

    def test_pairing_and_retry(self):
        model = MockLLM([
            {"tool_calls": [weather("{", "a"), weather({"city": "未知"}, "b")]},
            {"tool_calls": [weather({"city": "杭州"}, "c")]},
        ])
        answer, history = run_agent("天气", model, self.reg)
        results = [m for m in history if m["role"] == "tool"]
        self.assertEqual([m["tool_call_id"] for m in results], ["a", "b", "c"])
        for result in results[:2]:
            self.assertIn("错误", result["content"])
        self.assertIn("27", answer)

    def test_stop_after_tool(self):
        answer, history = run_agent("上海天气", MockLLM(), self.reg, max_steps=1)
        self.assertIn("未完成", answer)
        self.assertEqual((history[-1]["role"], len(self.reg.call_log)), ("tool", 1))

    def test_unknown_and_bad_shape(self):
        calls = [{"name": "missing"}, weather("[]", "a"), weather({}, "b")]
        _, history = run_agent("测试", MockLLM([{"tool_calls": calls}, "结束"]), self.reg)
        errors = [m for m in history if m["role"] == "tool" and "错误" in m["content"]]
        self.assertEqual(len(errors), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
