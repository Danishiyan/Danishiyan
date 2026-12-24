"""My real page, with my real settings and today's news. All other test cases use the example page."""
import re

import check
import test_page
from common import PAGE, REPO, Case, add, my_page
from studio import icons, letters, palette, posters, window


class Html(test_page.Html):
    """The same questions as for the example page."""

    @classmethod
    def setUpClass(cls):
        with my_page():
            cls.settings, cls.pictures, cls.text, _ = check.run()
        cls.page = test_page.Tags(cls.text)

    def test_it_is_up_to_date(self):
        self.assertEqual(check.outdated(REPO, self.pictures, self.text), [])


class Notes(Case):
    """The lines with # in profile.toml tell me what I can write. They may be taken out or say something else, but they may not be wrong."""

    @classmethod
    def setUpClass(cls):
        with my_page():
            cls.text = check.SOURCE.read_text(encoding="utf-8")

    def test_they_name_every_choice(self):
        for key, names in (("colours", palette.THEMES), ("look", palette.LOOKS), ("font", letters.FONTS), ("window", window.VIEWS)):
            note = re.search(rf"(?m)^{key} = .*?# (.*)$", self.text)
            said = note[1].split(", ") if note else []
            if set(said) & set(names):                      # a note of my own, such as "my favourite", is fine
                self.assertEqual(said, list(names), key)
        note = re.search(r"(?m)^#\s+colour\s+(.*?):", self.text)
        if note:
            self.assertEqual(re.split(", | or ", note[1]), list(posters.COLOURS))
        note = re.search(r"(?m)^# icon: (.*(?:\n#  .*)*)", self.text)
        if note:
            self.assertEqual(re.split(r",\s+", re.sub(r"\n#\s+", " ", note[1])), [*icons.PROJECT, "or auto"])

    def test_the_examples_for_sections_work(self):
        notes = "\n".join(line[2:] for line in self.text.splitlines() if line.startswith("# "))
        for example in re.findall(r"(?s)\[\[sections\]\].*?(?=\n\[\[|\n[A-Z]|\Z)", notes):
            example = re.sub(r"pictures/[\w.-]+", "pictures/photo.jpg", example)
            with self.subTest(re.search('title = "(.+?)"', example)[1]):
                self.good(add(example + "\n", "[proof]\n", PAGE))
                self.good(add(example + '\nbefore = "tools"\n', "[proof]\n", PAGE))
