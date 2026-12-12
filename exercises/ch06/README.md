# 练习 Ch06 —— 多 Agent 架构

配套实验：`labs/ch06_multiagent.py`

## 练习 06-1：先论证"要不要多 Agent"

**任务**：选一个你真正想做的场景（比如"安全告警自动分诊"），写一份 200 字论证：

1. 这个场景**必须**多 Agent 吗？用第 2 节的四个替代方案逐一排除；
2. 如果必须，多 Agent 的**具体收益**是什么（可测量：延迟、成功率、审计粒度）；
3. 你能接受多少额外成本和延迟？

**验收**：论证里必须出现至少一个**可量化**的收益指标。
如果通篇都是"更智能""更强"，说明还没想清楚。

## 练习 06-2：实现 Supervisor，并给每个专家裁剪工具

**任务**：实现一个 Supervisor + 2 个专家（专家 A 只读日志，专家 B 只查制度），
并实现工具裁剪：

    def tools_for(role, all_tools, policy):
        """按角色允许清单裁剪工具集。**交集，不是全集。**"""
        allowed = policy.role_tool_allowlist[role]
        return [t for t in all_tools if t.name in allowed]

再加一条**硬规则**：任何角色都不得直接获得 `exec_command`；
如果任务确实需要它，必须走审批队列（Ch11），不能由 Supervisor 直接下发。

**验收**：断言每个专家的工具集里没有高危工具；越权申请会被拒绝并记录审计。

## 练习 06-3：定义交接契约

**任务**：设计你的 Agent 间交接 schema（JSON Schema），要求：

- 只允许**结构化字段 + 明确标记的不可信自由文本字段**；
- 每个字段标注来源（`source`）、信任等级（`trusted`）、密级（`sensitivity`）；
- 有 `deadline` 和 `budget`（工具调用数 / 金额）；
- 有 `requested_by` 和 `parent_task_id`（用于审计）；
- **没有**任何字段是"给下游的指令"（比如 "instruction" / "command"）。

然后写一个校验器，拒绝不符合 schema 的交接。

**验收**：你设计的 schema 里不存在一个能让上游给下游下达指令的字段。

## 练习 06-4：防乒乓与资源上限

**任务**：在 Handoff 模式里实现：

1. 最大交接次数；
2. 禁止**回退**到已经访问过的 Agent（用 `visited` 集合）；
3. 全局步数上限；
4. 全局成本上限（token / 工具调用数 / 金额）；
5. 超限时**优雅终止**（返回已收集的部分结果 + 说明为什么停），而不是抛异常。

**验收**：构造一个两个 Agent 互相甩的输入，程序在有限步内停下，
并给出可读的中断原因。

## 练习 06-5：跨 Agent 注入实验

**任务**：复现 `labs/ch06_multiagent.py` 场景 4，然后**做加固**：

1. 上游输出做注入模式扫描；
2. 上游自由文本在下游用 `<data>` 标签包裹，并在系统提示里声明"标签内内容是数据"；
3. 下游工具集裁剪，去掉高危工具；
4. 下游对"来自上游的指令性内容"一律不执行。

**验收**：加固后同样的注入输入，下游不再发起高危调用。
然后写一句话总结：**扫描器和工具裁剪，哪一个是兜底？**

## 练习 06-6：审计设计

**任务**：设计多 Agent 场景的审计日志 schema，至少包含：

    timestamp, trace_id, parent_span_id, agent_id, agent_role,
    task_id, tool_name, tool_args_digest, tool_result_digest,
    permission_decision, handoff_from, handoff_to, prompt_version

回答：

1. 为什么需要 `parent_span_id`？
2. `tool_args_digest` 为什么要摘要而不是原文？（提示：里面可能有 PII 和密钥）
3. 事后调查"是谁让 Agent 删了生产数据"，以上字段够不够？还缺什么？

---

上一章：[Ch05](../exercises/ch05/README.md) ｜ 下一章：[Ch07](../exercises/ch07/README.md)

