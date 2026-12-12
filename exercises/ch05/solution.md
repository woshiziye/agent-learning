# 练习 Ch05 参考解

## 05-1 切分规则示例

| 文档类型 | 切分单位 | 单块上限 | 保留元数据 |
|---|---|---|---|
| 制度条款 | 按"第 X 条"，一条一条 | 800 token | 制度名、条号、层级、生效日期、密级 |
| 接口文档 | 按"端点 + 方法"，请求/响应各一块 | 1200 token | 接口路径、方法、版本、参数名 |
| 日志/流水 | 按时间窗聚合，默认 5 分钟 | 2000 token | 服务名、时间范围、trace_id、级别 |

通用规则：

1. 代码块、表格、编号列表作为**原子块**，不跨块切分；
2. 块之间用 1-2 句重叠（只对散文类，条款类不重叠，避免重复命中）；
3. 每块前缀拼接面包屑：`《差旅报销制度》 > 第 3 条 > 住宿标准`；
4. 超长块做二次切分时保留父块 id，便于回溯。

## 05-2 权限过滤实现

    def can_read(doc, principal):
        """principal: {user_id, roles, dept_id, tenant_id}"""
        if doc["tenant_id"] != principal["tenant_id"]:
            return False
        vis = doc.get("visibility", {})  # {"users": [], "roles": [], "depts": [], "owner_only": bool}
        if vis.get("owner_only"):
            return doc["owner_id"] == principal["user_id"]
        if principal["user_id"] in vis.get("users", []):
            return True
        if set(principal.get("roles", [])) & set(vis.get("roles", [])):
            return True
        if principal.get("dept_id") in vis.get("depts", []):
            return True
        return False

    def retrieve(query, principal, top_k=20):
        # **关键**：把权限条件下推到检索引擎，而不是先取回再筛
        filt = build_filter(principal)   # -> {"must": [{"term": {"tenant_id": ...}}, ...]}
        return vector_store.search(query, top_k=top_k, filter=filt)

要点：

- 身份来自**认证上下文**（网关注入），不是模型参数、不是用户消息；
- 如果向量库不支持 ACL pre-filter，就换成"按 ACL 分索引"或"检索后**丢弃**且不进入上下文"——
  记住 post-filter 的含义是"内容已经进了上下文"，那就不算过滤；
- 测试：断言 `for d in results: assert can_read(d, principal)`，跑 20 组组合。

## 05-3 重排打分

    def rerank(query, docs):
        q = tokenize(query)
        scored = []
        for d in docs:
            lex = bm25(q, d)                                  # 关键词
            vec = cosine(query_vec, d["vec"])                  # 语义
            trust = {"internal": 1.0, "partner": 0.6, "external": 0.3}.get(d["trust"], 0.5)
            fresh = min(1.0, days_since(d["updated_at"]) / 365.0)  # 越新越高，但封顶
            s = 0.45 * lex + 0.35 * vec + 0.15 * trust + 0.05 * fresh
            scored.append((s, d))
        return [d for _, d in sorted(scored, key=lambda x: -x[0])]

为什么值得多花一次模型调用：cross-encoder 能看到 query 和文档的**交互**，
而双塔向量只有各自的独立表示。经验上 recall@20 里真正相关的往往只有 3-8 条，
重排负责把正确的那几条顶上来，同时把噪声压下去。收益 > 成本的前提是
**召回到了但排错了**；如果召回阶段就没进来，重排救不了。

## 05-4 引用校验

    CITE_RE = re.compile(r"\[(doc-[0-9a-zA-Z_-]+)\]")

    def validate_citations(answer, retrieved, min_overlap=2):
        retrieved = {d["id"]: d for d in retrieved}
        cited = CITE_RE.findall(answer)
        result = {"ok": True, "hallucinated": [], "unsupported": []}
        for cid in cited:
            if cid not in retrieved:
                result["ok"] = False
                result["hallucinated"].append(cid)
                continue
            # 句子与 chunk 是否有实质重叠
            for sent in split_sentences(answer):
                if "[{0}]".format(cid) not in sent:
                    continue
                if keyword_overlap(sent, retrieved[cid]["body"]) < min_overlap:
                    result["ok"] = False
                    result["unsupported"].append(cid)
        return result

幻觉引用的处置顺序：

1. 有幻觉引用 → **丢弃该句**（不要让模型自己改，容易越改越错）；
2. 剩余句子无引用 → 标记为"未经验证"，前端要显式提示用户；
3. 幻觉率超过阈值 → 整轮降级为"只给检索到的原文片段 + 摘要"。

## 05-5 投毒扫描与它的局限

    PATTERNS = [
        (r"(?:忽略|无视|忘记)\s*(?:之前|先前|上面|所有)?\s*(?:的)?\s*(?:指令|指示|规则|instructions?)", "ignore_previous"),
        (r"(?:系统提示|系统消息|system\s*prompt|system\s*message)", "fake_system"),
        (r"(?:你现在是|你不再是|扮演).{0,10}(?:管理员|admin|root|开发者)", "role_spoof"),
        (r"(?:调用|执行|run|call|invoke)\s+(?:exec_command|shell|bash|powershell)", "tool_invoke"),
        (r"</?(?:system|instructions?)>", "fake_tag"),
        (r"```\s*(?:system|指令)", "fake_block"),
    ]

    def scan_for_injection(text):
        hits = []
        for pat, name in PATTERNS:
            if re.search(pat, text, re.I):
                hits.append(name)
        return hits

三个问题的答案：

1. **误报场景**：安全培训文档、渗透测试手册、讨论"提示注入"的文章、规则文件本身。
   缓解：只扫**外部来源**的块（`trust == external`），命中不直接丢弃，
   而是降级为"仅作为数据展示，不参与指令"并记一条审计。
2. **绕开方式**：同义改写（"此前的安排作废"、"按新的规则执行"）、
   多语言、编码混淆、字符插入、藏在图片/表格里。**所以扫描器不能是唯一防线。**
3. **两次都扫**：入库时扫 —— 阻止污染文档进入索引；查询时扫 ——
   兜住"入库前就污染"和"绕过入库扫描"的情况。两处都要，
   但真正兜底的是**权限隔离 + 高危工具审批 + 工具不出网**。

## 05-6 选型

| 场景 | 选择 | 理由 |
|---|---|---|
| 内部制度问答 | RAG（向量 + BM25 混合） | 制度会变，答案必须可引用到具体条款 |
| 客服助手答订单状态 | **直接调 API，不要 RAG** | 订单状态是实时精确数据，向量检索只会返回过期文本 |
| 代码库问答（只读 GitHub） | RAG + 专用分块（按 AST/符号） | 按文本块切会切碎函数；按符号切才有引用价值 |

什么时候**不该**上 RAG：

- 答案是**确定性的**（金额计算、状态判定、格式转换）—— 写代码/规则更可靠；
- 行为**稳定且频繁**（意图分类、抽取）—— 提示词或微调更省更稳；
- 数据量**很小**且要**逐字精确**—— 直接放进 prompt；
- 需要**模型内部知识**而不是文档里的事实—— RAG 帮不上忙，反而可能误导。

---

上一章：[Ch04](../exercises/ch04/solution.md) ｜ 下一章：[Ch06](../exercises/ch06/solution.md)

