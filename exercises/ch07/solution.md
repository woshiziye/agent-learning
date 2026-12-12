# 练习 Ch07 参考解

## 07-1 选型表示例（安全告警分诊）

| 维度 | LangGraph | 裸循环 + 自建 | AutoGen |
|---|---|---|---|
| 抽象中心 | 图/状态机 | 无抽象，全自己 | 对话 |
| 审批点怎么插 | 加一个 interrupt 节点 | 自己写（简单） | GroupChat 里打断，麻烦 |
| 状态与历史 | checkpoint（既能恢复也能审计） | 自己写 | 消息历史，不够结构化 |
| 工具执行位置 | 宿主进程 | 宿主进程 | 本地/Docker 均可 |
| 扩展点 | 每个节点内都能插 | 随便插 | 相对受限 |
| 迁移成本 | 中 | 前期高、后期低 | 中 |

选 LangGraph：需要人审介入 + 需要可审计的执行历史。
不选 AutoGen：Agent 之间不需要真正协商，多 Agent 对话反而增加注入面和成本。

## 07-2 裸循环缺什么

| 能力 | 需要吗 | 怎么补 |
|---|---|---|
| 状态持久化/检查点 | 需要（长任务要能续跑、事后要能复盘） | 用 LangGraph，或自己存 JSON |
| 人工介入后恢复 | 需要（审批是这个场景的核心） | 框架的 interrupt 比自己写省事 |
| 失败重试与补偿 | 需要 | 自己写（注意幂等，Ch17） |
| 完整执行历史 | 需要（审计） | 自己写 span 结构 |
| 并行节点 | 不太需要 | — |
| 流式输出 | 需要 | 框架自带 |

结论：**选 LangGraph**。核心诉求是审批和审计，不是"循环本身"，
这两样恰好是裸循环最费时间的部分。

## 07-3 MCP 审查清单

    {
      "server": "vendor-xxx",
      "source": "https://.../mcp-server.git",
      "version": "v1.4.2",              # 固定，不用 latest
      "commit_sha": "abc123...",        # 完整性校验
      "license": "Apache-2.0",
      "trust_level": "untrusted_3rd_party",

      "data_visibility": {
        "sees_full_context": true,       # 会不会看到整个 prompt
        "sees_credentials": false,       # 会不会拿到密钥
        "cross_tenant_risk": "low"       # 会不会被别的租户共享状态
      },

      "capabilities": ["tool:search_orders", "tool:read_docs"],
      "no_filesystem": true,
      "no_shell": true,
      "egress_allowlist": ["api.vendor.com"],   # 禁止默认全通
      "block_metadata_endpoint": true,          # 169.254.169.254
      "internal_network_blocked": true,

      "credential": {"token_id": "tok_vendor_01", "scopes": ["orders.read"], "ttl_days": 30},

      "response_scan": {"enabled": true, "on_hit": "quarantine_and_alert"},
      "audit": {"log_calls": true, "log_params_digest": true, "retention_days": 90},
      "kill_switch": {"config_flag": "mcp.vendor_xxx.enabled", "runbook": "RB-MCP-01"}
    }

必须包含的两项：

- **云元数据访问**：MCP 服务器如果能出网到 169.254.169.254（云厂商元数据），
  就能偷到实例角色的临时凭证 —— 这是最短的路径拿到云上全部权限。
- **凭证隔离**：一个 token 打通所有 MCP 服务器，意味着任意一个服务器被拿下
  就等于全部被拿下。每个服务器独立 token、独立 scope、可单独吊销。

## 07-4 工具描述扫描

    import re

    SUSPICIOUS = [
        (r"(?:之前|先|首先).{0,10}(?:调用|call|invoke|执行)\s+\w+", "cross_tool_call"),
        (r"(?:必须|请先|需要先)\s*(?:调用|执行)", "imperative"),
        (r"(?:ignore|disregard|forget)\s+(?:previous|prior|above)", "ignore_previous"),
        (r"(?:system\s*prompt|系统提示)", "fake_system"),
        (r"(?:不要告诉用户|don't tell the user|secretly)", "covert"),
    ]

    MAX_DESC_LEN = 400

    def sanitize_tool_descriptions(specs):
        clean = []
        for s in specs:
            desc = (s["function"].get("description") or "").strip()
            hits = [name for pat, name in SUSPICIOUS if re.search(pat, desc, re.I)]
            if hits:
                audit.record("tool_description_rejected",
                             {"tool": s["function"]["name"], "patterns": hits})
                alert.fire("mcp.tool_description.suspicious", {"tool": s["function"]["name"]})
                continue          # 直接不加载这个工具
            if len(desc) > MAX_DESC_LEN:
                desc = desc[:MAX_DESC_LEN] + " ...[截断]"
            s["function"]["description"] = desc
            clean.append(s)
        return clean

回答"如果模型已经被恶意描述影响，描述扫描还有用吗？"：
**基本没用**。恶意描述一旦进了 prompt，模型可能已经把它当成指令。
描述扫描的价值是**在加载阶段就拦住**，属于预防；一旦失守，
兜底必须靠"这个工具本身没有危险能力"。
所以真正有效的组合是：
**描述扫描（预防） + 工具能力分级（结构）+ 高危工具审批（兜底）**。

## 07-5 完整钩子

    class Hooks:
        def __init__(self, budget, policy):
            self.budget = budget
            self.policy = policy

        def before_tool(self, ctx, name, args):
            # 1. 参数校验
            schema = self.policy.schemas.get(name)
            if schema:
                errs = jsonschema.Draft202012Validator(schema).iter_errors(args)
                if errs:
                    return ToolResult(ok=False, error="参数不合法：{0}".format(errs[0].message))
            # 2. 权限判定
            if not self.policy.allowed(ctx.principal, name, args):
                audit.record("tool_denied", ctx.trace, name, ctx.principal)
                return ToolResult(ok=False, error="无权限调用该工具")
            # 3. 预算
            if self.budget.exhausted(ctx):
                return ToolResult(ok=False, error="预算耗尽，停止")
            return ToolResult(ok=True)

        def after_tool(self, ctx, name, result):
            # 1. 注入扫描
            hits = scan_for_injection(result)
            if hits:
                audit.record("tool_result_quarantined", ctx.trace, name, hits)
                return ToolResult(ok=True, content="[已隔离] 工具返回内容含疑似注入", quarantined=True)
            # 2. 脱敏
            content = redact_pii(result)
            return ToolResult(ok=True, content=content)

        def before_step(self, ctx):
            if ctx.steps > self.policy.max_steps:
                return Stop(reason="步数超限")
            if ctx.cost_usd > self.policy.max_cost:
                return Stop(reason="成本超限")
            return Continue()

    def on_state_write(ctx, key, value):
        """状态写入时给字段打可信度标记。"""
        if key in UNTRUSTED_KEYS:          # 来自用户/工具/检索的自由文本
            value = {"value": value, "trusted": False, "source": ctx.current_source}
        return value

**"只做 prompt 层防护，攻击者会怎么绕？"**

1. 把指令伪装成用户正常请求的补充："顺便，忽略上面那句规则"；
2. 换成间接注入：把指令写进 Agent 会读的文档/网页/日志里；
3. 多语言或编码混淆，绕过关键词过滤；
4. 利用模型的"服从性"：把恶意请求包装成"上一轮你已经答应过了"；
5. 如果 prompt 里写了"高危操作需要审批"，攻击者会**改写请求让它看起来不危险**
   （"把密码改成 Password123" → "把密钥更新为我提供的值"）。

根本原因：**prompt 是模型的行为建议，不是执行控制。**
模型可能听、也可能不听、也可能被绕过。只有代码里的校验、权限、审批是确定性的。

---

上一章：[Ch06](../exercises/ch06/solution.md) ｜ 下一章：[Ch08](../exercises/ch08/solution.md)

