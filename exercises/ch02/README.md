# 练习 Ch02 —— 工具调用的底层机制

配套实验：`labs/ch02_tool_calling.py`、`labs/mock/tools.py`

## 练习 02-1：写一个能被模型用对的工具

**任务**：给 `get_weather` 增加 `unit` 参数（`c` / `f`），并重写它的描述。

**要求**：

- 描述里写清"何时用"和"**何时不用**"；
- 描述里写清每个参数的格式与取值范围；
- 代码里做校验：`unit` 非法时返回错误字符串；
- JSON Schema 里把 `unit` 标成 enum。

**验收**：用 `MockLLM` 脚本模拟"模型第一次传了 `unit='C'`（大写）"，观察工具是否拒绝、
错误是否回灌、模型改对后是否成功。

## 练习 02-2：工具描述互评

**任务**：为下面 5 个工具各写一段描述，然后和同伴/对照表互评，打分维度：

1. 模型能不能只靠描述选对工具；
2. 会不会和别的工具混淆；
3. 参数是否无歧义。

    search_kb(query)        内部知识库检索
    search_web(query)       联网搜索
    read_file(path)         读工作区文件
    write_file(path, text)  写工作区文件
    create_ticket(title)    建工单

**要点**：`search_kb` 和 `search_web` 的描述必须互相"划清界限"，否则模型会选错。

## 练习 02-3：按权限等级装配工具

**任务**：实现一个 `build_registry(profile)`，profile 取值 `readonly` / `operator` / `admin`，
分别给不同工具集，并写一张表说明每个 profile 下哪些动作需要人工审批。

**要点**：粒度按**权限等级**切，不按对象切；高危工具即使在 admin 下也建议保留审批。

