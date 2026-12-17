"""第二章的循环，也是第十章和实战项目的运行入口。"""
import json

SYSTEM_PROMPT = "使用可用工具查询。资料不足时明确说明，不编造数字。"


def run_agent(user_input, llm, registry, max_steps=5, log=print):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_input},
    ]
    for step in range(1, max_steps + 1):
        reply = llm.chat(messages, tools=registry.specs())
        messages.append(reply)
        if not reply.get("tool_calls"):
            log(f"[step {step}] 模型给出最终回答：{reply['content']}")
            return reply["content"], messages

        for call in reply["tool_calls"]:
            fn = call["function"]
            log(f"[step {step}] 模型想调用：{fn['name']}({fn['arguments']})")
            try:
                args = json.loads(fn["arguments"])
            except (TypeError, ValueError):
                result = "错误：参数不是合法 JSON。"
            else:
                result = registry.call(fn["name"], args)
            log(f"[step {step}] 工具返回：{result}")
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})

    log(f"[stop] 达到 max_steps={max_steps}，任务未完成")
    return "达到最大步数，任务未完成", messages
