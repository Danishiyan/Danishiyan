"""README.md: what a visitor gets from GitHub."""
import html
import re
from html.parser import HTMLParser

import check
from common import PAGE, Case, add, featured, project, quiet, section, settings, swap
from studio import preview, readme


class Tags(HTMLParser):
    """Collects every tag, and notices tags that are not closed in the right order."""
    ALONE = {"img", "source", "br"}

    def __init__(self, text):
        super().__init__()
        self.tags, self.open, self.wrong = [], [], []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag not in self.ALONE:
            self.open.append(tag)

    def handle_endtag(self, tag):
        if not self.open or self.open.pop() != tag:
            self.wrong.append(tag)


class Html(Case):
    @classmethod
    def setUpClass(cls):
        cls.settings, _, cls.text, _ = check.run()
        cls.page = Tags(cls.text)

    def test_every_tag_is_closed(self):
        self.assertEqual((self.page.wrong, self.page.open), ([], []))

    def test_only_tags_that_github_keeps(self):
        self.assertLessEqual({tag for tag, _ in self.page.tags},
                             {"div", "a", "picture", "source", "img", "table", "thead", "tbody", "tr", "th", "td", "b", "i", "br", "p", "samp", "code", "details", "summary"})
        self.assertNotRegex(self.text, r"(?i)<[^>]+\s(style|class|onclick|onload)=")        # GitHub removes these

    def test_every_picture_has_its_versions(self):
        """Phones first, then dark, then light. GitHub takes the first one that fits."""
        for tag, attrs in self.page.tags:
            if tag == "source":
                self.assertIn(attrs["media"], ("(max-width: 640px)", "(min-width: 768px) and (max-width: 980px)", "(prefers-color-scheme: dark)"))
        for block in re.findall(r"<picture>.*?</picture>", self.text):
            versions = re.findall(r'(?:srcset|src)="assets/pixel/[a-z0-9-]+-(phone|night|day)\.svg"', block)
            self.assertIn(versions, (["phone", "phone", "night", "day"], ["night", "night", "night", "day"], ["night", "day"]), block)

    def test_pictures_of_a_row_touch(self):
        """A space between them would push the last one to the next line."""
        for line in self.text.splitlines():
            if line.startswith("<div"):
                self.assertNotRegex(line, r">\s+<")

    def test_every_picture_is_described(self):
        for tag, attrs in self.page.tags:
            if tag == "img" and "/icon-" not in attrs["src"]:
                self.assertRegex(attrs["alt"], r"\w\w", attrs["src"])          # a button may be called "CV"

    def test_the_note_for_people_who_open_the_file(self):
        self.assertTrue(self.text.startswith("<!-- Made from profile-studio/profile.toml."))

    def test_the_contact_lines_are_real_text(self):
        """Pictures cannot be copied, so the address also stands there as text."""
        mail, page = self.settings["me"]["email"], self.settings["me"]["linkedin"]
        self.assertIn(f"\n**Email:** [{mail}](mailto:{mail})\n", self.text)
        shown = re.search(rf"\n\*\*LinkedIn:\*\* \[(\S+)\]\({re.escape(page)}\)\n", self.text)
        self.assertIn(shown and shown[1], page)

    def test_the_address_stands_right_below_the_email_button(self):
        """In a browser without an email app the button does nothing. The visitor then finds the address there and can copy it."""
        lines = [line for line in self.text.splitlines() if line]
        buttons = next(n for n, line in enumerate(lines) if "button-email" in line)
        self.assertEqual(lines[buttons + 1], f'<p align="center"><samp>{self.settings["me"]["email"]}</samp></p>')


class Table(Case):
    def row(self, **words):
        text = self.good(add(project(**words)))[1]
        return re.search(r"<tr>\n(<td align=\"center\"><a href=\"https://github.com/octocat/next\">.*?)\n</tr>", text, re.S)[1].split("\n")

    def test_the_columns(self):
        """A phone shows the first two at once: the name, and what it does."""
        head = re.search(r"<thead>\n(.*)\n</thead>", check.run()[2])[1]
        self.assertEqual([re.sub("(&nbsp;)+", " ", t).strip() for t in re.findall(r"<th.*?>(.*?)</th>", head)], ["Project", "What it does", "Tech"])
        name, what, tech = self.row(name="Next Project", text="Does things.")
        self.assertIn("<b>Next Project</b>", name)
        self.assertEqual(what, "<td>Does things.</td>")
        self.assertEqual(tech, "<td><code>Python</code> <code>LangChain</code></td>")

    def test_bold_words_and_links(self):
        self.assertEqual(self.row(text="**A co-worker** and [my page](https://example.com/x?a=1&b=2).")[1],
                         '<td><b>A co-&#8288;worker</b> and <a href="https://example.com/x?a=1&amp;b=2">my page</a>.</td>')

    def test_a_link_in_bold_words(self):
        """The invisible joiner that keeps "co-worker" together must not get into the address."""
        self.assertEqual(self.row(text="**[Winner of Code-Day](https://my-app.example.com/a-b)**, a co-op game.")[1],
                         '<td><b><a href="https://my-app.example.com/a-b">Winner of Code-&#8288;Day</a></b>, a co-op game.</td>')

    def test_words_in_brackets_before_a_link(self):
        self.assertEqual(self.row(text="Reads [draft] notes, see [the paper [2]](https://example.com/p).")[1],
                         '<td>Reads [draft] notes, see <a href="https://example.com/p">the paper [2]</a>.</td>')

    def test_a_link_with_brackets_in_it(self):
        self.assertEqual(self.row(text="See [the film](https://en.wikipedia.org/wiki/Dengue_(film)) now.")[1],
                         '<td>See <a href="https://en.wikipedia.org/wiki/Dengue_(film)">the film</a> now.</td>')

    def test_signs_with_a_meaning_in_html(self):
        self.assertEqual(self.row(text="Fast & small: 3 < 5 <script>alert(1)</script>")[1],
                         "<td>Fast &amp; small: 3 &lt; 5 &lt;script&gt;alert(1)&lt;/script&gt;</td>")
        self.assertIn("<b>R&amp;D &lt;Lab&gt;</b>", self.row(name="R&D <Lab>")[0])

    def test_tool_names_stay_in_one_piece(self):
        text = self.good(swap('tech = ["Arduino", "C++"]', 'tech = ["GitHub Actions", "scikit-learn"]'))[1]
        self.assertIn("<code>GitHub&nbsp;Actions</code> <code>scikit-&#8288;learn</code>", text)

    def test_a_tag_under_the_name(self):
        self.assertTrue(self.row(more='tag = "in development"')[0].endswith("<br><i>in development</i></td>"))


class Text(Case):
    def test_quotes_in_a_description(self):
        text = self.good(swap('about = "I build', 'about = "I build \\"small\\" & fast'))[1]
        self.assertIn('I build &quot;small&quot; &amp; fast', text)
        self.assertEqual(Tags(text).wrong, [])

    def test_a_bar_in_the_list_of_objects(self):
        """A bar would start a new column there."""
        self.good(swap('["The antenna", "Radio Lab"]', '["The antenna", "Radio | Lab"]'), "| The antenna | Radio \\| Lab |")

    def test_signs_that_github_would_read_as_a_tag(self):
        """In the text parts of the page: awards, courses, my own lines, the list of objects and the links at the end."""
        page = swap("**First prize**", "**First prize**, R&D <team>")
        page = swap('full = "Intro to Maps"', 'full = "Drawing with <canvas>"', page)
        page = swap('["The antenna", "Radio Lab"]', '["The antenna", "Radio <Lab>"]', page)
        page = swap('name = "Portfolio"', 'name = "Q<A>"', page)
        text = self.good(add('[[sections]]\ntitle = "Talks"\nlines = ["About <b> and [a <i>](https://example.com/?a=1&b=2)"]\n', "[proof]\n", page),
                         "R&amp;D &lt;team&gt;", "[Drawing with &lt;canvas&gt;](", "| Radio &lt;Lab&gt; |", "**Q&lt;A&gt;:** [",
                         "- About &lt;b&gt; and [a &lt;i&gt;](https://example.com/?a=1&amp;b=2)")[1]
        self.assertEqual((Tags(text).wrong, Tags(text).open), ([], []))

    def test_names_with_signs_that_mean_something_in_markdown(self):
        """A lonely bracket would break the link of a course, and stars would disappear."""
        name = "C* and *D* [1 _x_ `y` ~z~ | \\"
        text = self.good(settings(lambda d: (d["more_certificates"][1].update(full=name, issuer=name), d["me"]["links"][0].update(name=name))))[1]
        for start, end in (("- **", ":** ["), (":** [", "](https://www.example.org/verify/4)"), ("\n**", ":** [example.org]")):
            with self.subTest(end):
                found = [part.split(end)[0] for part in text.split(start) if end in part and html.unescape(part.split(end)[0]) == name]
                self.assertEqual(len(found), 1)
                self.assertNotRegex(found[0], r"[*\[\]_`~|\\]")

    def test_how_an_address_is_shown(self):
        old = 'linkedin = "https://www.linkedin.com/in/example"'
        for address, shown in (("https://www.linkedin.com/in/me/", "linkedin.com/in/me"), ("https://linkedin.com/in/me", "linkedin.com/in/me"),
                               ("https://www2.example.com/me", "www2.example.com/me"), ("https://wwwelt.example.com", "wwwelt.example.com")):
            with self.subTest(address):
                self.good(swap(old, f'linkedin = "{address}"'), f"\n**LinkedIn:** [{shown}]({address})\n")

    def test_every_object_in_the_room_is_explained(self):
        d, _, text, _ = check.run()
        rows = re.findall(r"(?m)^\| (.+?) \| (.+?) \|$", text)
        self.assertEqual(rows[1:-1], [tuple(one) for one in d["room"]["objects"]])      # between the title and the window
        self.assertEqual(rows[-1], ("The window", "Colombo, with the Lotus Tower"))

    def test_the_list_of_objects_can_be_left_out(self):
        """Then the room, the email address and everything else stay as they are."""
        text = self.good(PAGE)[1]
        folded = re.search(r"(?s)<details>.*?</details>\n\n?", text)[0]
        self.assertIn("What&#x27;s in the room?", folded)
        self.assertEqual(self.good(swap("[room]\n", "[room]\nexplain = true\n"))[1], text)
        self.assertEqual(self.good(swap("[room]\n", "[room]\nexplain = false\n"))[1], text.replace(folded, ""))

    def test_how_long_a_demo_needs(self):
        """My free servers sleep. The picture and its description say the same, and they do not promise too much."""
        d, pictures, text, _ = check.run()
        drawn = " ".join(words[4] for words in pictures["heading-demos-phone"][0].words)
        self.assertIn("1 to 3 minutes", drawn)
        self.assertIn(f'alt="{drawn.replace("Live demos", "Live demos.")}"', text)

    def test_the_chart_in_words(self):
        """People who cannot see the chart hear the same as the others see, also whether a small number is good."""
        self.good(featured(), "Correct findings, language model alone compared with rules and retrieval: EU: 61% and 92%; Sri Lanka: 48% and 88%. Made-up numbers for this test. ")

    def test_file_names(self):
        for name, file in (("Signal Lab", "signal-lab"), ("C++ & C#", "c-c"), ("  AI/ML -- 2027!", "ai-ml-2027"), ("R2D2", "r2d2")):
            self.assertEqual(readme.slug(name), file)
        self.assertNotEqual(readme.slug("சஃபாரி"), readme.slug("සෆාරි"))
        self.assertEqual(readme.slug("சஃபாரி"), readme.slug("சஃபாரி"))

    def test_a_title_above_lines_of_text(self):
        text = self.good(section('lines = ["one [a](https://example.com)", "two"]\n', "Open source"))[1]
        self.assertIn('heading-open-source-day.svg" width="100%" alt="Open source"></picture></a></div>\n\n- one [a](https://example.com)\n- two\n', text)


class Addresses(Case):
    """Which addresses the link check opens."""

    def test_all_of_them(self):
        found = check.addresses('<a href="https://a.com/?x=1&amp;y=2">a</a> [b](https://b.com) [c](https://c.com/x_(y)) (https://not-a-link.com) [d](mailto:d@d.com)')
        self.assertEqual(found, {"https://a.com/?x=1&amp;y=2", "https://b.com", "https://c.com/x_(y)", "mailto:d@d.com"})

    def test_every_link_of_the_page_is_safe(self):
        for url in check.addresses(check.run()[2]):
            self.assertRegex(url, r"^(https://|mailto:)")


class Preview(Case):
    """The page that build.py --preview opens looks like GitHub."""

    def test_the_few_kinds_of_markdown(self):
        self.assertEqual(preview.html("- **A:** [b](c)\n- d"), '<ul><li><b>A:</b> <a href="c">b</a></li><li>d</li></ul>')
        self.assertEqual(preview.html("| x | y |\n|---|---|\n| 1 | 2 |"), "<table><tr><th>x</th><th>y</th></tr><tr><td>1</td><td>2</td></tr></table>")
        self.assertEqual(preview.html("**Email:** [a](mailto:a)\nmore"), '<p><b>Email:</b> <a href="mailto:a">a</a> more</p>')
        self.assertEqual(preview.html("<!-- note -->\n<div>x</div>"), "<div>x</div>")

    def test_nothing_of_my_page_is_left_in_markdown(self):
        self.assertNotRegex(preview.html(check.run()[2]), r"\*\*|\]\(|(?m:^\|)")

    def test_dark_and_light(self):
        folder = self.folder()
        text = check.run()[2]
        dark, light = (preview.page(text, mode, folder) for mode in (True, False))
        self.assertIn(preview.DARK["back"], dark)
        self.assertIn(preview.LIGHT["back"], light)
        self.assertIn('media="all"', dark)
        self.assertIn('media="not all"', light)
        self.assertNotIn("prefers-color-scheme", dark + light)
        self.assertIn(f'<base href="{folder.as_uri()}/"', dark)

    def test_a_script_in_my_text_cannot_end_the_preview(self):
        self.set(preview.webbrowser, "open", lambda url: None)
        file = self.folder() / "preview.html"
        with quiet():
            preview.show("<p></script><script>alert(1)</script></p>", self.folder(), file)
        self.assertEqual(file.read_text(encoding="utf-8").count("</script>"), 1)
