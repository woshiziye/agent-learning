"""同一问题，两种假模型。只改变工具返回的模拟温度。"""
import argparse
import json

from loop import run_agent
from mock.llm import MockLLM
from mock.tools import ToolRegistry


def compare(temp):
    def observe(city):
        """读取合成温度。"""
        return json.dumps({"city": city, "temp": temp}, ensure_ascii=False)

    script = [{"tool_calls": [{"name": "get_weather", "arguments": {"city": "上海"}}]},
              "上海 26°C"]
    for mode, model in [("预填答案", MockLLM(script)), ("读取回执", MockLLM())]:
        reg = ToolRegistry({"get_weather": observe})
        answer, msgs = run_agent("上海天气", model, reg, log=lambda _: None)
        print(mode, "回执", msgs[3]["content"], "最终回答", answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("temp", nargs="?", type=int, default=31)
    compare(parser.parse_args().temp)
