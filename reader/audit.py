"""生成课程复核线索。只读教材，不运行实验，也不按字数给题目打分。"""
import argparse
import html
import re
from collections import Counter

if __package__:
    from .build import collect
else:
    from build import collect


def visible(fragment):
    text = re.sub(r"<[^>]+>", "", fragment)
    return re.sub(r"\s+", "", html.unescape(text))


def signals(unit):
    choices = [visible(x) for x in unit["choices"]]
    sizes = [len(x) for x in choices]
    key = unit["key"]
    required = re.sub(r"<details>.*?</details>", "", unit["pre"], flags=re.S)
    if sizes[key] == max(sizes) and sizes.count(max(sizes)) == 1:
        yield "正确项唯一最长"
    if sizes[key] == min(sizes) and sizes.count(min(sizes)) == 1:
        yield "正确项唯一最短"
    if len(choices[key]) >= 4 and choices[key] in visible(required):
        yield "正确项在必读正文中逐字出现"
    if len(set(choices)) < len(choices):
        yield "存在重复选项"


def review(book, section=None):
    units = [u for c in book["chapters"] for u in c["units"]]
    by_id = {u["id"]: u for u in units}
    sequence = [key for stage in book["stages"] for g in stage["groups"] for key in g["ids"]]
    if section and section not in by_id:
        raise ValueError(f"找不到小节 {section}")
    counts = Counter()
    for i, key in enumerate(sequence):
        if section and key != section:
            continue
        u = by_id[key]
        flags = list(signals(u))
        counts.update(flags)
        if section or flags:
            print(key, u["topic"], " / ".join(flags) or "无字面提示")
        if section:
            print("按章前一节", units[units.index(u)-1]["id"] if u != units[0] else "起点")
            print("地图中前一节", sequence[i-1] if i else "起点", "（实战任选其一，另查每条入口）")
            print("标题", u["title"])
            print("先遮住选项作答", html.unescape(re.sub(r"<[^>]+>", "", u["question"])))
            print("正文与解析", u["anchor"])
            print("核对源码", *re.findall(r'data-link="([^"]+\.py#L[^"]+)"', u["feedback"]))
    if not section:
        print("小节", len(units), "练习", sum(len(u["tasks"]) for u in units))
        print("答案位置", dict(sorted(Counter("ABCD"[u["key"]] for u in units).items())))
        for label, n in counts.items():
            print(label, n)
    print("字数和复述只提示复读位置。请按 AGENTS.md 检查目标、前提、干扰项和实验依据。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--section", help="指定小节号，例如 3.1")
    args = parser.parse_args()
    try:
        review(collect(), args.section)
    except ValueError as error:
        parser.error(str(error))
