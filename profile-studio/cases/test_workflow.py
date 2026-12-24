"""The jobs on GitHub. The steps are taken from the files in .github/workflows and run in a small Git repository here."""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

from common import EXAMPLE, REPO, Case, swap
from studio import room

PROFILE, TESTS = ((REPO / f".github/workflows/{name}.yml").read_text(encoding="utf-8") for name in ("profile", "tests"))


def steps(workflow):
    """The steps of a workflow with one job, in order: {name: script}."""
    out = {}
    for step in re.split(r"(?m)^      - ", workflow)[1:]:
        script = re.search(r"(?ms)^\s*run: \|\n(.*?)(?=^        \w|\Z)|^\s*run: ([^\n]+)", step)
        if script:
            name = re.search(r"name: (.+)", step)
            out[name[1] if name else script[2]] = re.sub(r"(?m)^ {10}", "", script[1] or script[2])
    return out


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "needs git and bash")
class Git(Case):
    def setUp(self):
        super().setUp()
        self.home = self.folder()
        python = self.home / "bin/python3"                       # the "python3" of some computers is too old, so use the one that runs this
        python.parent.mkdir()
        python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
        python.chmod(0o755)
        self.env = {"PATH": f"{python.parent}:{os.environ['PATH']}", "HOME": str(self.home), "GIT_CONFIG_NOSYSTEM": "1", "GITHUB_REF_NAME": "main", "PYTHONDONTWRITEBYTECODE": "1"}
        self.git("init", "-q", "--bare", "-b", "main", "github.git", at=self.home)
        self.here = self.copy("runner")

    def git(self, *words, at=None, who="Me"):
        done = subprocess.run(["git", "-c", f"user.name={who}", "-c", "user.email=me@example.com", "-c", "init.defaultBranch=main", *words],
                              cwd=at or self.here, env=self.env, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def copy(self, name):
        self.git("clone", "-q", str(self.home / "github.git"), name, at=self.home)
        return self.home / name

    def write(self, file, text, at=None):
        file = (at or self.here) / file
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def push(self, message, at=None):
        self.git("add", "-A", at=at)
        self.git("commit", "-qm", message, at=at)
        self.git("push", "-q", "origin", "HEAD:main", at=at)

    def step(self, name, **env):
        """Run one step like GitHub does. Returns (exit code, what it said)."""
        done = subprocess.run(["bash", "-e", "-c", steps(PROFILE)[name]], cwd=self.here, env={**self.env, **env}, capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def history(self):
        """What is on GitHub, the newest first."""
        return self.git("log", "main", "--format=%an <%ae> %s", at=self.home / "github.git").splitlines()


class Saving(Git):
    """The step "Save what changed"."""

    def setUp(self):
        super().setUp()
        for file in ("README.md", "assets/pixel/room-day.svg", "profile-studio/profile.toml"):
            self.write(file, "old")
        self.push("docs: start")

    def test_nothing_new(self):
        self.assertEqual(self.step("Save what changed"), (0, "Nothing to save.\n"))
        self.assertEqual(len(self.history()), 1)

    def test_a_new_page(self):
        """The robot saves under its own name, so these saves never count as mine."""
        self.write("README.md", "new")
        self.write("assets/pixel/demo-app-day.svg", "new")
        self.write("profile-studio/auto.json", "{}")
        (self.here / "assets/pixel/room-day.svg").unlink()
        self.write("notes.txt", "not part of the page")
        code, _ = self.step("Save what changed", NEWS="photo, forecast")
        self.assertEqual(code, 0)
        self.assertEqual(self.history(), ["github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com> chore: refresh photo, forecast",
                                          "Me <me@example.com> docs: start"])
        self.assertEqual(self.git("ls-files").split(), ["README.md", "assets/pixel/demo-app-day.svg", "profile-studio/auto.json", "profile-studio/profile.toml"])

    def test_after_a_change_of_mine(self):
        self.write("README.md", "new")
        self.step("Save what changed", NEWS="")
        self.assertTrue(self.history()[0].endswith("chore: refresh the page"))

    def test_strange_words_do_nothing(self):
        self.write("README.md", "new")
        self.step("Save what changed", NEWS='$(touch hacked) `touch hacked` "; touch hacked')
        self.assertFalse((self.here / "hacked").exists())
        self.assertEqual(len(self.history()), 2)

    def test_when_i_pushed_at_the_same_moment(self):
        """My work wins. The robot tries again the next morning."""
        mac = self.copy("mac")
        self.write("README.md", "mine", at=mac)
        self.push("docs: my change", at=mac)
        self.write("README.md", "new")
        code, said = self.step("Save what changed", NEWS="forecast")
        self.assertEqual(code, 0)
        self.assertIn("::warning::The branch has moved on", said)
        self.assertEqual([line.split("> ")[1] for line in self.history()], ["docs: my change", "docs: start"])


class Whole(Git):
    """The whole repository, with the example page in place of mine."""

    def setUp(self):
        super().setUp()
        for part in ("README.md", ".gitignore", "assets", "profile-studio", ".github"):
            source = REPO / part
            if source.is_dir():
                shutil.copytree(source, self.here / part, ignore=shutil.ignore_patterns("__pycache__", "looks", "*.html", "auto.json"))
            elif source.exists():
                shutil.copy(source, self.here / part)
        shutil.copytree(EXAMPLE, self.here / "profile-studio", dirs_exist_ok=True)
        self.step("Build")
        self.push("docs: my page")

    def news(self):
        """What the robot finds on its tour."""
        self.write("profile-studio/auto.json", json.dumps(dict(
            commits=["feat: a", "fix: b", "docs: c", "test: d", "ci: e", "build: f"], forecast=dict(week="4 Jan 2027", cases=dict.fromkeys(room.AREAS, 12.5)), gone=[], missed={})))

    def python(self, *words, at=None):
        done = subprocess.run(["python3", *words], cwd=at or self.here, env=self.env, capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr


class Morning(Whole):
    """All steps after the tour, with some news."""

    def setUp(self):
        super().setUp()
        self.news()

    def test_from_the_news_to_the_page_on_github(self):
        self.assertEqual(self.step("Build")[0], 0)
        code, said = self.step("Save what changed", NEWS="commit messages, forecast")
        self.assertEqual(code, 0, said)
        self.assertTrue(self.history()[0].endswith("chore: refresh commit messages, forecast"))
        fresh = self.copy("visitor")
        self.assertIn("week of 4 Jan 2027", (fresh / "README.md").read_text(encoding="utf-8"))
        self.assertIn("The page matches profile.toml.", self.python("profile-studio/build.py", "--check", at=fresh)[1])

    def test_the_test_cases_do_not_depend_on_my_words_or_the_news(self):
        """Here the page and its settings say something else than mine, and there is news. The test cases must not care."""
        self.write("profile-studio/profile.toml", swap("Open to internships", "Open to work", swap("Sorting Bin", "Clever Bin", swap("sam@", "new@"))))
        self.step("Build")
        code, said = self.python("profile-studio/tests.py", "my_page", "checks", "page")
        self.assertEqual(code, 0, said[-2000:])

    def test_a_wrong_setting_stops_the_job_before_it_saves(self):
        file = self.here / "profile-studio/profile.toml"
        file.write_text(file.read_text(encoding="utf-8").replace('look = "pixel"', 'look = "pixle"'), encoding="utf-8")
        code, said = self.step("Build")
        self.assertEqual(code, 1)
        self.assertIn('look = "pixle" does not exist', said)
        self.assertEqual(self.git("status", "--short", "README.md", "assets"), "")


class SameTime(Whole):
    """I work on a change, and the robot saves in the meantime."""

    def test_the_way_out_that_the_guide_names(self):
        mac = self.copy("mac")
        self.git("switch", "-qc", "new-words", at=mac)
        self.write("profile-studio/profile.toml", swap("It is not a warning tool", "It is only a demo"), at=mac)
        self.python("profile-studio/build.py", at=mac)
        self.git("commit", "-qam", "docs: new words", at=mac)
        self.news()
        self.step("Build")
        self.step("Save what changed", NEWS="forecast")
        guide = (REPO / "profile-studio/HOW-TO-UPDATE.md").read_text(encoding="utf-8")
        commands = re.search(r"reports a conflict.*?```bash\n(.*?)```", guide, re.S)[1].splitlines()
        who = "export GIT_AUTHOR_NAME=Me GIT_COMMITTER_NAME=Me GIT_AUTHOR_EMAIL=me@example.com GIT_COMMITTER_EMAIL=me@example.com"
        said = subprocess.run(["bash", "-c", "\n".join([who, *map(str.strip, commands)])], cwd=mac, env=self.env, capture_output=True, text=True).stdout
        self.assertIn("CONFLICT", said)                         # the built files clash, as expected
        self.assertEqual(self.git("status", "--short", at=mac), "")
        page = (mac / "README.md").read_text(encoding="utf-8")
        for words in ("It is only a demo", "week of 4 Jan 2027"):       # both changes are there
            self.assertIn(words, page)
        self.assertIn("The page matches profile.toml.", self.python("profile-studio/build.py", "--check", at=mac)[1])
        self.git("push", "-q", "origin", "HEAD:main", at=mac)


class Plan(unittest.TestCase):
    def test_the_time(self):
        """GitHub counts in world time, five and a half hours behind Sri Lanka."""
        minute, hour = re.search(r'cron: "(\d+) (\d+) \* \* \*"', PROFILE).groups()
        there = datetime.datetime(2027, 1, 4, int(hour), int(minute)) + datetime.timedelta(hours=5, minutes=30)
        self.assertEqual(f"{there:%H:%M}", "07:17")

    def test_the_order(self):
        """Nothing is saved before it is built, because the build checks everything. The test cases are for the code, so they
        run in a workflow of their own and can never stop the page."""
        self.assertEqual(list(steps(PROFILE))[:3], ["Look for news", "Build", "Save what changed"])
        self.assertNotIn("tests.py", PROFILE)
        self.assertEqual(list(steps(TESTS).values())[-2:], ["python3 profile-studio/build.py", "python3 profile-studio/tests.py"])

    def test_every_command_exists(self):
        commands = re.findall(r"python3 (profile-studio/\S+\.py)", PROFILE + TESTS)
        self.assertGreater(len(commands), 4)
        for file in commands:
            self.assertTrue((REPO / file).is_file(), file)

    def test_a_proposed_change_cannot_save_anything(self):
        """Anybody may propose a change to a public repository."""
        self.assertIn("\n  pull_request:\n", TESTS)
        self.assertNotIn("pull_request", PROFILE)
        self.assertRegex(TESTS, r"(?m)^permissions:\n  contents: read$")
        self.assertNotRegex(TESTS, "write|git push|secrets")
        self.assertIn("persist-credentials: false", TESTS)

    def test_new_words_do_not_need_the_test_cases(self):
        """The filter of tests.yml, read like GitHub reads it: the last line that fits a file decides."""
        lines = re.findall(r'"(!?)([^"]+)"', re.search(r"paths: \[(.*?)\]", TESTS, re.S)[1])

        def runs(file):
            answer = False
            for no, line in lines:
                if re.fullmatch(re.escape(line).replace(r"\*\*", ".*").replace(r"\*", "[^/]*"), file):
                    answer = not no
            return answer
        for file in ("profile-studio/check.py", "profile-studio/studio/room.py", "profile-studio/studio/logos.json", "profile-studio/cases/test_page.py",
                     "profile-studio/cases/example/profile.toml", "profile-studio/cases/example/pictures/photo.jpg", ".github/workflows/profile.yml"):
            self.assertTrue(runs(file), file)
        for file in ("profile-studio/profile.toml", "profile-studio/auto.json", "profile-studio/pictures/photo.jpg", "README.md", "assets/pixel/room-day.svg"):
            self.assertFalse(runs(file), file)

    def test_nothing_runs_for_hours(self):
        for workflow in (PROFILE, TESTS):
            self.assertEqual(len(re.findall(r"(?m)^    timeout-minutes: \d+$", workflow)), len(re.findall(r"(?m)^    runs-on: ", workflow)))
