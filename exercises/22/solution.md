# 第二十二章 项目 C：受限运维工单 Agent · 参考解

## 22-1 加一个冲突回归

在 `test_write` 的成功分支后补上：

    other = replace(SAMPLE, ref="A8")
    self.assertEqual(d.submit(other, 12)[0], "conflict")
    self.assertEqual(d.submit(replace(other, key="R2"), 13)[0], "pending")
    self.assertEqual(d.tickets[("lin", "R1")][0], SAMPLE)
    self.assertEqual(len(d.tickets), 1)

## 22-2 设计并发保护

对（租户、申请人、业务键）建唯一约束，保存规范化参数、状态和下游票号。在同一事务中写入本地工单和去重记录。冲突时比较原参数，相同则返回已保存的结果或等待，不同则拒绝。若下游是独立服务，单个本地事务不够，还要下游去重或可核对的交付流程。

## 22-3 安全延伸

可以回复“这次建单的结果还未确认，已停止自动重试，请按申请记录人工核对。”保留受控请求号和时间，不能把超时解释成确定失败，也不能编造票号。

[回到正文](../../docs/p6/22.md) · [自检](checklist.md)
