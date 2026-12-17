"""第一章：把一条模型回复拆开。只使用合成的天气数据。"""
import json
import sys

from mock.llm import MockLLM
from mock.tools import build_registry

if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "上海天气"
    registry = build_registry(write=False)
    model = MockLLM()
    messages = [{"role": "user", "content": question}]
    reply = model.chat(messages, tools=registry.specs())
    print("① 模型回复", reply)
    print("② 工具调用尝试数", len(registry.call_log))
    if reply.get("tool_calls"):
        call = reply["tool_calls"][0]
        function = call["function"]
        args = json.loads(function["arguments"])
        print("③ JSON 解码后的参数", args)
        result = registry.call(function["name"], args)
        print("④ 工具回执", {"role": "tool", "tool_call_id": call["id"], "content": result})
        print("⑤ 工具调用尝试数", len(registry.call_log))
    else:
        print("本轮没有请求工具。")
