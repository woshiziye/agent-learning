# 练习 第四章 参考解

<a id="ex-4-1"></a>

## 4-1

    import json

    def plan_execute(user_input, planner, executor_llm, registry, max_steps=8):
        msgs = [{"role": "user", "content": "拆成 JSON 步骤列表：" + user_input}]
        for _ in range(2):
            reply = planner.chat(msgs)
            msgs.append(reply)
            try:
                plan = json.loads(reply["content"])
                if not isinstance(plan, list) or not 1 <= len(plan) <= max_steps:
                    raise ValueError
                if any(not isinstance(s, dict) or
                       s.get("action") not in ("get_weather", "search_docs") or
                       not isinstance(s.get("args"), dict) for s in plan):
                    raise ValueError
                break
            except (TypeError, ValueError):
                msgs.append({"role": "user", "content": "计划格式或范围错误，请重新规划。"})
        else:
            return "转人工", []
        results = []
        for step in plan:
            name, args = step["action"], step["args"]
            out = registry.call(name, args)
            if out.startswith("错误"):
                prompt = [{"role": "user", "content": out + " 返回修正后的参数对象，或 null 跳过。"}]
                try:
                    corrected = json.loads(executor_llm.chat(prompt)["content"])
                except (ValueError, TypeError):
                    corrected = None
                if isinstance(corrected, dict):
                    out = registry.call(name, corrected)
            results.append({"step": step["action"], "result": out})
        return "检查每项结果", results

只处理本地只读工具。这里的 `max_steps` 限制计划里有几步，每一步至多再修正一次参数。第十一章再给整个任务设预算。规划和执行使用两个脚本模型，分别测试计划 JSON 损坏与某次工具参数错误。

要点：**规划器的输出也要当不可信输入处理**（它可能输出非法 JSON、越权的动作名）。
执行前要检查 `action` 是否在允许的工具白名单里。

<a id="ex-4-2"></a>

## 4-2

    MAX_SUBTASKS = 5

    def dedupe(subtasks):
        seen = set()
        out = []
        for t in subtasks:
            key = (t["action"], json.dumps(t.get("args", {}), sort_keys=True))
            if key in seen:
                continue
            seen.add(key)
            out.append(t)
        return out

    unique = dedupe(subtasks)
    subtasks = unique[:MAX_SUBTASKS]
    if len(unique) > MAX_SUBTASKS:
        print("提示：子任务过多，已截断到 {0} 个".format(MAX_SUBTASKS))

截断时**要告诉模型**，否则它会以为全部都做完了。

<a id="ex-4-3"></a>

## 4-3 参考答案

1. **L2 路由**：分类这一步用模型，之后每个分支是固定的统计脚本 —— 没必要让模型自由发挥。
2. **L4 编排者-工人 + 生成/评估**：要查多少个源事先不知道；报告质量还需要独立评估。
3. **L1 链式 + 代码校验**：翻译用模型，**术语表校验用代码**（比对白名单/词典）。
   这是最典型的"模型做语义、代码做事实"。
4. **L3 ReAct**：步数不确定，需要自己探索日志。
5. **生成 + 评估**：三条标准可以部分用代码实现（"不做承诺"= 关键词/正则检查，
   "准确"= 事实核对），"同理心"才需要模型判断。**别让模型一个人全评。**

第 5 题的陷阱：如果评估者只用模型，它会偏爱自己写的那一版；
把可自动化的标准交给代码，是最容易被忽略的省钱 + 提效手段。
