# 第二十二章 项目 C：受限运维工单 Agent · 参考解

<a id="ex-22-1"></a>

## 22-1 同一个请求号换了告警，原工单会被覆盖吗

在 `test_write` 的成功分支后补上：

    other = replace(SAMPLE, ref="A8")
    self.assertEqual(d.submit(other, 12)[0], "conflict")
    self.assertEqual(d.submit(replace(other, key="R2"), 13)[0], "pending")
    self.assertEqual(d.tickets[("lin", "R1")][0], SAMPLE)
    self.assertEqual(len(d.tickets), 1)

<a id="ex-22-2"></a>

## 22-2 两个进程同时提交，怎样避免重复建单

对（租户、申请人、业务请求号）建唯一约束，保存规范化参数、状态和工单系统返回的工单号。在同一事务中写入本地工单和去重记录。冲突时比较原参数，相同则返回已保存的结果或等待，不同则拒绝。若下游是独立服务，单个本地事务不够，还需要工单系统按请求号去重，或提供查询接口核对是否已经建单。

<a id="ex-22-3"></a>

## 22-3 无法核实是否建单时，怎样回复用户

可以回复“这次建单的结果还未确认，已停止自动重试，请按申请记录人工核对。”在有访问限制的日志里保留请求号和时间，不能把超时解释成确定失败，也不能编造工单号。

[回到正文](../../docs/p6/22.md) · [自检](checklist.md)
