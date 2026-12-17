# 练习 第五章 参考解

<a id="ex-5-1"></a>

## 5-1 摘要压缩

不要移除单条回执，否则一条包含多个请求的 assistant 消息会缺少配对。用已核对的任务状态生成简短摘要。下面的 facts 只适用于本章场景 1，真实使用时从本次回执中提取事实并记录来源。

    def _maybe_compress(self):
        facts = {"c1": "已查天气，上海多云26°C，未查预报",
                 "c2": "已查制度，住宿上限600元，未核对例外"}
        for m in self.messages:
            if self.total_chars() <= self.max_chars:
                return
            if m.get("role") != "tool":
                continue
            key = m["tool_call_id"]
            short = facts.get(key)
            if short and len(short) < len(m["content"]):
                m["content"] = short
                self.compressed.append(key)
        if self.total_chars() > self.max_chars:
            raise ValueError("无法在保留配对和证据的前提下压缩到目标")

核对三件事：长度降到预算内，调用编号集合不变，摘要没有编造已完成的动作。

<a id="ex-5-2"></a>

## 5-2 记忆写入过滤

    import re

    PII_PATTERNS = [
        re.compile(r"1[3-9]\d{9}"),                 # 手机号
        re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),     # 邮箱
        re.compile(r"\d{17}[\dXx]"),                # 身份证
    ]

    def contains_pii(text):
        return any(p.search(text) for p in PII_PATTERNS)

    def write(self, kind, content, source="agent", trusted=True):
        if kind == "reasoning":        # 中间推理不入库
            return False
        if contains_pii(content):     # 敏感数据不入库（或脱敏后再入）
            return False
        if source in ("web", "user_input"):
            trusted = False
        self.items.append(dict(kind=kind, content=content, source=source, trusted=trusted))
        return True

要点：过滤要**在写入时**做，不是读取时做 —— 因为一旦入库，它就已经在磁盘上了。

<a id="ex-5-3"></a>

## 5-3 记忆 schema 参考

    CREATE TABLE memories (
      id           TEXT PRIMARY KEY,
      kind         TEXT NOT NULL,          -- fact / preference / episode / reasoning
      content      TEXT NOT NULL,
      source       TEXT NOT NULL,          -- agent / web / user_input / tool:xxx
      trusted      INTEGER NOT NULL,       -- 0/1，决定能否影响高危动作
      tenant_id    TEXT NOT NULL,
      user_id      TEXT NOT NULL,
      scope        TEXT NOT NULL,          -- session / user / tenant / global
      sensitivity  TEXT NOT NULL,          -- public / internal / secret
      created_at   TIMESTAMP NOT NULL,
      ttl          TIMESTAMP               -- 到期自动删除
    );

还要有：

- **"被遗忘"接口**：`DELETE FROM memories WHERE user_id=? AND ...`，
  以及"哪些记忆包含这段内容"的反向查询（删除请求本身可能只给出"关于我的某次对话"）；
- **审计**：谁在什么时候写了/读了哪条记忆；
- **只读降级**：`trusted=0` 的记忆可以被检索，但**不能进入高危动作的决策依据**。
