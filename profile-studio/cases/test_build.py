"""build.py on the command line: what it writes, what it says, and what it leaves alone."""
import os
import re
import runpy
import subprocess
import sys
import webbrowser

import build
import check
from common import STUDIO, Case, choose, quiet, swap


class Commands(Case):
    def setUp(self):
        super().setUp()
        self.home = self.folder()
        self.seen = []
        self.set(webbrowser, "open", self.seen.append)

    def build(self, *words):
        """Returns (exit code, what it said)."""
        self.set(sys, "argv", ["build.py", "--out", str(self.home), *words])
        with quiet() as said:
            try:
                build.main()
                code = 0
            except SystemExit as e:
                code = int(e.code or 0)
        return code, said.getvalue()

    def use(self, settings):
        file = self.folder() / "profile.toml"
        file.write_text(settings, encoding="utf-8")
        self.set(check, "SOURCE", file)

    def files(self):
        return {str(f.relative_to(self.home)): f.read_bytes() for f in self.home.rglob("*") if f.is_file()}

    def test_it_writes_the_page(self):
        code, said = self.build()
        files = self.files()
        self.assertEqual(code, 0)
        self.assertRegex(said, r"^All checks passed\. Wrote README\.md and \d+ pictures \(\d+ KB\) into .*\. Page [0-9a-f]{8}\n$")
        self.assertEqual(len(files), 1 + int(re.search(r"(\d+) pictures", said)[1]))
        self.assertEqual({f.split("/")[0] for f in files}, {"README.md", "assets"})
        self.assertNotIn(b"\r", b"".join(files.values()))
        self.assertEqual(self.build()[1], said)
        self.assertEqual(self.files(), files)               # the second time changes nothing

    def test_it_removes_old_pictures_and_nothing_else(self):
        self.build()
        before = self.files()
        for other in ("notes.txt", "assets/logo.svg", "assets/pixel/readme.txt"):
            (self.home / other).write_text("mine")
        (self.home / "assets/pixel/icon-old-project-day.svg").write_text("<svg/>")
        self.build()
        self.assertEqual(self.files().keys() - before.keys(), {"notes.txt", "assets/logo.svg", "assets/pixel/readme.txt"})

    def test_wrong_settings_change_nothing(self):
        self.build()
        before = self.files()
        self.use(swap('icon = "antenna"', 'icon = "banana"'))
        for words in ((), ("--check",), ("--preview",), ("--choices",)):
            with self.subTest(words):
                code, said = self.build(*words)
                self.assertEqual(code, 1)
                self.assertIn("Nothing was written. Please fix this in profile.toml first:\n\n  - There is no icon called \"banana\"", said)
        self.assertEqual(self.files(), before)
        self.assertEqual(self.seen, [])

    def test_check_compares_and_changes_nothing(self):
        number = re.search("Page .*", self.build()[1])[0]
        self.assertEqual(self.build("--check"), (0, f"All checks passed. The page matches profile.toml. {number}\n"))
        (self.home / "README.md").write_text("by hand")
        before = self.files()
        code, said = self.build("--check")
        self.assertEqual(code, 1)
        self.assertIn("Different: README.md.", said)
        self.assertEqual(self.files(), before)

    def test_check_notices_new_words(self):
        self.build()
        self.use(swap("Plans trips", "Plans holidays"))
        self.assertEqual(self.build("--check")[0], 1)
        self.build()
        self.assertEqual(self.build("--check")[0], 0)

    def test_the_preview(self):
        self.set(build, "HERE", self.folder())
        code, said = self.build("--preview")
        file = build.HERE / "preview.html"
        self.assertEqual((code, self.seen), (0, [file.as_uri()]))
        page = file.read_text(encoding="utf-8")
        for view in ("computer-dark", "computer-light", "phone-dark", "phone-light"):
            self.assertIn(f'<button id="{view}">', page)
        self.assertIn(self.home.as_uri(), page)             # it shows the pictures that were just written

    def test_the_choices(self):
        self.set(build, "HERE", self.folder())
        code, _ = self.build("--choices")
        file = build.HERE / "choices.html"
        self.assertEqual((code, self.seen, self.files()), (0, [file.as_uri()], {}))
        page = file.read_text(encoding="utf-8")
        from studio import choices, icons, letters, palette, window
        for name in (*choices.READY, *icons.PROJECT, *icons.SMALL, "auto", *cards_with_an_example()):
            self.assertIn(f">{name}<" if name not in (*icons.PROJECT, *icons.SMALL, "auto") else f'">{name}</div>', page)
        for part, key, names in (("looks", "look", palette.LOOKS), ("fonts", "font", letters.FONTS), ("windows", "window", window.VIEWS),
                                 ("styles", "colours", {s["colours"] for s in choices.READY.values()})):
            shown = re.search(rf'(?s)<section id="{part}">.*?</section>', page)[0]
            for name in names:
                self.assertIn(f'<code>{key} = "{name}"</code>', shown)

    def test_the_choices_without_the_parts_that_may_be_left_out(self):
        self.set(build, "HERE", self.folder())
        self.use(choose(order=["about", "links", "projects", "certificates"]))
        self.assertEqual(self.build("--choices")[0], 0)


def cards_with_an_example():
    from studio import cards
    return [kind for kind in cards.SECTIONS if kind != "picture"]


class Computers(Case):
    """Other computers, other folders, other versions of Python."""

    def run_it(self, *words, cwd=None, **env):
        done = subprocess.run([sys.executable, str(STUDIO / "build.py"), *words], cwd=cwd or self.folder(), capture_output=True, text=True,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **env})
        return done.returncode, done.stdout + done.stderr

    def test_the_same_page_number_everywhere(self):
        """Python mixes the order of sets in a new way each time it starts. That must not reach the page."""
        out = self.folder()
        numbers = {re.search("Page (.*)", self.run_it("--out", str(out), PYTHONHASHSEED=seed)[1])[1] for seed in ("1", "2")}
        self.assertEqual(len(numbers), 1)

    def test_from_any_folder(self):
        code, said = self.run_it("--check")
        self.assertIn(code, (0, 1))
        self.assertRegex(said, "All checks passed|does not match")

    def test_an_old_python(self):
        self.set(sys, "version_info", (3, 10, 4))
        with self.assertRaises(SystemExit) as stop:
            runpy.run_path(str(STUDIO / "build.py"), run_name="__main__")
        self.assertIn("This needs Python 3.11 or newer", stop.exception.code)

    def test_help(self):
        code, said = self.run_it("--help")
        self.assertEqual(code, 0)
        self.assertIn("--preview", said)
