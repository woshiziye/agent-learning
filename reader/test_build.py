"""Check the reader against the same files a learner opens on GitHub."""
import json
import io
from contextlib import redirect_stdout
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from reader import audit, build


class CourseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.collect()
        cls.chapters = cls.data["chapters"]

    def test_contents_and_questions(self):
        self.assertEqual(len(self.chapters), 23)
        index = build.read("目录.md")
        for chapter in self.chapters:
            self.assertIn(chapter["lab"], self.data["code"])
            source = build.read(chapter["path"])
            for unit in chapter["units"]:
                with self.subTest(section=unit["id"]):
                    self.assertGreater(unit["minutes"], 0)
                    self.assertIn(unit["title"], index)
                    self.assertIn(unit["topic"] + " · " + unit["title"], index)
                    self.assertEqual(source.count(f'<a id="s{unit["seq"]}"></a>'), 1)
                    self.assertTrue(unit["choices"][unit["key"]])
                    for field in ("pre", "question", "feedback", "close"):
                        self.assertTrue(unit[field].strip(), field)

    def test_learning_path(self):
        stages = self.data["stages"]
        self.assertEqual([s["number"] for s in stages], list(range(1, 8)))
        groups = [g for s in stages for g in s["groups"]]
        for group in groups:
            self.assertTrue(group["role"] and group["component"])
        path = [key for g in groups for key in g["ids"]]
        self.assertCountEqual(path, [u["id"] for c in self.chapters for u in c["units"]])
        for before, after in [("4.2","5.1"), ("6.7","10.1"), ("10.3","4.3"),
                              ("4.5","7.1"), ("9.5","11.1")]:
            self.assertEqual(path[path.index(before) + 1], after)

    def test_review_separates_teaching_from_quizzes(self):
        for chapter in self.chapters:
            lessons = dict(audit.body_text(chapter))
            for unit in chapter["units"]:
                with self.subTest(section=unit["id"]):
                    body = lessons[unit["id"]]
                    self.assertTrue(body.strip())
                    self.assertNotRegex(body, r"随手试一下|看答案和推导|### 练习 |<details>|核对练习")
        first = dict(audit.body_text(self.chapters[0]))
        self.assertIn("上海现在多少度", first["1.1"])
        self.assertIn("MockLLM", first["1.1"])
        self.assertIn("漏查", first["1.1"])
        self.assertIn("多查", first["1.1"])
        self.assertIn("没有译文", first["1.1"])  # The worked example after the quiz must survive.

    def test_shared_prose_and_exercise_parts(self):
        example = ("正文 A\n\n<details>\n<summary>选读</summary>\n\n可选内容\n\n</details>\n\n"
                   "正文 B\n\n### 练习 1-1 试一下\n\n练习要求")
        blocks = list(build.lesson_parts(example))
        self.assertEqual([text for visible, text in blocks if visible], ["正文 A", "正文 B"])
        self.assertEqual([visible for visible, _ in blocks], [True, False, True, False])
        rendered = build.render_lesson("example.md", example)
        for text in ["正文 A", "正文 B", "可选内容", "练习要求"]:
            self.assertEqual(rendered.count(text), 1)
        self.assertEqual(rendered.count('class="prose"'), 2)

    def test_reader_preserves_all_lesson_content(self):
        for chapter in self.chapters:
            source = build.read(chapter["path"])
            starts = list(build.SECTION.finditer(source))
            for i, start in enumerate(starts):
                stop = starts[i+1].start() if i+1 < len(starts) else len(source)
                text = source[start.end():stop]
                quiz = build.QUIZ.search(text)
                summary = build.END.search(text)
                unit = chapter["units"][i]
                with self.subTest(lesson=unit["id"]):
                    for field, part in (("pre", text[:quiz.start()]), ("post", text[quiz.end():summary.start()])):
                        self.assertEqual(audit.visible(unit[field]),
                                         audit.visible(build.render(chapter["path"], part)))
                        # Same exclusions as the standalone pure-text edition.
                        plain = build.EXERCISE.split(build.FOLD.sub("", part), maxsplit=1)[0]
                        plain = re.sub(r"^\[核对练习 .+$", "", plain, flags=re.M)
                        shared = "\n\n".join(raw for show, raw in build.lesson_parts(part) if show)
                        self.assertEqual(build.MD.render(plain), build.MD.render(shared))

    def test_review_follows_the_selected_path(self):
        for order, project, section, previous in (
                ("book", "A", "4.3", "4.2"), ("stage", "A", "4.3", "10.3"),
                ("stage", "A", "23.1", "20.4"), ("stage", "B", "23.1", "21.3"),
                ("stage", "C", "23.1", "22.5")):
            with self.subTest(order=order, project=project, section=section):
                out = io.StringIO()
                with redirect_stdout(out):
                    audit.review_body(self.data, section, order, project)
                self.assertIn(f"上一节 {previous} 的结尾", out.getvalue())
        with self.assertRaises(ValueError):
            audit.review_body(self.data, "20.1", "stage", "B")

    def test_map_rejects_duplicate_or_missing_lessons(self):
        source = build.read("学习地图.md")
        for text in ["1–3 节", "1–1 节"]:
            with self.subTest(change=text), patch.object(
                    build, "read", return_value=source.replace("1–2 节", text)):
                with self.assertRaises(ValueError):
                    build.learning_path(self.chapters)

    def test_each_question_links_its_own_answer(self):
        for chapter in self.chapters:
            directory = f'exercises/{chapter["number"]:02}/'
            for unit in chapter["units"]:
                for key, _ in unit["tasks"]:
                    with self.subTest(exercise=key):
                        target = directory + "solution.md#ex-" + key
                        self.assertIn(f'data-link="{target}"', unit["pre"] + unit["post"])
                        self.assertIn(f"<h2>{key}", self.data["pages"][target])
                        self.assertIn(f'data-link="{unit["anchor"]}"', self.data["pages"][target])
                        self.assertIn(f'data-link="{unit["anchor"]}"', self.data["pages"][directory + "README.md"])

    def test_source_walkthroughs(self):
        for chapter in self.chapters:
            for unit in chapter["units"]:
                parts = [unit["feedback"]] + [
                    self.data["pages"][f'exercises/{chapter["number"]:02}/solution.md#ex-{k}']
                    for k, _ in unit["tasks"]
                ]
                for part in parts:
                    with self.subTest(section=unit["id"]):
                        links = re.findall('data-link="([^"]+)"', part)
                        self.assertTrue(any(h in self.data["excerpts"] for h in links))
        for key, span in self.data["excerpts"].items():
            lines = self.data["code"][span["path"]].splitlines()
            self.assertTrue(any(line.strip() for line in lines[span["first"]-1:span["last"]]), key)

    def test_bad_source_ranges(self):
        for fragment in ("L0-L1", "L2-L1", "L1-L3"):
            with self.subTest(fragment=fragment), self.assertRaises(ValueError):
                build.code_excerpt("a.py#" + fragment, {"a.py": "one\ntwo\n"})

    def test_source_notes_do_not_invalidate_quiz_choices(self):
        source = build.read("docs/p1/01.md")
        quiz = build.QUIZ.search(source)[0]
        previous = quiz.partition("\n\n> ")[0] + "\n\n</details>"
        stamp = build.quiz_stamp(build.QUIZ.search(quiz))
        self.assertEqual(stamp, build.quiz_stamp(build.QUIZ.search(previous)))
        key = build.QUIZ.search(quiz)[3]
        other = "B" if key == "A" else "A"
        changed = quiz.replace(f"**选 {key}。**", f"**选 {other}。**", 1)
        self.assertNotEqual(stamp, build.quiz_stamp(build.QUIZ.search(changed)))

    def test_build_without_executing_labs(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(build.subprocess, "run") as run:
            out = Path(temp) / "course.html"
            build.build(out)
            run.assert_not_called()
            page = out.read_text(encoding="utf-8")
            payload = page.split('<script id="book" type="application/json">', 1)[1].split("</script>", 1)[0]
            self.assertNotIn("<", payload)
            self.assertEqual(json.loads(payload), json.loads(json.dumps(self.data)))
            self.assertNotRegex(page, r"<(?:script|img)\s+[^>]*src=")

    def test_optional_trials_are_reachable_without_new_course_units(self):
        trials = self.data["trials"]
        self.assertEqual([t["id"] for t in trials], ["tickets", "messages", "parcel"])
        for t in trials:
            key = t["path"]
            with self.subTest(path=key):
                self.assertIn('data-link="' + key + '"', self.data["pages"]["学习指南.md"])
                self.assertIn('data-link="' + key + '"', self.data["pages"]["docs/p1/trial.md"])
                self.assertEqual(self.data["pages"][key].count("<details>"), 2)
                self.assertNotIn("<details open", self.data["pages"][key])
        self.assertIn("messages.append(result)", self.data["pages"][trials[1]["path"]])
        self.assertEqual(sum(len(u["tasks"]) for c in self.chapters for u in c["units"]), 75)

    def test_markup_in_an_example_stays_inert(self):
        source = "<details>\n<summary>读示例</summary>\n\n<script>example()</script>\n\n</details>"
        result = build.render("sample.md", source)
        self.assertIn("<details>", result)
        self.assertNotIn("<script>", result)
        self.assertIn("&lt;script&gt;", result)
        with self.assertRaises(ValueError):
            build.target("sample.md", "file:///outside")

    def test_recorded_scripts_are_course_files(self):
        for chapter in self.chapters:
            with patch.object(build.subprocess, "run") as run:
                recordings = build.record(chapter["number"])
                self.assertEqual(len(recordings), run.call_count)
                for recording, call in zip(recordings, run.call_args_list):
                    _, flag, filename, *_ = call.args[0]
                    self.assertEqual(flag, "-B")
                    self.assertEqual(recording["script"], filename)
                    note = self.data["runNotes"][filename]
                    self.assertTrue(note["action"] and note["observe"])
                    self.assertIn(filename, self.data["code"])
                    self.assertTrue(call.kwargs["check"])
                    self.assertFalse(call.kwargs.get("shell"))

    def test_run_notes_reject_missing_duplicate_and_unknown_script(self):
        source = build.read("labs/运行记录.md")
        row = next(line for line in source.splitlines() if "(01_messages.py)" in line)
        for change in ("", row + "\n" + row, row.replace("01_messages.py", "other.py")):
            with self.subTest(row=change), patch.object(build, "read", return_value=source.replace(row, change)):
                with self.assertRaises(ValueError):
                    build.run_notes()


if __name__ == "__main__":
    unittest.main()
