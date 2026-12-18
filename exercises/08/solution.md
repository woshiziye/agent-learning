# 练习 第八章 参考解

<a id="ex-8-1"></a>

## 8-1 选型表示例（安全告警分诊）

[回到 8.2 · 框架选型与状态合并](../../docs/p3/08.md#s2)

目标是让告警分诊在等待审批时可以暂停，服务重启后能继续处理同一申请。先用 [手写循环](../../labs/08_frameworks.py#L74-L94) 和 [图式编排](../../labs/08_frameworks.py#L145-L167) 比较代码位置，再选真实框架做同样的实验。

| 要核对什么 | 手写循环 | 图式编排 | 多角色对话 |
|---|---|---|---|
| 下一步由谁决定 | 循环中的条件 | 当前节点的输出和分支规则 | 接收方及交接条件 |
| 审批前停在哪里 | 调用函数之前 | 进入执行节点之前 | 接手方实际执行之前 |
| 重启时要恢复什么 | 消息、请求号、剩余预算 | 当前节点、共享状态、原申请 | 各方只恢复获准接收的任务记录 |
| 最该测试的失败 | 重试时写入两次 | 恢复时跳过授权复查 | 把交接正文错当成批准 |
| 迁移成本怎么估 | 统计要补的持久化和恢复逻辑 | 统计迁移的节点、状态和测试 | 统计角色、交接接口和权限测试 |

本例先比较手写循环与图式编排。若要试 LangGraph 一类框架，就拿同一份 R1 验证暂停、重启和重复提交。只有能缩短实现工作且通过同样的测试，才有理由替换原循环。当前实验没有安装框架，不能用它给具体产品的恢复性能排名。

<a id="ex-8-2"></a>

## 8-2 手写循环缺什么

[回到 8.3 · 执行分支与转人工](../../docs/p3/08.md#s3)

把 [run_tools](../../labs/08_frameworks.py#L74-L94) 走到执行前暂停，关掉进程。变量随进程消失，重新运行找不回等待中的申请。下面逐项记录还缺什么，以及谁来保存和核验。

| 能力 | 需要吗 | 怎么补 |
|---|---|---|
| 状态持久化/检查点 | 需要（长任务要能续跑、事后要能复盘） | 用 LangGraph，或自己存 JSON |
| 人工介入后恢复 | 需要（审批是这个场景的核心） | 框架的 interrupt 比自己写省事 |
| 失败重试与补偿 | 需要 | 自己写（注意幂等，第十一章） |
| 完整执行历史 | 需要（审计） | 为每个步骤记录编号和上一步的编号 |
| 并行节点 | 不太需要 | — |
| 流式输出 | 需要 | 框架自带 |

结论：**选 LangGraph**。核心诉求是审批和审计，不是"循环本身"，
这两样恰好是手写循环最费时间的部分。

<a id="ex-8-3"></a>

## 8-3 MCP 审查清单

[回到 8.4 · MCP 工具发现与授权](../../docs/p3/08.md#s4)

把清单当作接入前的问题列表。先按 [specs](../../labs/mock/tools.py#L196-L209) 找出会交给模型的字段，再按 [call](../../labs/mock/tools.py#L211-L221) 找实际执行入口。表中尚未通过验证的项目保持待核对。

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

<a id="ex-8-4"></a>

## 8-4 工具描述扫描

[回到 8.5 · 工具描述的影响](../../docs/p3/08.md#s5)

先看 [description 如何生成](../../labs/mock/tools.py#L196-L209)。下面的规则只用于离线初筛。至少加一个正常描述作为对照，记录误报；未命中不能自动放行。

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

加载前扫描工具描述，可以阻止一部分可疑文字进入模型。一旦模型已经读到这些内容，就要检查它接下来请求了什么。执行端应拒绝未授权的工具，并对需要审批的动作核对批准记录。

<a id="ex-8-5"></a>

## 8-5 在执行前后检查工具请求和结果

[回到 8.6 · 统一的工具调用检查](../../docs/p3/08.md#s6)

先在 [run_tools](../../labs/08_frameworks.py#L82-L93) 圈出 `reg.call`。在这行之前验证是否可以执行，之后验证返回内容能否继续使用。测试时分别统计被拒的请求和实际发生的调用。

下面是检查位置的示意代码。`policy` 负责判断权限，`budget` 记录可用次数和费用。请把它们换成自己程序的对应实现。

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

上一章：[第七章 多 Agent 分工与任务交接](../../docs/p3/07.md) ｜ 下一章：[第九章 模型选择与请求路由](../../docs/p3/09.md)
