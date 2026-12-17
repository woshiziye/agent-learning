# 练习 第三章 参考解

<a id="ex-3-1"></a>

## 3-1

    def get_weather(city: str, unit: str = "c") -> str:
        """查询指定城市的实时天气。

        用于回答"今天天气怎么样""帮我看看某城市气温"这类问题。
        不用于：历史气候数据、多日预报、空气质量、天气之外的任何查询。
        参数：
          city: 城市名，支持 上海 / 北京 / 深圳 / 杭州
          unit: 温度单位，c=摄氏度，f=华氏度，默认 c
        返回：JSON，含 city / temp / unit / sky / wind
        """
        if unit not in ("c", "f"):
            return "错误：unit 只能是 c 或 f。"
        ...

    SCHEMAS["get_weather"]["properties"]["unit"] = {"type": "string", "enum": ["c", "f"]}

注意：大写 `"C"` 会被拒。这不是 bug —— 白名单要严格。
但错误信息要足够有用（"unit 只能是 c 或 f"），模型才可能自己改对。

<a id="ex-3-2"></a>

## 3-2 描述互评要点

- `search_kb`："仅检索**公司内部**知识库（制度、手册、FAQ）。不用于联网搜索或业务数据查询。"
- `search_web`："检索**公开互联网**。不用于内部文档（内部文档请用 search_kb）。"
- `read_file` / `write_file`：一个是只读一个是写，必须在描述里点明"只读/会修改文件"，
  并说明"不用于工作区外的路径"。
- `create_ticket`：说明"不用于关闭工单、修改已有工单"。

评分里最常见的问题：**两个搜索工具描述高度相似**，模型随机选。

<a id="ex-3-3"></a>

## 3-3 权限分级参考

    只读：search_kb, search_web, read_file
    可写：+ write_file, create_ticket, update_ticket
    高危：+ delete_file, send_email, exec_command, rotate_credentials

| profile | 自动执行 | 需要人工审批 |
|---|---|---|
| readonly | 全部只读工具 | 全部 |
| operator | 只读工具 | 所有写操作、高危操作 |
| admin | 只读 + 部分写 | 高危操作、批量操作、跨租户操作 |

关键结论：**权限分级不消除高危审批，它只是让"只读"这类低风险路径能全自动跑完。**
