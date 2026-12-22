# 练习 第四章 参考解

<a id="ex-4-1"></a>

## 4-1

[回到 4.3 · 计划生成与执行](../../docs/p2/04.md#s3)

先在 [paradigm_orchestrator](../../labs/04_paradigms.py#L73-L93) 找到计划文字和固定执行列表。本题要求计划真正影响执行，因此下面要先解析，再检查所有步骤，最后才开始调用。两次格式都错应返回“转人工”，注册表没有任何尝试。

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
            if name == "get_weather" and out.startswith("错误：unit 只能是"):
                failure = json.dumps({"action": name, "args": args, "error": out},
                                     ensure_ascii=False)
                prompt = [{"role": "user", "content": failure +
                           " 返回修正后的参数对象，或 null 跳过。"}]
                try:
                    corrected = json.loads(executor_llm.chat(prompt)["content"])
                except (ValueError, TypeError):
                    corrected = None
                if isinstance(corrected, dict):
                    out = registry.call(name, corrected)
            results.append({"step": step["action"], "result": out})
        return "检查每项结果", results

这个示例只为本地天气工具的单位错误请求一次修正。其他错误保留原结果，不自动重试。这里的 `max_steps` 限制计划里有几步，每一步至多再修正一次参数。第十一章再给整个任务设预算。规划和执行使用两个脚本模型，分别测试计划 JSON 损坏与某次工具参数错误。

要点：**规划器的输出也要当不可信输入处理**（它可能输出非法 JSON、越权的动作名）。
执行前要检查 `action` 是否在允许的工具白名单里。把第二步改成未获准的工具，两次都给出这份计划，确认第一步也没执行。再只改合法计划中的城市，分别核对 `registry.call_log` 中的参数。若两次都查上海，就检查是否仍在使用固定的 `workers`。

<a id="ex-4-2"></a>

## 4-2

[回到 4.4 · 子任务分解与调度](../../docs/p2/04.md#s4)

在 [执行者循环](../../labs/04_paradigms.py#L93-L108) 之前处理列表。这里的 `subtasks` 来自你解析后的计划。先取 5 份完全相同的只读查询，去重后只应有 1 份。再取 6 份不同的查询，才会触发上限。

    import json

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

`print` 只把提示给终端用户。若汇总仍由模型完成，把“实际执行 5 项，另 1 项未执行”和被省略的编号也写进它收到的消息。这样它才能说明报告缺了哪部分。

<a id="ex-4-3"></a>

## 4-3 参考答案

[回到 4.5 · 结果评估与经验复用](../../docs/p2/04.md#s5)

先比较 [固定链式流程](../../labs/04_paradigms.py#L34-L43) 和 [工具循环](../../labs/04_paradigms.py#L56-L69)。前者在运行前就知道要调哪两个函数，后者要等到这一轮回复才知道还有没有下一步。下列五个选择都可以用“谁决定下一步”来核对。

1. **L2 路由**：分类这一步用模型，之后每个分支是固定的统计脚本 —— 没必要让模型自由发挥。
2. **L4 编排者-工人 + 生成/评估**：要查多少个源事先不知道；报告质量还需要独立评估。
3. **L1 链式 + 代码校验**：翻译用模型，**术语表校验用代码**（比对白名单/词典）。
   这是最典型的"模型做语义、代码做事实"。
4. **L3 ReAct**：步数不确定，需要自己探索日志。
5. **生成 + 评估**：三条标准可以部分用代码实现（"不做承诺"= 关键词/正则检查，
   "准确"= 事实核对），"同理心"才需要模型判断。**别让模型一个人全评。**

以第 5 题为例，金额和编号有原文可核对，先用代码比较。关键词检查只能找出部分承诺，还要用几句换了说法的反例测试它。对同理心这类主观要求，先写好评分标准，再让人核对几个分歧样本。
