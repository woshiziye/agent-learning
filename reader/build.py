"""Build a portable reader from the same Markdown that GitHub displays."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MD = MarkdownIt("commonmark", {"html": False}).enable("table")
SECTION = re.compile(r'^<a id="s(\d+)"></a>\n\n## 第\S+节 (.+?)\n\n> 约 (\d+) 分钟 · (.+)$', re.M)
QUIZ = re.compile(
    r'^\*\*随手试一下\*\*　(.+?)\n\n((?:- [A-D]\. .+\n)+)\n'
    r'<details>\n<summary>看答案和推导</summary>\n\n\*\*选 ([A-D])。\*\* '
    r'([\s\S]+?)\n\n</details>', re.M)
FOLD = re.compile(r'<details>\n<summary>([^\n]+)</summary>\n\n([\s\S]*?)\n\n</details>')
EXERCISE = re.compile(r'^### 练习 (\d+-\d+) (.+)$', re.M)
END = re.compile(r'^> \*\*本节小结\*\*　(.+)$', re.M)
# The recording list is explicit. Never interpret shell commands from Markdown.
LABS = {int(name[:2]): name for name in (
    "01_messages.py", "02_raw_agent.py", "03_tool_calling.py", "04_paradigms.py",
    "05_memory.py", "06_rag.py", "07_multiagent.py", "08_frameworks.py",
    "09_model_layer.py", "10_eval.py", "11_reliable.py", "12_release.py",
    "13_threat_model.py", "14_injection.py", "15_authorize.py", "16_privacy.py",
    "17_supply.py", "18_audit.py", "19_architecture.py", "20_triage.py",
    "21_review.py", "22_ticket.py", "23_check.py",
)}
EXTRA = {
    1: [("01_messages.py", q) for q in ("上海现在多少度？", "把上海天气翻译成英文",
                                      "把上海气温翻译成英文", "北京天气", "广州天气")]
       + [("compare.py", x) for x in ("26", "31", "18")],
    2: [("check_loop.py",)],
    6: [("06_bridge.py", ref) for ref in ("A7", "A8")],
    11: [("11_reliable.py", "--deadline", "44"), ("11_reliable.py", "--budget", "5"),
         ("11_reliable.py", "--budget", "0"), ("11_reliable.py", "--attempts", "2")],
    20: [("20_triage.py", "--now", "101"), ("20_triage.py", "--now", "200"),
         ("20_triage.py", "--ref", "B7"), ("20_triage.py", "--ref", "A8")],
    21: [("21_review.py", k) for k in ("D1", "D2", "D3", "D4")],
    22: [("22_ticket.py", "--approve", "--at", t) for t in ("10", "11")]
        + [("22_ticket.py", "--approve", "--change"), ("22_ticket.py", "--approve", "--ref", "B7")],
}


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def recording_commands(chapter):
    commands = [["labs/" + LABS[chapter]]]
    commands += [["labs/" + script, *args] for script, *args in EXTRA.get(chapter, [])]
    if chapter == 14:
        commands.append(["security/redteam/run.py"])
    return commands


def run_notes():
    """Use the same explanations in the lab index and next to recorded output."""
    source = "labs/运行记录.md"
    notes = {}
    for row in read(source).splitlines():
        if not row.startswith("| ["):
            continue
        match = require(re.fullmatch(r"\| \[[^]]+\]\(([^)]+\.py)\) \| ([^|]+) \| ([^|]+) \|", row), row)
        script = target(source, match[1])
        require(script not in notes and match[2].strip() and match[3].strip(), row)
        notes[script] = dict(action=MD.renderInline(match[2]), observe=MD.renderInline(match[3]))
    expected = {args[0] for chapter in LABS for args in recording_commands(chapter)}
    require(set(notes) == expected, f"{source}: {sorted(expected ^ set(notes))}")
    return notes


def record(chapter):
    runs = []
    for args in recording_commands(chapter):
        run = subprocess.run([sys.executable, "-B", *args], cwd=ROOT, timeout=40, check=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        runs.append({"script": args[0], "command": "python3 " + " ".join(args), "text": run.stdout.strip()})
    return runs


def target(src, href):
    url = urlsplit(html.unescape(href))
    if url.scheme or url.netloc:
        if url.scheme != "https":
            raise ValueError(f"{src}: unexpected link {href}")
        return None
    path = posixpath.normpath(posixpath.join(posixpath.dirname(src), unquote(url.path))) if url.path else src
    if path == "tests":
        path = "tests/test_course.py"
    return path + ("#" + url.fragment if url.fragment else "")


def render(src, text):
    """Only allow the specific fold structure used in this book. Escape all other raw HTML."""
    def convert(block):
        return MD.render(block.strip("\n"))

    parts = []
    last = 0
    for m in FOLD.finditer(text):
        parts.append(convert(text[last:m.start()]))
        parts.extend(["<details><summary>", html.escape(m[1]), "</summary><div class=detailbody>",
                      convert(m[2]), "</div></details>"])
        last = m.end()
    parts.append(convert(text[last:]))

    def link(match):
        path = target(src, match[1])
        if path is None:
            return '<a target="_blank" rel="noreferrer noopener" href="' + match[1] + '">'
        return '<a href="#read" data-link="' + html.escape(path, quote=True) + '">'

    result = re.sub(r'<a href="([^"]+)">', link, ''.join(parts))
    result = result.replace("<table>", '<div class="tabwrap"><table>').replace("</table>", "</table></div>")
    return result.replace("[ ] ", "☐ ")


def lesson_parts(text):
    """Yield (shared with continuous reading, Markdown) on one side of a quiz."""
    # Exercise 1-2 starts before the quiz. Its explanation continues after it.
    # Stop at the exercise on this side only, and handle the other side afresh.
    last = 0
    for fold in [*FOLD.finditer(text), None]:
        stop = fold.start() if fold else len(text)
        chunk = text[last:stop]
        task = EXERCISE.search(chunk) or re.search(r"^\[核对练习 ", chunk, re.M)
        shared = chunk[:task.start()] if task else chunk
        if shared.strip():
            yield True, shared.strip("\n")
        if task:
            yield False, text[last + task.start():]
            return
        if fold:
            yield False, fold[0]
            last = fold.end()


def render_lesson(src, text):
    parts = []
    for shared, raw in lesson_parts(text):
        fragment = render(src, raw)
        parts.append(f'<div class="prose">{fragment}</div>' if shared else fragment)
    return "".join(parts)


def require(value, location):
    if not value:
        raise ValueError("Check lesson format: " + location)
    return value


def file_id(p):
    return p.relative_to(ROOT).as_posix()


def code_excerpt(href, code):
    """GitHub line links can also be followed in a file:// reader."""
    match = re.fullmatch(r'(.+\.py)#L(\d+)-L(\d+)', href)
    if not match:
        return None
    path, start, end = match.groups()
    first, last = int(start), int(end)
    require(path in code and 1 <= first <= last <= len(code[path].splitlines()), href)
    return dict(path=path, first=first, last=last)


def quiz_stamp(match):
    # Keep the previous stamp when a source walkthrough is added to an answer.
    # The walkthrough is a final blockquote; the question, key and reasoning still count.
    core = match[0].partition("\n\n> ")[0]
    if core != match[0]:
        core += "\n\n</details>"
    return hashlib.sha256(core.encode()).hexdigest()[:16]


def parse_chapter(p, recordings):
    path = file_id(p)
    number = int(p.stem)
    source = read(path)
    intro = source.split('<a id="s1">')[0]
    title = intro.splitlines()[0][2:]
    tag = title.split(" ", 1)[0]
    overview = render(path, intro.split("\n", 1)[1].split("<details>", 1)[0])
    matches = list(SECTION.finditer(source))
    require(matches and len(matches) == len(re.findall('^## 第', source, re.M)), path)
    groups = {}
    for title_group, start in re.findall(r'^\*\*([^*\n]+)\*\*\n\n- \[.+?\]\(#s(\d+)\)', intro, re.M):
        groups[start] = title_group
    units = []
    for idx, match in enumerate(matches):
        seq, name, minutes, lead = match.groups()
        loc = f"{path}#s{seq}"
        topic, _, question_title = name.partition(" · ")
        require(topic.strip() and question_title.strip(), loc + " topic and question")
        require(int(seq) == idx + 1, loc)
        stop = matches[idx+1].start() if idx+1 < len(matches) else len(source)
        body = source[match.end():stop].split("\n---\n")[0]
        require(body.count("<details>") == body.count("</details>") == len(FOLD.findall(body)),loc)
        q = require(QUIZ.search(body), loc)
        end = require(END.search(body), loc)
        require(len(QUIZ.findall(body)) == len(END.findall(body)) == 1 and q.end() < end.start(),loc)
        question, raw, answer, why = q.groups()
        options = re.findall(r"^- ([A-D])\. (.+)$",raw,re.M)
        require([x for x,_ in options] == list("ABCD"[:len(options)]) and
                2 <= len(options) and answer in dict(options),loc)
        keys = EXERCISE.findall(body)
        uid = f"{number}.{seq}"
        units.append({
            "id":uid, "anchor":loc, "chapter":number, "seq":int(seq),
            "topic":topic, "title":question_title,
            "lead":lead, "minutes":int(minutes), "group":groups.get(seq,""),
            "pre":render_lesson(path,body[:q.start()]),
            "post":render_lesson(path,body[q.end():end.start()]),
            "question":MD.renderInline(question), "choices":[MD.renderInline(x) for _,x in options],
            "key":ord(answer)-65, "feedback":render(path,why), "close":MD.renderInline(end[1]),
            "fingerprint":quiz_stamp(q),
            "tasks":keys,
        })
    return dict(path=path,number=number,part=int(p.parent.name[1:]),title=title,tag=tag,
                overview=overview,units=units,lab="labs/"+LABS[number],
                runs=record(number) if recordings else [])


def learning_path(chapters):
    """Use the map's table order for navigation. A chapter can span several stages."""
    source = read("学习地图.md")
    headings = list(re.finditer(r"^## (\d+) · (.+)\n\n(.+)$", source, re.M))
    rows = re.compile(
        r"^\| \[(第 (\d+) 章(?: · (\d+)–(\d+) 节)?)\]\(([^)]+)\) \| ([^|]+) \| ([^|]+) \|$", re.M)
    by_number = {c["number"]: c for c in chapters}
    seen = set()
    stages = []
    for index, heading in enumerate(headings):
        number, name, goal = heading.groups()
        require(int(number) == index + 1, "学习地图.md stage " + number)
        end = headings[index+1].start() if index+1 < len(headings) else len(source)
        groups = []
        for label, ch, start, stop, anchor, component, role in rows.findall(source, heading.end(), end):
            chapter = require(by_number.get(int(ch)), label)
            units = chapter["units"]
            first, last = int(start or 1), int(stop or len(units))
            require(1 <= first <= last <= len(units), label)
            block = units[first-1:last]
            require(block[0]["anchor"] == anchor, label + " link")
            ids = [u["id"] for u in block]
            require(seen.isdisjoint(ids), label + " overlaps another stage")
            seen.update(ids)
            groups.append(dict(label=label, component=component, role=role, ids=ids))
        require(groups, "学习地图.md " + name)
        stages.append(dict(number=int(number), name=name, goal=goal, groups=groups))
    expected = {u["id"] for c in chapters for u in c["units"]}
    require(seen == expected, f"学习地图.md missing {sorted(expected - seen)}")
    return stages


def trial_pages(pages):
    """Keep optional activities separate from numbered lessons and graded quizzes."""
    path = "docs/p1/trial.md"
    chunks = re.split(r'^<a id="([a-z]+)"></a>\n\n', read(path), flags=re.M)
    require(chunks[1::2] == ["tickets", "messages", "parcel"], path)
    trials = []
    for key, part in zip(chunks[1::2], chunks[2::2]):
        dest = path + "#" + key
        heading = require(re.match(r"## (.+)\n\n> (.+)\n\n", part), dest)
        body = part[heading.end():]
        require(len(FOLD.findall(body)) == 2, dest + " hint and answer")
        pages[dest] = render(path, body)
        trials.append(dict(id=key, path=dest, title=heading[1], when=heading[2]))
    pages[path] = render(path, chunks[0] + '\n'.join(
        f"- [{t['title']}](#{t['id']}) · {t['when']}" for t in trials))
    return trials


def collect(recordings=False):
    chapters = [parse_chapter(path,recordings) for path in sorted(ROOT.glob("docs/p*/[0-9][0-9].md"))]
    require([c["number"] for c in chapters] == list(range(1,len(chapters)+1)),"chapter order")
    pages = {}
    trials = trial_pages(pages)
    for name in ["学习地图.md","学习指南.md","progress.md","docs/p1/basics.md","security/threat-model.md",
                 "labs/README.md","labs/运行记录.md","security/redteam/README.md", "reader/README.md"]:
        pages[name] = render(name,read(name))
    for pattern in ("docs/appendix/*.md","exercises/*/checklist.md","exercises/*/README.md"):
        for p in ROOT.glob(pattern):
            pages[file_id(p)] = render(file_id(p),read(file_id(p)))
    for p in ROOT.glob("exercises/*/solution.md"):
        path = file_id(p)
        s = read(path)
        segments = re.split(r'^<a id="(ex-\d+-\d+)"></a>\n\n',s,flags=re.M)
        require(len(segments)>1,path)
        for key,part in zip(segments[1::2],segments[2::2]):
            pages[path+"#"+key] = render(path,part.split("\n---\n")[0])
        pages[path] = render(path,segments[0])+"".join(
            pages[path+"#"+key] for key in segments[1::2])
    code = {}
    for pattern in ("labs/*.py","labs/desk/*.py","labs/mock/*.py","security/redteam/run.py",
                    "tests/test_course.py", "tests/test_teaching_goals.py"):
        for p in ROOT.glob(pattern):
            code[file_id(p)] = read(file_id(p))
    all_sections = [u for c in chapters for u in c["units"]]
    destinations = {"目录.md","README.md"} | set(code) | set(pages)
    destinations.update(c["path"] for c in chapters)
    destinations.update(u["anchor"] for u in all_sections)
    contents = read("目录.md")
    for c in chapters:
        tasks=[k for u in c["units"] for k,_ in u["tasks"]]
        expect=re.findall(r'^## (\d+-\d+)(?: |$)',read(f'exercises/{c["number"]:02}/solution.md'),re.M)
        require(tasks==expect and len(tasks)==len(set(tasks)),c["path"]+" exercise order")
        for u in c["units"]:
            require(f'{u["topic"]} · {u["title"]}]({u["anchor"]})' in contents,
                    u["anchor"]+" missing in 目录.md")
    fragments = [u[k] for u in all_sections for k in ("pre","post","feedback")]
    excerpts = {}
    for content in list(pages.values()) + [c["overview"] for c in chapters] + fragments:
        for href in re.findall('data-link="([^"]+)"',content):
            href = html.unescape(href)
            if href not in destinations:
                excerpts[href] = require(code_excerpt(href, code), href)
    return dict(chapters=chapters,pages=pages,code=code,excerpts=excerpts,
                stages=learning_path(chapters), trials=trials, runNotes=run_notes())


def build(output, recordings=False):
    data = collect(recordings)
    serialized = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    html_page = read("reader/template.html").replace("/*STYLES*/",read("reader/style.css"))
    html_page = html_page.replace("/*LOGIC*/",read("reader/app.js")).replace("COURSE_DATA",serialized)
    output.write_text(html_page,encoding="utf-8")
    print(f'{len(data["chapters"])} chapters, {sum(len(c["units"]) for c in data["chapters"])} lessons: {output}')


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true",help="Run the local course examples to include their output.")
    parser.add_argument("--output",type=Path,default=HERE/"offline.html")
    args=parser.parse_args()
    if args.output.suffix.lower()!=".html" or args.output.resolve()==HERE/"template.html":
        parser.error("Use a separate .html file.")
    build(args.output,args.record)
