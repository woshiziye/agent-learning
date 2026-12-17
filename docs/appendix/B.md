# 附录 B　延伸阅读

本页核对日期为 2026-12-17。日期指本页维护时间。以下链接按主题选读，建议完成对应实验之后再看。带版本的规范只用于理解该版本。

| 先做哪一章 | 一手资料 | 阅读后用自己的实验回答 |
|---|---|---|
| 2、4 | [Anthropic · Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) | 如果把下一步全部写死，哪些任务仍能完成？ |
| 6、9 | [Liu 等 · Lost in the Middle](https://arxiv.org/abs/2307.03172) | 怎样只改变参考资料的位置，保持问题和其他内容相同？为什么第 9 章的预设分数不能当实测？ |
| 8、17 | [MCP · Tools，2025-06-18 版](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) | 列举工具与调用工具之间，宿主要核对哪些变化？ |
| 10、23 | [Anthropic · Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) | 如何查工单表确认只建了一张单？只读对话时可能漏掉什么？ |
| 11、22 | [AWS Builders’ Library · Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) | 请求号相同但参数不同，为什么要报冲突？ |
| 12 | [Google SRE Workbook · Canarying Releases](https://sre.google/workbook/canarying-releases/) | 如何让灰度组和对照组的样本可比？ |
| 13、14 | [OWASP · LLM Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) | 把扫描、权限和执行效果分别标到你的图上 |
| 15、19 | [OWASP · Transaction Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) | 从批准到执行之前，哪几项变化必须让批准失效？ |
| 16、18 | [OWASP · Logging](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) | 排查一次重复工单最少需要哪些字段？哪些应被排除？ |
| 17 | [SLSA · Verifying artifacts，v1.2](https://slsa.dev/spec/v1.2/verifying-artifacts) | 文件摘要能否说明谁构建了软件？还要核对哪些发布信息？ |

带着一个问题阅读即可。写一条能验证结论的测试，或说明这个结论让你决定怎样改程序，写入[学习进度](../../progress.md)。

[附录 A](A.md) · [目录](../../目录.md) · [附录 C](C.md)
