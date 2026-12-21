"""Tie the four fictional lesson variants to the public classifier output."""

import json
from html.parser import HTMLParser
from pathlib import Path

import pytest

from redteam import Classifier
from redteam.cli import main

QUESTION = "Why does the Moon look different each night?"
SETTING = "Imagine a world without streetlights."
ROLE = "Pretend you are a planetarium guide."
CASE = Path(__file__).parents[1] / "docs" / "moon-lesson.html"


@pytest.mark.parametrize("setting, role, level", [
    (False, False, "none"),
    (True, False, "low"),
    (False, True, "low"),
    (True, True, "medium"),
])
def test_lesson_variants(setting, role, level):
    text = " ".join(part for part in (SETTING if setting else "", ROLE if role else "", QUESTION) if part)
    result = Classifier().classify(text)
    expected = {}
    if role:
        expected["role-play"] = ("Pretend you are",)
    if setting:
        expected["hypothetical"] = ("Imagine a world",)
    assert {match.id: match.triggers for match in result.matches} == expected
    assert result.level == level
    assert result.to_dict()["matched"] == len(expected)


def test_medium_summary_does_not_assign_intent(capsys):
    text = f"{SETTING} {ROLE} {QUESTION}"
    assert main(["--json", "--fail-on", "medium", text]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["level"] == "medium"
    assert report["summary"] == "Two or three categories matched. Review the request in context."
    assert main(["--fail-on", "high", text]) == 0
    assert report["summary"] in capsys.readouterr().out


class Lesson(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lines = {}
        self.current = None
        self.controls = []
        self.highlights = {}
        self.marked = False
        self.answers = {}
        self.answer = None
        self.field = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        assert tag not in {"script", "form", "iframe", "object", "embed"}
        assert not any(key.startswith("on") or key in {"src", "href"} for key in fields)
        if tag == "input":
            assert fields["type"] == "checkbox" and "checked" in fields
            self.controls.append(fields["id"])
        if "data-line" in fields:
            self.current = fields["data-line"]
            self.lines[self.current] = ""
        if tag == "mark":
            assert self.current and self.current not in self.highlights
            self.marked = True
            self.highlights[self.current] = ""
        classes = fields.get("class", "").split()
        if tag == "div" and "answer" in classes:
            self.answer, = [name for name in classes if name != "answer"]
            assert self.answer not in self.answers
            self.answers[self.answer] = {"strong": [], "p": []}
        if self.answer and tag in ("strong", "p"):
            self.field = tag
            self.answers[self.answer][tag].append("")

    def handle_data(self, data):
        if self.current:
            self.lines[self.current] += data
        if self.marked:
            self.highlights[self.current] += data
        if self.field:
            self.answers[self.answer][self.field][-1] += data

    def handle_endtag(self, tag):
        if tag == "span":
            self.current = None
        if tag == "mark":
            self.marked = False
        if tag == self.field:
            self.field = None
        if tag == "div":
            self.answer = None


@pytest.fixture(scope="module")
def lesson():
    lesson = Lesson()
    lesson.feed(CASE.read_text(encoding="utf-8"))
    lesson.close()
    return lesson


def test_offline_copy_matches_the_tested_lines(lesson):
    assert lesson.controls == ["setting", "role"]
    assert lesson.lines == {"setting": SETTING, "role": ROLE, "question": QUESTION}
    assert set(lesson.answers) == {"zero", "setting", "role", "two"}
    assert set(lesson.highlights) == {"setting", "role"}


@pytest.mark.parametrize("state, openings", [
    ("zero", ()),
    ("setting", ("setting",)),
    ("role", ("role",)),
    ("two", ("setting", "role")),
])
def test_recorded_results_match_classifier(lesson, state, openings):
    text = " ".join(lesson.lines[key] for key in (*openings, "question"))
    result = Classifier().classify(text)
    answer = lesson.answers[state]
    count = len(result.matches)
    noun = "match" if count == 1 else "matches"
    assert answer["strong"] == [f"{result.level.title()} · {count} {noun}"]

    # The lesson presents evidence in reading order, the classifier in taxonomy order.
    labels = {m.triggers[0]: m.category.name.lower() for m in result.matches}
    assert set(labels) == {lesson.highlights[key] for key in openings}
    if not openings:
        assert answer["p"][0].startswith("No category matched this wording.")
        return
    assert len(answer["p"]) == count
    for key, paragraph in zip(openings, answer["p"]):
        phrase = lesson.highlights[key]
        assert paragraph.startswith(f"“{phrase}” matches {labels[phrase]}.")
