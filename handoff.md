# 会话交接 · 当前处于第一阶段试学

**继续第一阶段试学，按具体疑问局部修订。** 已处理第一章运行记录把教学计数看成必经步骤的困惑。修订覆盖[全书实验入口](labs/运行记录.md)，[复核记录](reader/REVIEW.md)列出关掉显示和改变程序行为的对照。三次可选试学的完成情况仍未知。优先解决读者当下的问题，不必重新做一轮全书审查。

## 新会话从这里开始

可直接把下面这段发给新会话。

> 请先读仓库根目录的 AGENTS.md、context.md 和 handoff.md。我们先按现有版本试学。遇到疑问，结合我正在看的小节、实验代码和实际输出解释原因。先解决当前问题，再根据反馈判断是否需要改课。

如果读者已经给出了小节、原句、截图或运行结果，直接定位并解释。只在继续学习确实需要时，再确认上次停在哪里。

| 学习节点 | 现在可以做什么 | 要观察什么 |
|---|---|---|
| [1.3](docs/p1/01.md#s3) 之后 | [余票查询](docs/p1/trial.md#tickets)，约 2 分钟 | 能否自己设计一次对照，区分预填答案和使用工具结果 |
| [2.2](docs/p2/02.md#s2) 之后 | [给第二轮补一行代码](docs/p1/trial.md#messages)，约 5 分钟 | 能否解释为什么终端有结果，下一轮却读不到，并通过改动验证 |
| 第二次试学后隔一两天 | [包裹查询](docs/p1/trial.md#parcel)，约 2 分钟 | 换一个场景，能否指出记录证明了什么、还缺什么 |

前两个入口在[线上课程](https://woshiziye.github.io/agent-learning/)对应小节末尾，纯正文和交互学习都可打开。“学习记录”可直接进入全部三次。标记第二次完成后，从设备的下一个自然日起显示站内提醒。第三次可以提前打开。手机上的补代码操作是固定示例模拟，原始 Python 可在电脑上运行。

进度按设备和浏览器保存在本地。试学只记录完成时间，不保存选择，不计入已读或练习数。新会话无法通过 Git 仓库读取手机进度。[progress.md](progress.md) 是可选模板。

## 如何处理下一条反馈

- **问“这句话是什么意思”**　先用本节输入和运行顺序解释。判断是否缺条件、用词含混或混淆了用户需求与程序行为。读者提问本身不代表要求改课。
- **看懂了但写不出来**　先区分 Python 语法、消息传递和独立实现的难度。可以只补一个局部示例，再让读者试原练习。阶段 1 仍要能完成[练习 2-1](docs/p2/02.md#s2)，解释[工具报错后下一轮收到了什么](docs/p2/03.md#s2)。
- **隔几天换场景仍能解释**　按[学习地图](学习地图.md)继续。如果反复卡在同一步，记录具体输入、预期、实际结果和缺失的知识，再决定局部修正还是检查其他章节。

读者不需要先诊断教学设计。由维护者结合反馈、[历史版本与教学目标](reader/REVIEW.md)和实验结果判断原因。尚待观察的是从读懂到动手的跨度、隔日迁移效果和实体手机体验。

如果要沿用这次的例子，先看 [1.2](docs/p1/01.md#s2) 去掉②和⑤后还有没有④，再看 [2.4](docs/p2/02.md#s4) 只删统计和提高轮数上限的区别。读者能否独立区分这两种改动，尚未得到反馈。

## 已交付的版本

以下是最近一次课程发布的快照。后续维护文档提交可以让 PR 分支领先于已发布的课程源码。

| 项目 | 可核对的记录 |
|---|---|
| 仓库与评审 | [PR #2](https://github.com/woshiziye/agent-learning/pull/2) 已合并至主线 `aaf0698`。本次[源码分支](https://github.com/woshiziye/agent-learning/compare/main...docs/explain-experiment-output)已推送，尚未创建 PR。创建命令需要单独审批，当前会话无法发起该审批。 |
| 课程源码 | [`13db7f5`](https://github.com/woshiziye/agent-learning/commit/13db7f538acd75d9ed1730fe93d64cb1311ea166) 区分程序执行和教学观察，保留原随堂题、练习和三次试学 |
| GitHub Pages | [`gh-pages@2b1481d`](https://github.com/woshiziye/agent-learning/commit/2b1481dff6ddd5b52f6689630bf29f472864e9b6) 由上述源码生成。[正式网址](https://woshiziye.github.io/agent-learning/) 返回 HTTP 200，下载文件经 `cmp` 比较与发布文件和本地构建一致。 |
| 规模 | 7 个学习阶段、23 章、102 节、75 道动手练习、51 份运行记录，另有 3 次可选试学 |
| 上次验证 | 5 项循环、35 项课程、16 项阅读器测试通过。102 道随堂题的答题标识未变。用线上文件在 320、375、1000 像素的模拟布局中逐一核对了两处入口的 51 份记录和说明。阅读模式、续读、试学和提醒测试通过，尚未做实体手机验收。 |

## 需要修改仓库时

本轮剩余的是源码评审。先确认是否已有对应 PR。若分支尚未合并且没有 PR，在可审批的环境中用 `gh pr create -R woshiziye/agent-learning --base main --head docs/explain-experiment-output` 创建，附上[教学核对结果](reader/REVIEW.md)和上表中的验证信息。单独补交这份交接说明无需再次发布网页。

先核对最新状态。下面的命令在仓库根目录执行，均不修改工作区文件。

```sh
git status --short --branch
git fetch origin
gh pr view docs/explain-experiment-output -R woshiziye/agent-learning --json state,baseRefName,headRefName,headRefOid,url
git log -1 origin/gh-pages --format='%H %B'
```

如果当前会话无法使用 `gh pr view`，可用下面的命令核对远端提交。引用相同只能确认提交对应关系，不能单独证明 PR 仍开放。

```sh
git ls-remote origin refs/heads/main refs/heads/docs/explain-experiment-output refs/heads/gh-pages
```

- 继续开放的 PR 时，推送到它的源分支。若已合并，按 [AGENTS.md](AGENTS.md) 从最新 `origin/main` 建新分支。使用命令行，不操作浏览器提交或合并，不直接推送 `main`，保留 PR 供仓库所有者审阅。
- 课程或阅读器有改动时，按[阅读器说明](reader/README.md)测试，从已推送的源码构建，在独立发布目录更新 `gh-pages` 并回读线上文件。仅改本交接文档或项目背景时，核对在线版本即可。
- 后续若学习安排、发布版本或待验证事项有变化，更新本页对应段落。长期设计取舍保留在 [context.md](context.md)，逐章复核结论保留在 [reader/REVIEW.md](reader/REVIEW.md)。
