"""生成课程复核线索。只读教材，不运行实验，也不按字数给题目打分。"""
import argparse
import html
import re
from collections import Counter

if __package__:
    from .build import END, EXERCISE, FOLD, QUIZ, SECTION, collect, read
else:
    from build import END, EXERCISE, FOLD, QUIZ, SECTION, collect, read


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


def body_text(chapter):
    """Keep visible prose on both sides of the quiz, including the worked examples in chapter 1."""
    source = read(chapter["path"])
    starts = list(SECTION.finditer(source))
    for i, start in enumerate(starts):
        end = starts[i+1].start() if i+1 < len(starts) else len(source)
        section = source[start.end():end]
        quiz = QUIZ.search(section)
        summary = END.search(section)
        paragraphs = []
        for part in (section[:quiz.start()], section[quiz.end():summary.start()]):
            part = FOLD.sub("", part)
            part = EXERCISE.split(part, maxsplit=1)[0]
            part = re.sub(r"^\[核对练习 .+$", "", part, flags=re.M)
            if part.strip():
                paragraphs.append(part.strip())
        yield chapter["units"][i]["id"], "\n\n".join(paragraphs)


def review_body(book, section=None, order="book", project="A"):
    units = {u["id"]: u for c in book["chapters"] for u in c["units"]}
    if section and section not in units:
        raise ValueError(f"找不到小节 {section}")
    prose = dict(pair for chapter in book["chapters"] for pair in body_text(chapter))
    sequence = list(units)
    if order == "stage":
        projects = {20: "A", 21: "B", 22: "C"}
        sequence = [key for stage in book["stages"] for group in stage["groups"]
                    for key in group["ids"]
                    if projects.get(units[key]["chapter"], project) == project]
    if section and section not in sequence:
        raise ValueError(f"项目 {project} 的路线不包含 {section}")
    for i, key in enumerate(sequence):
        if section and key != section:
            continue
        u = units[key]
        print(f'## {key} {u["topic"]} · {u["title"]}\n')
        if section and i:
            prev = units[sequence[i-1]]
            print(f'上一节 {prev["id"]} 的结尾　{prev["close"]}\n')
        print(u["lead"], prose[key], u["close"], sep="\n\n", end="\n\n")
        if section and i+1 < len(sequence):
            nxt = units[sequence[i+1]]
            print(f'下一节 {nxt["id"]} 的开头　{nxt["lead"]}')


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
    parser.add_argument("--body", action="store_true", help="单独阅读正文，跳过题目、解析和折叠材料")
    parser.add_argument("--order", choices=["book", "stage"], default="book", help="正文按章号或学习阶段排列")
    parser.add_argument("--project", choices=list("ABC"), default="A", help="按阶段读正文时选择的实战项目")
    args = parser.parse_args()
    try:
        if args.body:
            review_body(collect(), args.section, args.order, args.project)
        else:
            review(collect(), args.section)
    except ValueError as error:
        parser.error(str(error))
