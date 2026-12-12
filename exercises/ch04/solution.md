# 练习 Ch04 参考解

## 04-1 摘要压缩

    def _summarize(self, tool_msgs):
        """把若干条工具结果压成三要素摘要。"""
        done = []
        concl = []
        for m in tool_msgs:
            body = m["content"][:60]
            done.append(body)
            concl.append(body)
        return ("已做过：{0}\n结论：{1}\n未做：还需确认后续步骤是否必要"
                .format("；".join(done), "；".join(concl)))

    def _maybe_compress(self):
        total = self.total_chars()
        if total <= self.max_chars:
            return
        tool_msgs = [m for m in self.messages if m.get("role") == "tool"]
        if not tool_msgs:
            # 没有工具结果可压，就丢弃最旧的历史消息
            old = next((m for m in self.messages if m.get("role") in ("user", "assistant")), None)
            if old is not None:
                self.messages.remove(old)
            return
        head = tool_msgs[: max(1, len(tool_msgs) // 2)]
        summary = self._summarize(head)
        first = head[0]
        first["content"] = "[摘要] " + summary
        for m in head[1:]:
            self.messages.remove(m)

要点：压缩后**上下文长度必须真的下降**，否则只是把内容换个地方存。
断言：`budget.total_chars() < 压缩前`。

## 04-2 记忆写入过滤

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
        self.items.append({...})
        return True

要点：过滤要**在写入时**做，不是读取时做 —— 因为一旦入库，它就已经在磁盘上了。

## 04-3 记忆 schema 参考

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

