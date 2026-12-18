# 第十七章 工具来源与版本验证 · 参考解

<a id="ex-17-1"></a>

## 17-1 交换字段的顺序会影响校验吗

[回到 17.2 · 清单规范化与校验](../../docs/p5/17.md#s2)

对照 [17_supply.py](../../labs/17_supply.py#L4-L13) 与 [pack](../../labs/desk/catalog.py#L10-L16)。先比较生成的字节再看摘要。这样能定位差异产生在序列化阶段，避免把两种换序混在一起。

先从[脚本](../../labs/17_supply.py#L4-L13)复制原版清单的处理方式，在 `labs/17_supply.py` 的副本中增加下面三行。

    assert pack(dict(reversed(list(RELEASE.items())))) == pack(RELEASE)
    swapped = dict(RELEASE, fields=list(reversed(RELEASE["fields"])))
    assert pack(swapped) != pack(RELEASE)
    both = dict(reversed(list(RELEASE.items())))
    both["fields"] = list(reversed(RELEASE["fields"]))
    assert not verified(pack(both))

数组换序后，第一处差异在字段列表的第一项，原来以 ref 开始，现在以 priority 开始。字典键会重新排序，数组仍是反序，所以两种变化放在一起时校验也不会通过。课堂约定将该变化也送审。如果某个列表明确允许任意顺序，可以约定先排序再计算摘要。不要随意给所有列表排序，执行步骤的先后顺序有时会改变结果。

<a id="ex-17-2"></a>

## 17-2 怎样审核并启用合法的新版本

[回到 17.3 · 版本升级与重新审核](../../docs/p5/17.md#s3)

对照 [PIN 和候选包](../../labs/desk/catalog.py#L19-L24)，先保留原来获批的版本。用旧基准拒绝新包恰好说明发现了变化。是否接受新版本，需要回到独立的审核流程。

保留旧清单与摘要，查变更负责人、发布来源和实际新增权限。在隔离环境重跑正常任务、跨组拒绝与异常回执。评审后更新受控基准，记录版本、审核者和结果。分批切换，失败恢复旧版本。不要把未知候选的摘要直接写成基准。

[回到正文](../../docs/p5/17.md) · [自检](checklist.md)
