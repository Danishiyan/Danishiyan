"""Checks the profile before it is written, and explains every problem in plain words.

build.py runs this by itself. To also open every link on the internet:

    python3 profile-studio/check.py --links

My own rules are in rules(). A new rule that a computer can check belongs there, with a test case in cases/.
"""
import json
import os
import re
import subprocess
import time
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import form
from studio import art, icons, letters, palette, posters, readme, room
from studio.cards import SECTIONS, is_file
from studio.colour import contrast
from studio.window import VIEWS

SOURCE = Path(__file__).parent / "profile.toml"
AUTO = Path(__file__).parent / "auto.json"      # what refresh.py found on its daily tour
SIGN = 280      # the widest name that fits on the sign of the phone picture (about 14 letters)
PHOTO = 150     # the biggest photo file, in KB. It is stored in three pictures, so small is better.
MY_PHOTO = "pictures/photo.jpg"     # the file that refresh.py writes when my GitHub photo is new
NO_NUMBER = r'\b(None|nan|inf)\b| d="[^"]*[^MmLlHhVvCcSsQqTtAaZz0-9eE.,+\s"-]'     # in a shape, where only numbers and drawing commands belong

WAKE = (0, 60, 120, 180, 240)       # seconds before each try. A free server needs some minutes to wake up, and refuses when it is asked too often.
ROW = 200       # the longest text in the projects table, in letters: about four lines on a computer
NEVER_WITHOUT = ("about", "links", "projects", "certificates")      # demos, tools, results and featured may be left out
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WEEK = f"week of {form.WEEK}"       # the place in the title of the map where the robot writes the newest week

TEXT_ON = [     # (text colour, background): each pair needs a contrast of at least 4.5 to 1
    *((t, "card") for t in ("ink", "soft", "accent", "good")), ("ink", "chip"), ("on_accent", "accent"), ("sign_ink", "sign"),
    *((f"on_m{i}", f"m{i}") for i in range(4)), *((t, "screen") for t in ("t_ink", "t_feat", "t_fix", "t_test", "t_docs", "t_build")),
]


def settings(source=None):
    """profile.toml as data. Returns (data, problems). source = other text in its place."""
    try:
        source = SOURCE.read_text(encoding="utf-8-sig") if source is None else source      # "sig": some editors add an invisible mark
    except UnicodeDecodeError:
        return None, ["profile.toml is not saved as UTF-8. Save it again with this encoding."]
    except FileNotFoundError:
        return None, ["There is no file profile.toml in the folder profile-studio."]
    while True:
        try:
            d = tomllib.loads(source)
            return d, form.wrong(d, form.FORM)
        except tomllib.TOMLDecodeError as e:
            better = straight(source, str(e))
            if better == source:
                return None, [f"There is a typing mistake: {e}. Check the quotes, commas and brackets there."]
            source = better


def straight(source, mistake):
    """Phones turn "straight" quotes into \u201ccurly\u201d ones. On the line with the mistake they count as normal quotes."""
    lines, at = source.split("\n"), re.search(r"line (\d+)", mistake)
    line = int(at[1]) - 1 if at else -1         # without a number, the mistake is at the end of the file
    lines[line] = re.sub("[\u201c\u201d]", '"', lines[line])
    return "\n".join(lines)


def latest():
    """What refresh.py found. A damaged file counts as no news, and the next tour writes a new one."""
    try:
        news = json.loads(AUTO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {} if form.wrong(news, form.NEWS) else news


def prepare(d, news):
    """Fill in what may be left out, add the news that refresh.py found, and count the live demos."""
    d["me"].setdefault("links", [])
    d["me"].setdefault("awards", [])
    for block in ("sections", "more_certificates", "results", "tools"):
        d.setdefault(block, [])
    for s in d["sections"]:
        s.setdefault("before", "certificates")
    d["style"] = {"colours": "lagoon", "look": "pixel", "font": "friendly", "window": "colombo", "order": list(readme.PARTS), **d.get("style", {})}

    posters.paint(d["projects"])        # before demos leave the page, so that the others keep their colours
    auto = d.get("auto", {})
    if auto.get("commits") and news.get("commits"):
        d["room"]["commits"] = news["commits"]
    if auto.get("forecast") and news.get("forecast"):
        d["map"]["title"] = re.sub(WEEK, f"week of {news['forecast']['week']}", d["map"]["title"])
        d["map"]["cases"] = news["forecast"]["cases"]
    demos = news.get("gone", []) if auto.get("demos") else []        # these do not answer, so they leave the page until they do
    gone = lambda link: any(re.match(re.escape(demo.rstrip("/")) + "([/?#]|$)", link) for demo in demos)      # the demo itself or a page of it
    for p in d["projects"]:
        if gone(p.get("demo", "")):
            del p["demo"]
            p.pop("screen", None)
        if gone(p.get("docs", "")):
            del p["docs"]
    d["featured"]["buttons"] = [b for b in d["featured"]["buttons"] if not gone(b["link"])]
    live, others = sum("demo" in p for p in d["projects"]), [r for r in d["results"] if r["value"] != "demos"]
    if others and not live:
        d["results"] = others           # nobody wants to read "0 live demos"
    for r in d["results"]:
        if r["value"] == "demos":
            r["value"] = str(live)


def run(source=None, news=None):
    """Read profile.toml, draw everything and check it. Returns (words, pictures, README, problems).
    The test cases put other settings and other news in their place."""
    import build
    d, problems = settings(source)
    if problems:
        return None, None, None, problems
    prepare(d, latest() if news is None else news)
    problems = style(d) or words(d) or rules(d)
    if problems:
        return d, None, None, problems
    try:
        pictures = build.pictures(d)
    except build.SameName as e:
        return d, None, None, [str(e)]
    text = readme.write(d)
    return d, pictures, text, [*layout(pictures), *files(pictures), *page(text, pictures), *colours()]


def style(d):
    """The chosen colours, look, font, window and order must exist, and nothing important may be missing."""
    s, out = d["style"], []
    for key, choices in (("colours", palette.THEMES), ("look", palette.LOOKS), ("font", letters.FONTS), ("window", VIEWS)):
        if s[key] not in choices:
            out.append(f"{key} = \"{s[key]}\" does not exist. Choose one of: {', '.join(choices)}.")
    for name in dict.fromkeys(s["order"]):
        if name not in readme.PARTS:
            out.append(f"The order contains \"{name}\". Use only: {', '.join(readme.PARTS)}.")
        elif s["order"].count(name) > 1:
            out.append(f"The order contains \"{name}\" twice.")
    for name in NEVER_WITHOUT:
        if name not in s["order"]:
            out.append(f"The page always needs the part \"{name}\". Add it to the order in [style].")
    for name in ("results", "tools"):
        if name in s["order"] and not d[name]:
            out.append(f"The order contains \"{name}\", but there is no [[{name}]] block.")
    for section in d["sections"]:
        if section["before"] not in s["order"]:
            out.append(f"The section \"{section['title']}\" stands before \"{section['before']}\", which is not in the order in [style].")
    return out


def twice(names):
    """Names that would give two pictures the same file name."""
    files_ = [readme.slug(name) for name in names]
    return dict.fromkeys(name for name, file in zip(names, files_) if files_.count(file) > 1)


def words(d):
    """Words that cannot fit, names that are used twice, and characters we cannot draw."""
    out, f = [], d["featured"]
    if "errors" in f:
        out += [f"The chart on the big card needs {line} = ..." for line in ("chart_title", "chart_note", "model", "block") if line not in f]
        if "baseline" in f and any("baseline" not in e for e in f["errors"]):
            out.append("Every line under errors needs baseline = ..., because the chart compares my model with it.")
        if out:
            return out
        if max(max(e.get("baseline", 0), e["model"]) for e in f["errors"]) > 20 * f["block"]:
            out.append("The bars on the big card are too long. Raise \"block\" until the longest bar has 20 blocks or fewer.")
    for name in twice([p["name"] for p in d["projects"]]):
        out.append(f"There is more than one project called \"{name}\". Give each project its own name.")
    for name in twice([c["title"] for c in d["certificates"]]):
        out.append(f"There is more than one certificate card with the title \"{name}\". Give each card its own title.")
    if len(d["certificates"]) > 9:
        out.append("Use 1 to 9 [[certificates]] cards, and move the others to [[more_certificates]].")
    for names in (["LinkedIn", "Email"] + [b["name"] for b in d["me"]["links"]] + [b["words"] for b in f["buttons"]],
                  ["Projects", "Certificates", "Demos"] + [s["title"] for s in d["sections"]]):
        for name in twice(names):
            out.append(f"There are two buttons or titles called \"{name}\". Give each its own name.")
    missing = sorted({c for c in d["me"]["sign"] if c not in letters.DATA["pixel"]["glyphs"]})
    if missing:
        out.append(f"The sign \"{d['me']['sign']}\" contains {' '.join(missing)}, which the pictures cannot draw. Use plain letters.")
    elif letters.width(d["me"]["sign"], "pixel", 54) > SIGN:
        out.append(f"The sign \"{d['me']['sign']}\" is too long. About 14 letters fit.")
    commits = d["room"]["commits"]
    for c in commits:
        if unknown(c, "mono"):
            out.append(cannot_draw(c, unknown(c, "mono")))
        elif not room.fits(c, wide=True):
            out.append(f"The commit message \"{c}\" is too long for the screen. Use up to 36 letters.")
    if not out and sum(room.fits(c, wide=False) for c in commits) < 3:
        out.append("Add at least 3 short commit messages (up to 32 letters) for the phone picture.")
    for s in d["sections"]:
        out += section(s)
    if out:
        return out
    for p in d["projects"]:
        for line in [p.get(key, "") for key in ("short", "big", "big_words")] + [p["name"]] * bool(p.get("screen")):     # these stand on the demo card
            if unknown(line):
                out.append(cannot_draw(line, unknown(line)))
    if is_file(f["picture"]):
        out += photo(f["picture"])
        if not f.get("picture_words"):
            out.append("Describe the screenshot on the big card for people who cannot see it: picture_words = \"The map page of my app.\"")
    out += steps(f) + [problem for p in d["projects"] if p.get("screen") for problem in screen(p)] + painted([p for p in d["projects"] if p.get("screen")])
    framed = d["room"].get("frame")
    if framed and not any("frame" in a.lower() for a, _ in d["room"]["objects"]):
        out.append("Say what the framed picture stands for: add [\"The framed picture\", \"...\"] to objects in [room].")
    for icon in [p["icon"] for p in d["projects"]] + ([] if is_file(f["picture"]) else [f["picture"]]) + ([framed] if framed else []):
        if icon not in ("auto", *icons.PROJECT) and (icon, f["picture"]) != ("map", "map"):
            out.append(f"There is no icon called \"{icon}\". Choose one of: {', '.join(icons.PROJECT)}, auto.")
    for item in f["buttons"] + f.get("flow", []) + d["me"]["facts"] + d["me"]["links"] + [t for s in d["sections"] for t in s.get("points", [])]:
        if item["icon"] not in icons.SMALL:
            out.append(f"There is no small icon called \"{item['icon']}\". Choose one of: {', '.join(icons.SMALL)}.")
    for item in [d["me"].get("photo"), *(c.get("badge") for c in d["certificates"])]:
        out += photo(item) if item else []

    def walk(value, where):
        if isinstance(value, dict):
            for k, v in value.items():
                if k not in ("link", "full", "linkedin", "email", "awards", "objects", "photo", "badge", "projects", "lines",
                             "proof", "picture", "picture_words", "style", "screen", "screen_phone", "screen_words"):
                    walk(v, f"{where} {k}")
        elif isinstance(value, list):
            for v in value:
                walk(v, where)
        elif isinstance(value, str) and unknown(value):
            out.append(cannot_draw(value, unknown(value)))
    walk(d, "")
    return out


def unknown(words_, *styles):
    """The characters that these letters do not have."""
    known = set.intersection(*(set(letters.DATA[s]["glyphs"]) for s in styles or ("body", "pixel")))
    return sorted(set(words_) - known)


def cannot_draw(words_, bad):
    return f"\"{words_}\" contains {' '.join(bad)}, which the pictures cannot draw. Use plain letters."


def steps(f):
    """The row "how it runs" on the big card."""
    if "flow" not in f and "flow_title" not in f:
        return []
    if not f.get("flow_title") or not 3 <= len(f.get("flow", [])) <= 5:
        return ["The steps on the big card need flow_title = \"...\" and 3 to 5 steps under flow."]
    return []


def screen(p):
    """A project with a screenshot gets a card under "Live demos"."""
    out = []
    if not p.get("demo"):
        out.append(f"\"{p['name']}\" has a screenshot but no demo. Add demo = \"https://...\", because its card opens the app.")
    for line, why in (("big", "the number or word that stands huge on the card"), ("big_words", "what it means, in a few words"),
                      ("short", "one line under the name"), ("screen_words", "what the screenshot shows, for people who cannot see it")):
        if not p.get(line):
            out.append(f"\"{p['name']}\" needs {line} = \"...\": {why}.")
    return out + photo(p["screen"]) + (photo(p["screen_phone"]) if p.get("screen_phone") else [])


def painted(shown):
    """Every demo card has its own colour, as long as there are enough of them."""
    out = [f"\"{p['name']}\": there is no colour called \"{p['colour']}\". Choose one of: {', '.join(posters.COLOURS)}." for p in shown if p["colour"] not in posters.COLOURS]
    used = [p["colour"] for p in shown]
    if not out and len(shown) <= len(posters.COLOURS):
        for name in dict.fromkeys(used):
            if used.count(name) > 1:
                same = " and ".join(f"\"{p['name']}\"" for p in shown if p["colour"] == name)
                out.append(f"The demo cards of {same} have the same colour, {name}. Give each project its own colour; still free: {', '.join(c for c in posters.COLOURS if c not in used)}.")
    return out


def section(s):
    """An extra section needs exactly one kind of content, and all of its parts."""
    kinds = [k for k in ("lines", *SECTIONS) if k in s]
    if len(kinds) != 1:
        return [f"The section \"{s['title']}\" needs exactly one of these lines: lines, {', '.join(SECTIONS)}."]
    out, kind = [], kinds[0]
    if kind == "quote" and not (s.get("by") and s.get("link")):
        out.append(f"The quote in \"{s['title']}\" needs by = \"name, role\" and a link to the place where it can be read.")
    if kind == "picture":
        out += photo(s["picture"])
        if not s.get("picture_words"):
            out.append(f"Describe the picture in \"{s['title']}\" for people who cannot see it: picture_words = \"The map page of my app.\"")
    return out


def says(text, number):
    """Does the text contain this number, and not only a part of another one? "12.1%" does not say 2.1%, 1% or 12."""
    return re.search(r"(?<!\d)(?<!\d[.,])" + re.escape(number) + r"(?!\d|[.,]\d)", text)


def rules(d):
    """My own rules: true, complete, short, and the same everywhere."""
    out, me = [], d["me"]
    texts = " ".join(p["text"] for p in d["projects"])
    for r in d["results"]:
        if "%" in r["value"] and not says(texts, r["value"]):
            out.append(f"The big number {r['value']} ({r['name']}) is in no row of the projects table. "
                       "Check which one is right, and write the same number in both places.")
    for p in d["projects"]:
        plain = re.sub(readme.LINK, r"\1", p["text"].replace("**", ""))
        if len(plain) > ROW:
            out.append(f"The text of \"{p['name']}\" has {len(plain)} letters. Keep it under {ROW}: problem, result, my part.")
        poster = " ".join(p.get(line, "") for line in ("big", "big_words", "short"))
        for number in dict.fromkeys(re.findall(r"\d+(?:[.,]\d+)*%?", poster)):
            if not says(f"{p['text']} {p.get('tag', '')}", number):
                out.append(f"The demo card of \"{p['name']}\" says {number}, but its text does not. "
                           "Check which one is right, and write the same number in both places.")
        if re.search(r"\bteam", p.get("tag", ""), re.I):
            if not re.search(r"\b(I|[Mm]y)\b", p["text"]):
                out.append(f"\"{p['name']}\" is a team project. Say what I did myself, for example \"I built the booking backend\".")
            if p.get("screen") and not re.search(r"\bteam", poster, re.I):
                out.append(f"The demo card of \"{p['name']}\" does not say that a team built it. Write it in short or big_words, for example \"built by a team of 6\".")
        if not p["link"].lower().startswith(f"https://github.com/{me['github']}/".lower()):
            out.append(f"The link of \"{p['name']}\" should open the copy in my own account (github.com/{me['github']}/...).")
    proven = {t for p in d["projects"] for t in p["tech"]} | set(d.get("proof", {}))
    for tool in [t for g in d["tools"] for t in g["items"]]:
        if tool not in proven:
            out.append(f"Nothing proves the tool \"{tool}\". Add it to the tech of a project that uses it, or name the proof under [proof].")
    for c in d["certificates"] + d["more_certificates"]:
        month, _, year = c["date"].partition(" ")
        if month not in MONTHS or not re.fullmatch(r"20\d\d", year):
            out.append(f"Write the date of \"{c['full']}\" like this: Dec 2026.")
    everything = me["awards"] + [f["text"] for f in me["facts"]] + [c["full"] for c in d["certificates"] + d["more_certificates"]]
    for words_ in everything:
        if re.search(r"\b(expir\w*|valid until)\b", words_, re.I):
            out.append(f"\"{words_}\": show only when it was issued, not when it ends.")
    if d.get("auto", {}).get("photo") and me.get("photo", MY_PHOTO) != MY_PHOTO:
        out.append(f"The robot saves my GitHub photo as {MY_PHOTO}. Write photo = \"{MY_PHOTO}\" under [me], or photo = false under [auto].")
    if d.get("auto", {}).get("forecast") and not re.search(WEEK, d["map"]["title"]):
        out.append("The robot writes the newest week into the title of the map, so the title needs these words with any date: "
                   "\"week of 17 Aug 2026\". Or write forecast = false under [auto].")
    if not any(f["icon"] == "bolt" for f in me["facts"]):
        out.append("Say what I am working on now: a fact with icon = \"bolt\".")
    return out


def photo(file):
    """A photo must exist, be a JPG or PNG, and be small."""
    path = art.HOME / file
    there = os.listdir(path.parent) if path.parent.is_dir() else []
    if path.name not in there:          # a Mac would also open photo.jpg as Photo.JPG, but GitHub does not
        close = [name for name in there if name.lower() == path.name.lower()]
        return [f"There is no picture file {file}. " + (f"Small and capital letters count: the file is called {close[0]}." if close
                                                        else "Put it in the folder profile-studio/pictures.")]
    if not path.is_file():
        return [f"{file} is a folder. Write the name of a picture."]
    size = path.stat().st_size / 1024
    if art.photo_kind(path.read_bytes()) is None:
        return [f"{file} is not a JPG or PNG picture. prepare_picture.py makes one."]
    if size > PHOTO:
        return [f"{file} is {size:.0f} KB; use at most {PHOTO} KB. prepare_picture.py makes it smaller."]
    return []


def layout(pictures):
    """No text outside its card, no text on top of other text."""
    out = []
    for name, (picture, _) in pictures.items():
        if name.startswith("room") or name.endswith("-day"):
            continue        # commit messages scroll over each other on purpose; day has the same layout as night
        boxes, edge = picture.words, 3 if name.startswith("heading") and not name.endswith("-phone") else 8       # titles stand directly on the page
        for i, (l, t, r, b, text) in enumerate(boxes):
            if l < edge or t < edge or r > picture.w - edge or b > picture.h - edge:
                out.append(f"\"{text}\" does not fit in the picture {name}. Make it shorter.")
            for l2, t2, r2, b2, other in boxes[i + 1:]:
                if l < r2 - 0.5 and l2 < r - 0.5 and t < b2 - 0.5 and t2 < b - 0.5:
                    out.append(f"\"{text}\" and \"{other}\" overlap in the picture {name}. Make one of them shorter.")
    return out


def files(pictures):
    """Every picture is valid, complete and does not need the internet."""
    out = []
    for name, (picture, title) in pictures.items():
        svg = picture.svg(title)
        try:
            ET.fromstring(svg)
        except ET.ParseError as e:
            out.append(f"The picture {name} is not valid: {e}.")
        body = svg.replace('xmlns="http://www.w3.org/2000/svg"', "")
        body = re.sub(r'href="data:image/(jpeg|png);base64,[A-Za-z0-9+/=]+"', "", body)      # photos stored inside
        if re.search(r"https?:|<script|<foreignObject|@import|@font-face|href=|@\w+@", body):
            out.append(f"The picture {name} contains something that would not load on GitHub.")
        if re.search(NO_NUMBER, re.sub("<title>.*?</title>", "", body)):
            out.append(f"The picture {name} has a shape without its numbers. Something in the drawing code is wrong.")
        if len(svg) > 450_000:
            out.append(f"The picture {name} is too big ({len(svg) // 1000} KB).")
    return out


def page(text, pictures):
    """The README uses every picture once, describes it, and follows the two rules in readme.py."""
    out = []
    used = set(re.findall(rf'(?:src|srcset)="{readme.FOLDER}/([^"]+)\.svg"', text))
    for name in sorted(used - set(pictures)):
        out.append(f"README.md needs the picture {name}, which does not exist.")
    for name in sorted(set(pictures) - used):
        out.append(f"The picture {name} is not used in README.md.")
    for tag in re.findall(r"<img[^>]*>", text):
        if not re.search(r'alt="[^"]+"', tag) and "/icon-" not in tag:      # icons repeat the name beside them
            out.append(f"A picture has no description: {tag}")
    for media in re.findall(r'media="([^"]+)"', text):
        if "prefers-color-scheme" in media and "width" in media:
            out.append("A media query mixes screen width and dark mode.")
    for line in text.splitlines():
        if "<picture>" in line and re.search(r">\s+<", line):
            out.append("There is a space between two pictures in a row.")
    for url in sorted(addresses(text)):
        if not url.startswith(("https://", "mailto:")):
            out.append(f"The link \"{url}\" does not start with https://.")
    return out


def addresses(text):
    return set(re.findall(r'href="([^"]+)"', text)) | {address for _, address in re.findall(readme.LINK, text)}


def colours():
    """Every theme, not only the chosen one."""
    out = []
    for theme in palette.THEMES:
        for p, github in zip(palette.moods({"colours": theme, "look": "pixel"}), ("#0d1117", "#ffffff")):      # titles stand on GitHub's own colour
            for t, back in [*((t, p[b]) for t, b in TEXT_ON), ("accent", github), ("soft", github)]:
                if contrast(p[t], back) < 4.5:
                    out.append(f"{theme}: the colour {t} is hard to read on {back} ({contrast(p[t], back):.1f} to 1, needs 4.5).")
    return out


def outdated(folder, pictures, text):
    """Which files in the repository differ from what profile.toml says?"""
    want = {"README.md": text, **{f"{readme.FOLDER}/{name}.svg": art.svg(title) for name, (art, title) in pictures.items()}}
    have = {"README.md", *(f"{readme.FOLDER}/{p.name}" for p in (folder / readme.FOLDER).glob("*.svg"))}
    different = [f for f, words_ in want.items() if not (folder / f).is_file() or (folder / f).read_text(encoding="utf-8", errors="replace") != words_]
    different += sorted(have - set(want))
    if not different:
        return []
    more = f" and {len(different) - 4} more" if len(different) > 4 else ""
    return [f"The page does not match profile.toml. Different: {', '.join(different[:4])}{more}.",
            "Run  python3 profile-studio/build.py  and commit what it writes. If README.md was changed by hand,",
            "write that change in profile.toml first, because the build overwrites README.md."]


def web(address):
    return address.startswith("https")


def code(url):
    """The status code of a page: 200 is good, 000 or nothing means no answer at all."""
    return subprocess.run(["curl", "-sL", "-m", "90", "-o", os.devnull, "-w", "%{http_code}", "-A", "Mozilla/5.0", url],
                          capture_output=True, text=True).stdout


def asleep(found):
    """No answer, or an error of the server. A free server that sleeps shows a waiting page with the code 503."""
    return found[:1] in "05"


def answers(urls):
    """The status code of each page. Sleeping demos get some time to wake up, all of them at once."""
    found, ask = {}, list(urls)
    for wait in WAKE:
        time.sleep(wait)
        found |= {url: code(url) for url in ask}
        ask = [url for url in ask if asleep(found[url])]
        if not ask:
            break
    return found


def links(d, text):
    """Open every link and return the broken ones.

    My own demos and pages on GitHub must answer. Other sites count as broken only when they say "not found": some never
    answer scripts, and some are down for an hour."""
    mine = {p[k] for p in d["projects"] for k in ("demo", "docs") if p.get(k)} | {b["link"] for b in d["featured"]["buttons"]}
    broken = []
    for url, found in answers(sorted({a.replace("&amp;", "&") for a in addresses(text) if web(a)})).items():
        strict = url in mine or url.startswith("https://github.com/")
        if found[:1] == "2":
            result = "works"
        elif found in ("404", "410") or strict and found not in ("403", "429"):
            result = "BROKEN"
            broken.append(url)
        else:
            result = "open it by hand"
        print(f"{result:16}{found}  {url}")
    return broken


def main(options):
    """Returns 0 when everything is fine, like every command."""
    d, _, text, found = run()
    print("\n".join(found) or "All checks passed.")
    if "--links" in options and not found:
        found = links(d, text)
        print(f"\n{len(found)} broken: {', '.join(found)}" if found else "\nNo broken links.")
    return int(bool(found))


if __name__ == "__main__":
    import sys

    sys.exit(main(sys.argv[1:]))
