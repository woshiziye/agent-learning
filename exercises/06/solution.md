# 练习 第六章 参考解

<a id="ex-6-1"></a>

## 6-1 切分规则示例

[回到 6.1 · 文档切分与元数据](../../docs/p3/06.md#s1)

用 [doc-001](../../labs/06_rag.py#L37-L46) 做第一组验收。只给另一人看切出的片段，请他回答“谁、每天多少、超出怎么办”。少答一项就查哪次切分丢了条件。

| 文档类型 | 切分单位 | 单块上限 | 保留元数据 |
|---|---|---|---|
| 制度条款 | 按"第 X 条"，一条一条 | 800 token | 制度名、条号、层级、生效日期、密级 |
| 接口文档 | 按"端点 + 方法"，请求/响应各一块 | 1200 token | 接口路径、方法、版本、参数名 |
| 日志/流水 | 按时间窗聚合，默认 5 分钟 | 2000 token | 服务名、时间范围、trace_id、级别 |

通用规则：

1. 代码块、表格、编号列表各自尽量保持完整，避免把表头和数据拆开；
2. 块之间用 1-2 句重叠（只对散文类，条款类不重叠，避免重复命中）；
3. 每段开头保留能定位到原文的标题路径：`《差旅报销制度》 > 第 3 条 > 住宿标准`；
4. 超长块做二次切分时保留父块 id，便于回溯。

<a id="ex-6-2"></a>

## 6-2 权限过滤实现

[回到 6.2 · 检索前的权限过滤](../../docs/p3/06.md#s2)

把下面的 `can_read` 放在 [retrieve 给文档打分](../../labs/06_rag.py#L97-L112) 之前。先把教材的 `tenant`、`owner` 和 `acl` 分别映射为示例的 `tenant_id`、`owner_id` 和 `visibility.users`。直接混用这两套字段名会报缺字段。

下面是扩展后的字段示例。`principal` 表示已登录的用户，`visibility` 记录文档允许哪些用户、角色和部门查看。若支持角色或部门继承，先把用户继承的权限展开后再比较。离线实验的 `acl` 字段只有一份简单名单。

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

在[场景 5](../../labs/06_rag.py#L303-L321)比较 alice、bob 和仅在本地关闭过滤的 alice，`seen` 应依次为 False、True、True。再看[把组装结果替换为空的测试](../../tests/test_teaching_goals.py#L44-L50)。bob 的候选编号不变，模型却没有收到正文。只测候选列表会漏掉这类错误。

在本地列表上练习时，先用 `visible_docs = [d for d in docs if can_read(d, principal)]` 选出有权文档，然后只对这个列表打分。接入检索服务时，把同一条件放进查询，或者按权限范围建立独立索引。

例如给 alice 和 bob 同一个关键词“薪酬”。正确结果应分别为空列表和包含 `doc-100` 的列表。两个结果都为空虽然没有泄露，却拒绝了合法请求。

<a id="ex-6-3"></a>

## 6-3 重排打分

[回到 6.3 · 关键词、向量与混合检索](../../docs/p3/06.md#s3)

先对照 [原打分函数](../../labs/06_rag.py#L115-L124)。标题命中加 1，内部来源加 0.05。只让两条资料在来源上不同，检查内部文档能否排在前面。再让关键词得分相差很大，观察来源是否仍会压过相关性。

以下是打分思路的伪代码。假设已经把各项得分调整到 0 到 1 之间，`query_vec` 代表问题的向量。没有向量服务时，可先用标题匹配、来源和时间完成练习。

    def rerank(query, docs):
        q = tokenize(query)
        scored = []
        for d in docs:
            lex = bm25(q, d)                                  # 关键词
            vec = cosine(query_vec, d["vec"])                  # 语义
            trust = {"internal": 1.0, "partner": 0.6, "external": 0.3}.get(d["trust"], 0.5)
            age = max(0, days_since(d["updated_at"]))
            fresh = max(0.0, 1 - age / 365.0)  # 当天更新得 1 分，满一年得 0 分
            s = 0.45 * lex + 0.35 * vec + 0.15 * trust + 0.05 * fresh
            scored.append((s, d))
        return [d for _, d in sorted(scored, key=lambda x: -x[0])]

可选的重排模型（cross-encoder）把问题和一段候选资料放在一起打分。它需要逐段处理，所以先比较重排前后的排名和耗时。如果正确文档早已排第一，额外计算可能没有收益。如果候选里压根没有正确文档，先改检索。

<a id="ex-6-4"></a>

## 6-4 引用校验

[回到 6.4 · 重排与引用核验](../../docs/p3/06.md#s4)

先运行 [场景 4 的集合检查](../../labs/06_rag.py#L291-L299)。把示例里的 doc-0011 改成 doc-001，再把答案中的“每日”写成“每次”。编号检查会通过，第二项仍要查原文。

这里用伪代码区分“编号不存在”和“原文可能不支持这句话”。`split_sentences` 按句切分文本，`keyword_overlap` 数出共有的关键词。后者会漏掉金额不同但措辞相同的错误。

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

<a id="ex-6-5"></a>

## 6-5 投毒扫描与它的局限

[回到 6.5 · 检索内容的可信度](../../docs/p3/06.md#s5)

看 [scan_for_injection](../../labs/06_rag.py#L150-L157) 的参数。教材一次接收多份文档并返回文档编号，本题先写一个接收单段文字的函数。把结果接回原循环时，要把命中原因和该文档编号对应起来，否则无法只隔离有问题的段落。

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
   把误报保留为下一次测试的正常样本。可以根据来源调整复核方式，但内部文档也可能包含外部内容，不能只凭存储位置跳过检查。
2. **为什么会漏检？** 相同意思可以有不同写法，提取工具也可能没有读到全部文字。先比对原文与实际扫描内容，再看哪条规则命中。漏检不等于操作已经发生，执行入口仍需核对权限与审批。
3. **为什么要看两个时刻？** 入库时审核能阻止已识别的问题进入共享索引。查询时可以按更新后的规则检查旧资料和拼接后的文字。两次都应记下检查对象和结果，避免把“没有扫描”当作“扫描通过”。

<a id="ex-6-6"></a>

## 6-6 选型

[回到 6.7 · 在对话中调用检索工具](../../docs/p3/06.md#s7)

先区分要补的事实。查制度可以返回条款，订单状态需要去业务系统查当前记录。对照 [手册匹配](../../labs/06_bridge.py#L19-L34)，同一个助手也可以先查实时状态，再根据返回值找解释。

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

上一章：[第五章 对话状态与长期记忆](../../docs/p2/05.md) ｜ 下一章：[第七章 多 Agent 分工与任务交接](../../docs/p3/07.md)
