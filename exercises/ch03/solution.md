# 练习 Ch03 参考解

## 03-1

    import json

    def plan_execute(user_input, planner, executor_llm, tools, max_steps=8):
        plan_msg = [{"role": "user",
                     "content": "把下面的任务拆成 JSON 步骤列表：{0}".format(user_input)}]
        raw = planner.chat(plan_msg)["content"]
        try:
            plan = json.loads(raw)
        except json.JSONDecodeError as exc:
            plan_msg.append({"role": "assistant", "content": raw})
            plan_msg.append({"role": "user",
                             "content": "这不是合法 JSON（{0}），请重新输出。".format(exc)})
            raw = planner.chat(plan_msg)["content"]
            plan = json.loads(raw)   # 第二次还错就该 raise，走人工

        results = []
        for step in plan:
            name = step["action"]
            args = step.get("args", {})
            out = tools[name](**args)
            results.append({"step": step, "result": out})
        return results

要点：**规划器的输出也要当不可信输入处理**（它可能输出非法 JSON、越权的动作名）。
执行前要检查 `action` 是否在允许的工具白名单里。

## 03-2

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

    subtasks = dedupe(subtasks)[:MAX_SUBTASKS]
    if len(original) > MAX_SUBTASKS:
        print("提示：子任务过多，已截断到 {0} 个".format(MAX_SUBTASKS))

截断时**要告诉模型**，否则它会以为全部都做完了。

## 03-3 参考答案

1. **L2 路由**：分类这一步用模型，之后每个分支是固定的统计脚本 —— 没必要让模型自由发挥。
2. **L4 编排者-工人 + 生成/评估**：要查多少个源事先不知道；报告质量还需要独立评估。
3. **L1 链式 + 代码校验**：翻译用模型，**术语表校验用代码**（比对白名单/词典）。
   这是最典型的"模型做语义、代码做事实"。
4. **L3 ReAct**：步数不确定，需要自己探索日志。
5. **生成 + 评估**：三条标准可以部分用代码实现（"不做承诺"= 关键词/正则检查，
   "准确"= 事实核对），"同理心"才需要模型判断。**别让模型一个人全评。**

第 5 题的陷阱：如果评估者只用模型，它会偏爱自己写的那一版；
把可自动化的标准交给代码，是最容易被忽略的省钱 + 提效手段。

