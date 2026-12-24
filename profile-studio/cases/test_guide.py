"""HOW-TO-UPDATE.md: does it still tell the truth?"""
import re
import shutil
import subprocess
import sys

import form
from common import REPO, STUDIO, Case
from studio import icons, letters

GUIDE = (STUDIO / "HOW-TO-UPDATE.md").read_text(encoding="utf-8")


def names(what):
    """Every line and block that profile.toml knows."""
    if isinstance(what, list):
        what = what[0]
    if isinstance(what, dict):
        for name, inside in what.items():
            yield name.rstrip("?")
            yield from names(inside)


class Guide(Case):
    def test_every_command_works(self):
        """All of them start in the main folder, also the ones at the top of each file."""
        commands = set(re.findall(r"python3 (\S+\.py)(?: (--\w+))?", GUIDE + "".join(f.read_text(encoding="utf-8") for f in STUDIO.glob("*.py"))))
        self.assertGreater(len(commands), 10)
        for file, option in commands:
            with self.subTest(file + " " + option):
                self.assertTrue((REPO / file).is_file())
                if option:
                    self.assertIn(option, (REPO / file).read_text(encoding="utf-8"))

    def test_every_setting_exists(self):
        known = set(names(form.FORM)) | set(icons.SMALL)
        rows = GUIDE[GUIDE.index("## What to change"):GUIDE.index("## Rules the build enforces")]
        found = [said for said in re.findall(r"`\[*(\w[\w.]*)\]*(?: = [^`]*)?`", rows) if not said.endswith((".py", ".toml", ".com"))]
        self.assertGreater(len(found), 20)
        for said in found:
            self.assertLessEqual(set(said.split(".")), known)

    def test_every_part_is_explained(self):
        table = GUIDE[GUIDE.index("## The parts"):]
        for file in (*STUDIO.glob("*.py"), *(STUDIO / "studio").glob("*.py")):
            if file.name != "__init__.py":
                self.assertIn(f"`{file.relative_to(STUDIO)}`", table)
        for file in re.findall(r"`((?:studio/)?\w+\.py|studio/\w+|cases)`", table):
            self.assertTrue((STUDIO / file).exists(), file)

    def test_every_font_is_thanked_and_has_its_licence(self):
        licences = " ".join(f.name for f in (STUDIO / "licences").iterdir()).replace("-", "").lower()
        for family in (*letters.FONTS.values(), "JetBrains Mono", "Jersey 15"):
            self.assertIn(family, GUIDE)
            self.assertIn(family.replace(" ", "").lower().removeprefix("ibm"), licences)

    def test_big_files_stay_out(self):
        """Somebody who opens my repository should not wait for it."""
        whole = sum(f.stat().st_size for f in (*STUDIO.rglob("*"), *(REPO / "assets/pixel").iterdir()) if f.is_file() and "looks" not in f.parts and f.suffix != ".html")
        self.assertLess(whole, 12_000_000)


class Runner(Case):
    """python3 profile-studio/tests.py"""

    def run_it(self, *words):
        done = subprocess.run([sys.executable, str(STUDIO / "tests.py"), *words], cwd=self.folder(), capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def test_the_list(self):
        code, said = self.run_it("--list")
        self.assertEqual(code, 0)
        for file in (STUDIO / "cases").glob("test_*.py"):
            self.assertIn(f"\n{file.stem.removeprefix('test_')}", "\n" + said)
        self.assertIn("one bad day changes nothing on the page", said)

    def test_what_it_says_when_something_is_wrong(self):
        """The table names the group, and the exit code stops the job on GitHub."""
        home = self.folder()
        shutil.copy(STUDIO / "tests.py", home)
        (home / "cases").mkdir()
        head = "import unittest\nclass Some(unittest.TestCase):\n"
        (home / "cases/test_good.py").write_text(head + "    def test_a(self): pass\n    @unittest.skip('no Chrome')\n    def test_b(self): pass\n")
        (home / "cases/test_bad.py").write_text(head + "    def test_a(self): self.fail()\n    def test_b(self): 1 / 0\n    def test_c(self):\n"
                                                "        for n in range(3):\n            with self.subTest(n): self.fail()\n    def test_d(self): pass\n")
        (home / "cases/test_start.py").write_text(head + "    @classmethod\n    def setUpClass(cls): 1 / 0\n    def test_a(self): pass\n")
        (home / "cases/test_typo.py").write_text("import nothing_like_this\n")
        (home / "cases/test_fine.py").write_text(head + "    def test_a(self): pass\n")

        def run(*words):
            done = subprocess.run([sys.executable, str(home / "tests.py"), *words], capture_output=True, text=True)
            return done.returncode, done.stdout.strip().splitlines()
        self.assertEqual(run(), (1, ["bad          4 test cases   3 failed",
                                     "fine         1 test cases   all passed",
                                     "good         2 test cases   1 passed, 1 skipped",
                                     "start        1 test cases   1 failed",
                                     "typo         1 test cases   1 failed",
                                     "", "5 of 9 test cases FAILED. The reasons stand above."]))
        self.assertEqual(run("good")[0], 0)
        self.assertEqual(run("good")[1][-1], "1 of 2 test cases passed. The others were skipped on this computer: no Chrome.")
        self.assertEqual(run("fine")[1][-1], "All 1 test cases passed.")

    def test_a_name_that_does_not_exist(self):
        code, said = self.run_it("banana")
        self.assertEqual(code, 1)
        self.assertIn("There are no test cases called banana", said)
