"""Future updates, tried out in advance: new projects, certificates, awards, sections and styles."""
import itertools
import json
import re

from common import PAGE, Case, add, choose, exams, featured, project, section, settings, swap
from studio import cards, choices, icons, letters, logos, palette, readme, window

SHOT = 'demo = "https://example.com/"\nscreen = "pictures/photo.jpg"\nscreen_words = "The start page."\nshort = "One line"\nbig = "Maps"\nbig_words = "for everybody"\n'


class Projects(Case):
    def test_new_projects(self):
        self.good(add(project(icon="robot")), "<b>Next Project</b>")
        self.good(add("".join(project(f"Project {n}", link=f"p{n}") for n in range(13))))

    def test_every_project_icon(self):
        for icon in (*icons.PROJECT, "auto"):
            with self.subTest(icon):
                self.good(add(project(icon=icon)))

    def test_a_project_goes_live(self):
        text = self.good(add(project(more='demo = "https://example.com/"\n')), '<a href="https://example.com/">Live demo</a>')[1]
        self.assertNotIn("demo-next-project", text)     # a card needs a screenshot
        text = self.good(add(project(more=SHOT + 'docs = "https://example.com/docs"\n')), "Screenshot: The start page.",
                         '<a href="https://example.com/">Live demo</a> · <a href="https://example.com/docs">API docs</a>')[1]
        self.assertIn('demo-next-project-day.svg" width="100%"', text)      # an odd card at the end gets the whole row

    def test_any_number_of_live_demos(self):
        for count in range(6):
            d = settings()
            shown = next(p for p in d["projects"] if p.get("screen"))
            apps = [{**shown, "name": f"App {n}", "colour": ""} for n in range(count)]
            d["projects"] = [{k: v for k, v in p.items() if not k.startswith("screen")} for p in d["projects"]] + apps
            with self.subTest(count):
                pictures, text = self.good(d)
                self.assertEqual("heading-demos-night" in pictures, count > 0)
                shares = re.findall(r'demo-app-\d-day\.svg" width="([\d.]+)%"', text)
                self.assertEqual(shares, ["49.9"] * (count - count % 2) + ["100"] * (count % 2))

    def test_what_a_demo_card_needs(self):
        self.refused(add(project(more=SHOT.replace('demo = "https://example.com/"\n', ""))), "a screenshot but no demo")
        for line in ("short", "big", "big_words"):
            self.refused(add(project(more=re.sub(rf'(?m)^{line} = .*\n', "", SHOT))), f"needs {line}")
        self.refused(add(project(more=SHOT.replace('screen_words = "The start page."\n', ""))), "needs screen_words")
        self.refused(add(project(more=SHOT.replace("photo.jpg", "none.jpg"))), "no picture file")
        self.refused(add(project(more=SHOT + 'screen_phone = "pictures/none.jpg"\n')), "no picture file")
        self.refused(re.sub('short = ".+?"', f'short = "{"too many words " * 6}"', PAGE, count=1), "Make it shorter")

    def test_the_live_demos_are_counted(self):
        strip = choose(order=["about", "links", "results", "projects", "certificates"])
        demos = PAGE.count("\ndemo = ")
        self.good(strip, f"Live demos: {demos},")
        self.good(add(project(more='demo = "https://example.com/"\n'), text=strip), f"Live demos: {demos + 1},")

    def test_a_new_order_of_projects(self):
        blocks = re.findall(r"\[\[projects\]\]\n.*?\n\n", PAGE, re.S)
        text = self.good(PAGE.replace("".join(blocks), "".join(reversed(blocks))))[1]
        names = [re.search('name = "(.+?)"', b)[1] for b in reversed(blocks)]
        self.assertEqual(re.findall(r"<br><b>(.+?)</b></a>", text), names)


class BigCard(Case):
    def test_another_featured_project(self):
        self.good(featured(), "Featured project: Rule Finder", "61% and 92%")

    def test_a_chart_without_a_simple_method(self):
        only_mine = featured('baseline = "Language model alone"\n', "").replace("baseline = 61, ", "").replace("baseline = 48, ", "")
        text = self.good(only_mine, "EU: 92%")[1]
        self.assertNotIn("61%", text)

    def test_without_a_chart(self):
        self.good(re.sub(r"\nchart_title = .*?\]\n(?=buttons)", "\n", featured(), flags=re.S))

    def test_a_chart_that_is_not_complete(self):
        for line in ("chart_title", "chart_note", "model", "block"):
            with self.subTest(line):
                self.refused(re.sub(rf"(?m)^{line} = .*\n", "", featured()), line)
        self.refused(featured("baseline = 61, ", ""), "baseline")

    def test_bars_that_are_too_long(self):
        self.refused(featured("block = 5", "block = 4.5"), "bars on the big card are too long")          # 92 / 4.5 = 20.4 blocks
        self.good(featured("block = 5", "block = 10"))

    def test_the_longest_bars_fit_on_a_phone(self):
        """20 blocks are allowed, so they must fit in every font, with long labels and with long numbers."""
        for font in letters.FONTS:
            for old, new in (("block = 5", "block = 4.6"), ("model = 92", "model = 1234.5"), ("model = 92", "model = 0")):
                page = featured(old, new).replace("block = 5", "block = 61.8" if "1234.5" in new else "block = 5")
                with self.subTest(font=font, new=new):
                    self.good(choose(page, font=font))
        self.good(featured("baseline = 61, model = 92", "baseline = 0, model = 0").replace("baseline = 48, model = 88", "baseline = 0, model = 0"), "EU: 0% and 0%")

    def test_how_it_runs(self):
        step = '{ icon = "server", name = "API", note = "answers questions" }'
        flow = lambda n: featured("buttons = [", f'flow_title = "How it runs"\nflow = [ {", ".join([step] * n)} ]\nbuttons = [')
        for n in (3, 4, 5):
            self.good(flow(n), "How it runs: API, answers questions;")
        for n in (1, 2, 6):
            self.refused(flow(n), "3 to 5 steps")
        self.refused(featured("buttons = [", f"flow = [ {step}, {step}, {step} ]\nbuttons = ["), "flow_title")
        self.refused(featured("buttons = [", 'flow_title = "How it runs"\nbuttons = ['), "3 to 5 steps")
        self.refused(flow(3).replace(', note = "answers questions" }, {', " }, {", 1), "note")

    def test_a_real_screenshot(self):
        shot = 'picture = "pictures/photo.jpg"\npicture_words = "The start page."'
        self.good(featured('picture = "scales"', shot), "Screenshot: The start page.")
        self.refused(featured('picture = "scales"', 'picture = "pictures/photo.jpg"'), "Describe the screenshot")
        self.refused(featured('picture = "scales"', 'picture = "pictures/none.jpg"'), "no picture file")
        self.refused(featured('picture = "scales"', 'picture = "app.jpg"'), "[featured]: picture must be a file in the folder pictures")
        self.refused(featured('picture = "scales"', 'picture = "banana"'), "no icon called")


class Certificates(Case):
    def test_how_the_cards_stand(self):
        """Two or three in a row, never one alone below others."""
        self.assertEqual([cards.rows_of(n) for n in range(1, 10)],
                         [[1], [2], [3], [2, 2], [3, 2], [3, 3], [3, 2, 2], [3, 3, 2], [3, 3, 3]])

    def test_one_to_nine_exams(self):
        d = settings()
        for count in range(1, 10):
            with self.subTest(count):
                few = settings()
                few["certificates"] = [{**d["certificates"][0], "title": f"Exam {n}"} for n in range(count)]
                pictures, text = self.good(few)
                self.assertEqual(text.count("Verify."), count)
        self.refused(exams(8), "1 to 9")
        self.refused(settings(lambda d: d.update(certificates=[])), "certificates")

    def test_a_long_name_of_an_issuer(self):
        """It fits in every font, also when three cards stand in a row."""
        for font, issuer in itertools.product(letters.FONTS, ("Oracle", "Google Cloud", "Linux Foundation", "Amazon Web Services")):
            with self.subTest(font=font, issuer=issuer):
                d = settings()
                d["style"]["font"] = font
                d["certificates"] = [{**d["certificates"][0], "title": f"Practitioner {n}", "issuer": issuer} for n in range(3)]
                self.good(d)

    def test_every_exam_hangs_a_medal_in_the_room(self):
        rooms = [self.good(exams(new))[0]["room-night"][0].svg("") for new in range(4)]
        self.assertEqual(len(set(rooms)), 4)

    def test_an_exam_with_and_without_its_badge(self):
        pictures, _ = self.good(exams(1))
        self.assertIn("data:image/png", pictures["certificate-cloud-basics-day"][0].svg(""))
        self.assertNotIn("data:image", pictures["certificate-cloud-exam-0-day"][0].svg(""))      # a drawn medal

    def test_more_certificates_keep_their_exact_order(self):
        new = '[[more_certificates]]\nfull = "{}"\nissuer = "{}"\ndate = "Jan 2027"\nlink = "https://example.com/{}"\n\n'
        text = self.good(add(new.format("One", "A", 1) + new.format("Two", "B", 2) + new.format("Three", "B", 3) + new.format("Four", "A", 4), "[[more_certificates]]"))[1]
        lines = [line for line in text[text.index("heading-certificates"):].splitlines() if line.startswith("- **")]
        self.assertEqual(lines[1:4], ["- **A:** [One](https://example.com/1) (Jan 2027)",
                                      "- **B:** [Two](https://example.com/2) (Jan 2027) · [Three](https://example.com/3) (Jan 2027)",
                                      "- **A:** [Four](https://example.com/4) (Jan 2027)"])


class AboutMe(Case):
    def test_an_award(self):
        self.good(swap("awards = [", 'awards = [\n  "**Winner**, a hackathon, Colombo, Mar 2027",'), "- **Award:** **Winner**")

    def test_one_more_button(self):
        self.good(PAGE, "button-portfolio-day.svg", "**Portfolio:** [example.org](https://www.example.org/)")
        button = '[[me.links]]\nname = "Blog"\nicon = "page"\nlink = "https://blog.example.org/"\n\n'
        self.good(add(button, "[[results]]"), "button-portfolio-day.svg", "button-blog-day.svg", "**Blog:** [blog.example.org](https://blog.example.org/)")

    def test_an_internship(self):
        without = re.sub("(?m)^status = .*\n", "", PAGE)
        self.assertNotIn("Open to", self.good(without)[1])
        self.good(swap('  { icon = "bolt"', '  { icon = "work", text = "AI/ML intern at a company with a long name in Colombo, June to August 2027" },\n  { icon = "bolt"', without),
                  "AI/ML intern at a company")

    def test_a_new_email_reaches_every_place(self):
        old = re.search('email = "(.+?)"', PAGE)[1]
        text = self.good(swap(old, "new@example.com"))[1]
        self.assertNotIn(old, text)
        self.assertEqual(text.count("mailto:new@example.com"), 2)
        self.assertEqual(text.count("<samp>new@example.com</samp>"), 1)

    def test_without_a_photo(self):
        pictures, _ = self.good(swap('photo = "pictures/photo.jpg"', ""))
        self.assertNotIn("data:image", pictures["about-day"][0].svg(""))

    def test_the_photo_file_that_the_robot_writes(self):
        """It saves my GitHub photo as pictures/photo.jpg. Another file in the settings would hide every new photo."""
        other = swap('photo = "pictures/photo.jpg"', 'photo = "pictures/trips.jpg"')
        self.refused(other, "pictures/photo.jpg", "photo = false")
        self.good(swap("photo = true", "photo = false", other))

    def test_long_words(self):
        self.good(swap("run them in the cloud.", "run them in the cloud. I look for work from June 2027, in Sri Lanka or remote, "
                       "and I like public health problems with real local data."))
        self.good(swap('"pytest"]', '"pytest", "LangChain", "pgvector", "Kubernetes", "Terraform"]').replace("[proof]\n", (
            '[proof]\nLangChain = "x"\npgvector = "x"\nKubernetes = "x"\nTerraform = "x"\n')))
        self.refused(swap('sign = "', 'sign = "Doctor '), "too long")

    def test_a_framed_picture_for_the_next_project(self):
        with_it, _ = self.good(PAGE, "| The framed robot | my next project |")
        not_explained = swap('  ["The framed robot", "my next project"],\n', "")
        self.refused(not_explained, "framed picture")
        without, _ = self.good(swap('frame = "robot"\n', "", not_explained))
        self.assertNotEqual(with_it["room-day"][0].svg(""), without["room-day"][0].svg(""))
        self.refused(swap('frame = "robot"', 'frame = "banana"'), "no icon called")


class Sections(Case):
    """Anything new is one block."""

    def test_every_kind(self):
        """The example has one of each."""
        pictures, text = self.good(PAGE)
        for name in ("heading-pull-requests", "section-dates", "section-habits", "section-kind-words", "section-my-desk"):
            self.assertIn(name + "-day", pictures)
        self.assertEqual({cards.drawn(s) for s in settings()["sections"]}, {None, *cards.SECTIONS})

    def test_a_wide_picture_without_a_sentence(self):
        less, more = (self.good(page)[0]["section-my-desk-day"][0].h for page in (swap('text = "This is where it all happens."\n', ""), PAGE))
        self.assertLess(less, more)

    def test_where_a_section_stands(self):
        lines = 'lines = ["**project:** [a fix](https://github.com/a/b/pull/1)"]\n'
        text = self.good(section(lines), "- **project:** [a fix](https://github.com/a/b/pull/1)")[1]
        self.assertLess(text.index("heading-projects"), text.index("heading-new"))
        self.assertLess(text.index("heading-new"), text.index("heading-certificates"))
        text = self.good(section(lines + 'before = "projects"\n'))[1]
        self.assertLess(text.index("heading-new"), text.index("heading-projects"))

    def test_messages(self):
        for lines, message in [
            ("", "exactly one of these lines"),
            ('lines = ["a"]\nquote = "b"\n', "exactly one of these lines"),
            ('quote = "Good work."\nby = "Somebody"\n', "a link to the place"),
            ('quote = "Good work."\nlink = "https://example.com"\n', 'by = "name, role"'),
            ('points = [ { icon = "star" } ]\n', "text"),
            ('points = [ { icon = "banana", text = "a" } ]\n', "no small icon called"),
            ('timeline = [ { date = "Now" } ]\n', "text"),
            ('picture = "pictures/photo.jpg"\n', "Describe the picture"),
            ('picture = "pictures/none.jpg"\n', "no picture file"),
            ('timeline = [ { date = "Now", text = "🚀" } ]\n', "cannot draw"),
        ]:
            with self.subTest(message):
                self.refused(section(lines), message)

    def test_the_words_for_people_who_cannot_see_the_picture(self):
        for lines, words in [
            ('points = [ { icon = "star", text = "First" }, { icon = "work", text = "Second." } ]\n', "New. First. Second."),
            ('timeline = [ { date = "Jun 2025", text = "Start" }, { date = "Now", text = "Work." } ]\n', "New. Jun 2025: Start. Now: Work."),
            ('quote = "Good work."\nby = "A. B., lecturer"\nlink = "https://example.com"\n', "New. “Good work.” A. B., lecturer"),
            ('picture = "pictures/photo.jpg"\npicture_words = "My desk."\ntext = "Tidy today."\n', "New. My desk. Tidy today."),
        ]:
            with self.subTest(words):
                self.good(section(lines), f'alt="{words}"')


class Styles(Case):
    """Every colour, look, font, window and order gives a complete page that is easy to read."""

    def test_every_choice(self):
        for key, names in (("colours", palette.THEMES), ("window", window.VIEWS)):
            for name in names:
                with self.subTest(name):
                    self.good(choose(**{key: name}))
        for look, font in itertools.product(palette.LOOKS, letters.FONTS):
            with self.subTest(look=look, font=font):
                self.good(choose(look=look, font=font))

    def test_the_ready_styles(self):
        rooms = [self.good(choose(**style))[0]["room-day"][0].svg("") for style in choices.READY.values()]
        self.assertEqual(len(set(rooms)), len(choices.READY))

    def test_without_the_style_block(self):
        self.good(settings(lambda d: d.pop("style")))

    def test_every_order(self):
        """The four parts that must stay, in all 24 orders; then the parts that may be left out, one by one."""
        needed = ["about", "links", "projects", "certificates"]
        place = {"about": "about-day", "links": "button-linkedin-day", "projects": "heading-projects-day", "certificates": "heading-certificates-day",
                 "demos": "heading-demos-day", "tools": "tools-day", "results": "results-day", "featured": "button-code-day"}
        for order in [*itertools.permutations(needed), *([*needed, part] for part in ("demos", "tools", "results", "featured")), tuple(readme.PARTS)]:
            with self.subTest(order):
                text = self.good(choose(order=list(order)))[1]
                spots = [text.index(place[part]) for part in order]
                self.assertEqual(spots, sorted(spots))
                self.assertEqual({part for part in place if place[part] in text}, set(order))

    def test_the_window_is_explained(self):
        self.good(choose(window="hills"), "| The window | the Nine Arch Bridge near Ella |")

    def test_the_page_with_all_choices_shows_every_look(self):
        self.assertEqual(list(choices.LOOKS), list(palette.LOOKS))


class Rules(Case):
    """What my own rules forbid."""

    def test_the_same_number_everywhere(self):
        number = re.search(r'value = "([\d.]+%)"', PAGE)[1]
        self.refused(swap(f'value = "{number}"', 'value = "99.9%"'), "is in no row of the projects table")
        self.refused(swap(f'value = "{number}"', f'value = "{number[1:]}"'), "is in no row of the projects table")          # 2% is not 12%
        for words in ("9%,99.9% and 5%", "(99.9%)", "from 1 to 99.9%"):
            with self.subTest(words):
                self.good(swap(f'value = "{number}"', 'value = "99.9%"', add(project(text=words))))
        for words in ("199.9%", "1.99.9%", "1,99.9%"):
            with self.subTest(words):
                self.refused(swap(f'value = "{number}"', 'value = "99.9%"', add(project(text=words))), "99.9%")

    def test_the_same_number_on_the_demo_card(self):
        """New results are written in the row. The line under the picture must not keep the old number."""
        page = swap('short = "Team of 4. I built the map and the booking part"', 'short = "30% faster booking for a team"')
        self.good(swap("**I built** the map", "30% faster booking. **I built** the map", page))
        self.refused(swap("**I built** the map", "35% faster booking. **I built** the map", page), "Trip Planner", "says 30%,")

    def test_the_date_of_the_map_follows_the_robot(self):
        """It writes the new week behind the words "week of". Without them, an old date would stand above new numbers."""
        old = 'title = "Example forecast, week of 17 Aug 2026"'
        for title in ("Forecast for 17 August", "Forecast, week of August", "Week of 17 Aug 2026"):
            self.refused(swap(old, f'title = "{title}"'), "week of", "forecast = false")
        self.good(swap(old, 'title = "Forecast for 17 August"', re.sub(r"(?m)^forecast = .*$", "forecast = false", PAGE)))

    def test_team_projects_say_what_i_did(self):
        for tag in ("team of 4", "Team of 4", "TEAM project"):
            self.refused(add(project(more=f'tag = "{tag}"')), "is a team project")
        for text in ("I built the API of a small shop.", "A small shop. My part was the API."):
            self.good(add(project(text=text, more='tag = "team of 4"')))
        self.good(add(project(more='tag = "Steam game"')))         # another word

    def test_short_rows(self):
        self.good(add(project(text="a" * 195 + " **b** [c](https://example.com/a-long-address)")))       # only visible letters count
        self.refused(add(project(text="Too long. " * 30)), "Keep it under")

    def test_links_open_my_own_copy(self):
        self.good(swap("https://github.com/octocat/radio-lab", "https://github.com/OctoCat/radio-lab"))         # the same page for GitHub
        self.refused(swap("https://github.com/octocat/radio-lab", "https://github.com/someone/radio-lab"), "my own account")

    def test_tools_need_proof(self):
        self.refused(swap('"pytest"]', '"pytest", "Kubernetes"]'), 'Nothing proves the tool "Kubernetes"')

    def test_certificates_show_only_the_month(self):
        for wrong in ("2026-12", "December 2026", "Dec 26", "Dec"):
            with self.subTest(wrong):
                self.refused(swap('date = "Dec 2026"', f'date = "{wrong}"'), "like this: Dec 2026")
        for words in ("expires Nov 2028", "expiry 2028", "Valid until 2028"):
            with self.subTest(words):
                self.refused(swap('First prize at a school fair"', f'{words}"'), "show only when it was issued")

    def test_what_i_am_working_on_now(self):
        self.refused(swap('icon = "bolt"', 'icon = "star"'), "working on now")


class Logos(Case):
    def test_common_tools_have_a_logo(self):
        tools = ("Python", "PyTorch", "scikit-learn", "pandas", "NumPy", "Matplotlib", "FastAPI", "Docker", "GitHub Actions", "MLflow", "pytest", "Oracle Cloud (OCI)", "Render",
                 "SQL", "Java", "Spring Boot", "Git", "AWS", "Azure", "Google Cloud", "Kubernetes", "TensorFlow", "Hugging Face", "LangChain", "PostgreSQL", "React", "JavaScript")
        self.assertEqual([t for t in tools if logos.key(t) not in logos.SHAPES and logos.key(t) not in logos.PLAIN], [])

    def test_other_ways_to_write_a_tool(self):
        for name, used in (("AWS", "amazonwebservices"), ("Next.js", "nextdotjs"), ("Postgres", "postgresql"), ("C++", "cplusplus"), ("Oracle Cloud (OCI)", "oracle")):
            self.assertEqual(logos.key(name), used)
        self.assertTrue(set(logos.ALIAS.values()) <= set(logos.SHAPES) and set(logos.PLAIN.values()) <= set(icons.SMALL))

    def test_a_part_of_a_product(self):
        """"AWS Lambda" has no logo of its own, so it gets the one of AWS."""
        for name, used in (("ONNX Runtime", "onnx"), ("AWS Lambda", "amazonwebservices"), ("Amazon Bedrock", "amazonwebservices"), ("Azure OpenAI", "azure"),
                           ("Google Cloud Run", "googlecloud"), ("Docker Compose", "docker"), ("Hugging Face Hub", "huggingface"), ("SQL Server Express", "microsoftsqlserver")):
            with self.subTest(name):
                self.assertEqual(logos.key(name), used)
        for name in ("Zorglub Docker", "Reactive Streams", "Gitea", "Javalin"):         # these only look similar
            with self.subTest(name):
                self.assertNotIn(logos.key(name), logos.SHAPES)

    def test_a_tool_without_a_logo(self):
        """It gets a label without a picture."""
        with_it = json.dumps([*settings()["tools"][0]["items"], "Zorglub"])
        old = re.search(r'(?m)^items = (\["Python".*\])$', PAGE)[1]
        self.good(swap(old, with_it).replace("[proof]\n", '[proof]\nZorglub = "x"\n'), "Zorglub")
