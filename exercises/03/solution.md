# 练习 第三章 参考解

<a id="ex-3-1"></a>

## 3-1 用大写 C 验证工具是否真的检查参数

[回到 3.2 · 参数校验与错误反馈](../../docs/p2/03.md#s2)

在 [工具说明](../../labs/mock/tools.py#L150-L158) 里，`enum` 列出支持的小写单位。在 [get_weather](../../labs/mock/tools.py#L59-L79) 里，`if unit not in ("c", "f")` 才实际拒绝非法值。改说明不会自动改变函数行为。

先运行 `python3 labs/03_tool_calling.py`，对照[场景 4](../../labs/03_tool_calling.py#L103-L117)里的 u1 和 u2。确认错误进入第二轮输入后，再用自己的函数做同样的验证。

可以把下面的检查保存为 `labs/check_03_example.py`，在项目根目录执行 `python3 labs/check_03_example.py`。先检查教材函数。要检查自己的实现，把 `get_weather` 改为从 `my_03` 导入，并换上自己的工具说明。

    import json
    from loop import run_agent
    from mock.llm import MockLLM
    from mock.tools import ToolRegistry, get_weather

    reg = ToolRegistry({"get_weather": get_weather})
    assert reg.specs()[0]["function"]["parameters"]["properties"]["unit"]["enum"] == ["c", "f"]
    model = MockLLM(script=[
        {"tool_calls": [{"id": unit, "name": "get_weather",
                         "arguments": {"city": "上海", "unit": unit}}]}
        for unit in ("C", "c")
    ])
    _, history = run_agent("上海天气", model, reg)
    receipts = [m for m in history if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in receipts] == ["C", "c"]
    assert "错误" in receipts[0]["content"]
    assert model.history[1][-1] == receipts[0]
    assert json.loads(receipts[1]["content"])["temp"] == 26

这里特意用单位当作请求编号，便于看清配对。第二次改成小写是脚本安排好的。`model.history[1]` 能证明上一条错误交给了模型，不能证明模型自己想出了修正办法。

如果你的实现定义了 `schemas` 字典，构造时显式传 `ToolRegistry({"get_weather": get_weather}, schemas=schemas)`。否则注册表默认读教材的说明，测不到你改过的内容。

<a id="ex-3-2"></a>

## 3-2 描述互评要点

[回到 3.3 · 工具描述与选择](../../docs/p2/03.md#s3)

先读 [specs 生成说明的地方](../../labs/mock/tools.py#L196-L209)。同伴只能看到名称、描述和参数，不能看实现。请他分别指出哪些字让他选中一个工具，哪些字让他排除另一个工具。若他需要读源码才能作出选择，回到说明里补上缺失的区别。

- `search_kb`："仅检索**公司内部**知识库（制度、手册、FAQ）。不用于联网搜索或业务数据查询。"
- `search_web`："检索**公开互联网**。不用于内部文档（内部文档请用 search_kb）。"
- `read_file` / `write_file`：一个是只读一个是写，必须在描述里点明"只读/会修改文件"，
  并说明"不用于工作区外的路径"。
- `create_ticket`：说明"不用于关闭工单、修改已有工单"。

把“公司住宿标准”和“明天的公开天气预报”分别交给同伴选择。若两个描述都只写“搜索”，就没有充分依据排除其中一个。再给出内部、公开两种适用范围，检查能否据此选出不同工具。

<a id="ex-3-3"></a>

## 3-3 权限分级参考

[回到 3.4 · 只读与写入的重试](../../docs/p2/03.md#s4)

先分清角色可以申请的范围和程序可以直接执行的范围。这里给出一套课堂策略。只读角色没有写入资格，找人批准也不能代替角色授权。

| 角色 | 可直接交给注册表 | 需要另走审批通道 |
|---|---|---|
| readonly | 已授权范围内的查询 | 无，写请求直接拒绝 |
| operator | 已授权范围内的查询 | 普通建单 |
| admin | 已授权范围内的查询 | 建单、批量变更和高风险操作 |

[原来的 build_registry](../../labs/mock/tools.py#L227-L246) 只根据开关注册函数，里面没有审批流程。用下列适配函数练习分开这两类操作。此处只返回可申请的操作名，审批后的执行要在第十五章另行核对。

    from mock.tools import build_registry as make_tools

    def build_registry(profile):
        needs_approval = {"readonly": (), "operator": ("create_ticket",),
                          "admin": ("create_ticket", "bulk_change")}
        if profile not in needs_approval:
            raise ValueError("未知角色")
        direct = make_tools(readonly=True, write=False, dangerous=False)
        return direct, needs_approval[profile]

    direct, requests = build_registry("operator")
    assert "create_ticket" in requests
    assert direct.call("create_ticket", {"title": "示例"}).startswith("错误")

只列出可申请的名字不会执行写入。真正接入查询时，还要像[第六章的检索](../../labs/06_rag.py#L97-L109)一样对文档范围作检查。

再比较一个反例。把所有工具直接注册进去，事后只在界面上隐藏写操作，调用入口仍然有能力找到并执行它。
