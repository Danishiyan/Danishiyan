"""What the test cases share: the settings of an example page, changes to them, and the page that is built from them."""
import io
import json
import re
import tempfile
import tomllib
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from unittest import mock

import check
from studio import art, letters

STUDIO = Path(check.__file__).resolve().parent
REPO = STUDIO.parent
EXAMPLE = STUDIO / "cases/example"

# All test cases use the example page. My real page can change at any time without disturbing them.
REAL = check.SOURCE, check.AUTO, art.HOME
check.SOURCE, check.AUTO, art.HOME = EXAMPLE / "profile.toml", EXAMPLE / "auto.json", EXAMPLE
PAGE = check.SOURCE.read_text(encoding="utf-8")

PROJECT = '''[[projects]]
name = "{name}"
icon = "{icon}"
link = "https://github.com/octocat/{link}"
text = "{text}"
tech = ["Python", "LangChain"]
{more}
'''
EXAM = '''[[certificates]]
title = "Cloud Exam {n}"
short = "Cloud Exam {n}"
full = "Certified Cloud Exam {n}"
issuer = "Vendor"
date = "Mar 2027"
link = "https://example.com/{n}"

'''
OTHER = '''[featured]
name = "Rule Finder"
link = "https://github.com/octocat/rule-finder"
text = "Shows which rules apply to an app, down to the exact clause."
note = "Not legal advice. It covers selected rules only."
tech = ["Python", "FastAPI", "Docker"]
picture = "scales"
chart_title = "Correct findings"
chart_note = "Made-up numbers for this test."
baseline = "Language model alone"
model = "Rules and retrieval"
unit = "%"
block = 5
errors = [ { label = "EU", baseline = 61, model = 92 }, { label = "Sri Lanka", baseline = 48, model = 88 } ]
buttons = [ { words = "Try it", icon = "play", link = "https://example.com", main = true } ]

'''


def swap(old, new, text=PAGE):
    assert old in text, f"the example no longer contains: {old}"
    return text.replace(old, new, 1)


def add(block, before="[[tools]]", text=PAGE):
    return swap(before, block + before, text)


def project(name="Next Project", icon="auto", link="next", text="A short sentence about what it does.", more=""):
    return PROJECT.format(name=name, icon=icon, link=link, text=text, more=more)


def exams(count):
    return add("".join(EXAM.format(n=n) for n in range(count)), "[[more_certificates]]")


def section(lines, title="New"):
    return add(f'[[sections]]\ntitle = "{title}"\n{lines}\n', "[proof]\n")


def featured(old="", new=""):
    """The settings with another project on the big card."""
    start, end = PAGE.index("[featured]\n"), PAGE.index("[map]\n")
    return PAGE[:start] + OTHER.replace(old, new) + PAGE[end:]


def choose(text=PAGE, **style):
    """The settings with other words under [style]."""
    for key, value in style.items():
        text, found = re.subn(rf"(?m)^{key} = .*$", lambda m: f"{key} = {json.dumps(value)}", text, count=1)
        assert found == 1, key
    return text


def settings(change=None):
    """The settings as data. change(d) may edit them first."""
    d = tomllib.loads(PAGE)
    if change:
        change(d)
    return d


@contextmanager
def my_page():
    """In here my real settings, news and pictures count, not the example."""
    example = check.SOURCE, check.AUTO, art.HOME
    check.SOURCE, check.AUTO, art.HOME = REAL
    try:
        yield
    finally:
        check.SOURCE, check.AUTO, art.HOME = example


@contextmanager
def quiet():
    """Catch what a command prints."""
    with redirect_stdout(io.StringIO()) as said:
        yield said


class Case(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.addCleanup(letters.use, "friendly")

    def folder(self):
        """An empty folder that disappears after the test."""
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        return Path(home.name).resolve()

    def set(self, thing, name, value):
        """Replace something for this test only."""
        patch = mock.patch.object(thing, name, value)
        patch.start()
        self.addCleanup(patch.stop)

    def built(self, source=None, news=None):
        """Build the page from these settings (text or data) and return everything. What the robot found is left out,
        so the test cases give the same answer every day; news = {...} puts something in its place."""
        news = news or {}
        if isinstance(source, dict):
            with mock.patch.object(check.tomllib, "loads", lambda text: source):
                return check.run("", news)
        return check.run(source, news)

    def good(self, source, *expected, news=None):
        """The update builds, and README.md contains the expected words. Returns (pictures, README)."""
        d, pictures, text, problems = self.built(source, news)
        self.assertEqual(problems, [])
        for words in expected:
            self.assertIn(words, text)
        return pictures, text

    def refused(self, source, *message):
        """Nothing is drawn, and the message contains these words. A crash is not a message."""
        d, pictures, text, problems = self.built(source)
        self.assertTrue(problems, "this was accepted")
        self.assertTrue(any(all(words in p for words in message) for p in problems), f"expected {message}, got {problems}")
        return problems
