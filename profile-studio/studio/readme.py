"""Writes README.md. GitHub removes all styling from a README, so the layout uses only
plain HTML that GitHub documents: <div align>, <a>, <picture> and <img width>.

Three rules keep it working for every visitor:
1. A picture never mixes the screen width and the dark setting in one media query.
   GitHub rewrites queries that mention the colour scheme when a visitor has fixed a
   light or dark theme, and a mixed query would then show the phone picture on a big screen.
2. That is why narrow screens always get the night version. (A picture could also switch by
   itself, but Safari then shows some cards in day and others in night colours.)
   So on a phone nothing may stand directly on the page, which can be white.
3. There is no space or line break between pictures of one row. It would show up as a gap
   and push the last picture to the next line.
"""
import hashlib
import re
import unicodedata
from html import escape
from itertools import groupby

from .cards import drawn, is_file, rows_of
from .room import whole
from .window import VIEWS

FOLDER = "assets/pixel"
PARTS = ("about", "links", "demos", "tools", "results", "featured", "projects", "certificates")      # everything below the room
# Narrow README column: phones, and tablets where the profile sidebar takes the space.
PHONE = ("(max-width: 640px)", "(min-width: 768px) and (max-width: 980px)")
LINK = r"\[((?:[^\[\]]|\[[^\[\]]*\])+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)"      # [words](address); both may have a pair of their brackets inside
WAITING = "Click a picture to open the app. Some need 1 to 3 minutes to wake up."
COMMENT = "<!-- Made from profile-studio/profile.toml. Change the words there and run build.py; edits made here are overwritten. -->\n"


def picture(name, alt, width=""):
    """width is a share of the README column; without it the picture keeps its own size (buttons)."""
    src = f"{FOLDER}/{name}"
    narrow = "phone" if width else "night"
    out = "<picture>" + "".join(f'<source media="{m}" srcset="{src}-{narrow}.svg">' for m in PHONE)
    out += f'<source media="(prefers-color-scheme: dark)" srcset="{src}-night.svg">'
    size = f' width="{width}"' if width else ""
    return out + f'<img src="{src}-day.svg"{size} alt="{escape(alt, quote=True)}"></picture>'


def link(url, inside):
    return f'<a href="{escape(url, quote=True)}">{inside}</a>'


def row(*items):
    return '<div align="center">' + "".join(items) + "</div>\n"


def slug(words):
    """A plain file name. Words with letters of another alphabet also get a short number, so that two of them stay different."""
    plain = re.findall("[a-z0-9]+", words.lower())
    if not plain or any(ord(ch) > 127 and unicodedata.category(ch)[0] in "LMNS" for ch in words):
        plain.append(hashlib.sha256(words.encode()).hexdigest()[:6])
    return "-".join(plain)


def details(title, body):
    return f"<details>\n<summary><b>{escape(title)}</b></summary>\n<br>\n\n{body}\n\n</details>\n"


def plain(words):
    """Words for a part of the page that is markdown. GitHub would read "<canvas>" as a tag and show nothing."""
    return escape(words, quote=False)


def exact(name):
    """A name for the same parts. Every sign is shown as it is: a star makes nothing bold, and a lonely [ breaks no link."""
    return re.sub(r"[*_`~|\[\]\\]", lambda sign: f"&#{ord(sign[0])};", plain(name))


def rich(words):
    """**bold** and [text](address) as HTML, because markdown does not work inside an HTML table.
    A hyphen in bold words never breaks the line ("co-wrote" stays together); the ones in an address stay as they are."""
    out = re.sub(LINK, r'<a href="\2">\1</a>', plain(words))
    together = lambda m: re.sub("<.*?>|-", lambda part: part[0] + "&#8288;" * (part[0] == "-"), m[1])
    return re.sub(r"\*\*(.+?)\*\*", lambda m: f"<b>{together(m)}</b>", out)


def icon(p):
    src = f"{FOLDER}/icon-{slug(p['name'])}"
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{src}-night.svg">'
            f'<img src="{src}-day.svg" width="40" alt=""></picture>')


def project_cell(p):
    """Icon and name (both open the code), links to try it, and a small tag such as "team of 6"."""
    lines = [link(p["link"], f"{icon(p)}<br><b>{escape(p['name'])}</b>")]
    try_it = [link(p[key], words) for key, words in (("demo", "Live demo"), ("docs", "API docs")) if p.get(key)]
    if try_it:
        lines.append(" · ".join(try_it))
    if p.get("tag"):
        lines.append(f"<i>{escape(p['tag'])}</i>")
    return f'<td align="center">{"<br>".join(lines)}</td>'


def tech_cell(p):
    """Every tool as its own label. A fixed space (&nbsp;) and an invisible joiner (&#8288;) keep names like
    "GitHub Actions" and "scikit-learn" in one piece. Searching the page still finds them."""
    one = lambda t: escape(t).replace(" ", "&nbsp;").replace("-", "-&#8288;")
    return "<td>" + " ".join(f"<code>{one(t)}</code>" for t in p["tech"]) + "</td>"


def table(projects):
    """The projects as real text: visitors can search it, copy it and open every link.

    What it does stands next to the name, because a phone shows only the first two columns at once
    (the tools are one swipe away, and also on the card "Tech stack").
    The spaces around the titles are fixed (&nbsp;). They stop phones from squeezing a column too much."""
    def title(words, width, spaces=0):
        pad = "&nbsp;" * spaces
        return f'<th width="{width}">{pad}{words.replace(" ", "&nbsp;")}{pad}</th>'

    head = "<tr>" + title("Project", 206) + title("What it does", 414, 6) + title("Tech", 226, 11) + "</tr>"
    rows = [f"<tr>\n{project_cell(p)}\n<td>{rich(p['text'])}</td>\n{tech_cell(p)}\n</tr>" for p in projects]
    return "\n".join(["<table>", "<thead>", head, "</thead>", "<tbody>", *rows, "</tbody>", "</table>"]) + "\n"


def certificate_rows(items):
    """The cards, two or three in a row. Returns [(card, place in the row, cards in the row)]."""
    out, i = [], 0
    for across in rows_of(len(items)):
        out += [(items[i + place], place, across) for place in range(across)]
        i += across
    return out


def certificate_lines(items):
    """The other certificates in their exact order. Neighbours from one issuer share a line."""
    return [f"- **{exact(issuer)}:** " + " · ".join(f"[{exact(c['full'])}]({c['link']}) ({c['date']})" for c in group)
            for issuer, group in groupby(items, key=lambda c: c["issuer"])]


def live(d):
    """The projects with a running app and a picture of it."""
    return [p for p in d["projects"] if p.get("demo") and p.get("screen")]


def demo_rows(items):
    """The demo cards, two in a row; an odd one at the end gets the whole row. Returns [(project, place, cards in the row)]."""
    return [(p, i % 2, 1 if i == len(items) - 1 and i % 2 == 0 else 2) for i, p in enumerate(items)]


def chart_words(f):
    """The chart in words, for visitors who cannot see it."""
    unit, note = f.get("unit", ""), f". {f['chart_note'].rstrip('.')}. "
    if "baseline" not in f:
        return f"{f['chart_title']}: " + "; ".join(f"{e['label']}: {e['model']}{unit}" for e in f["errors"]) + note
    return (f"{f['chart_title']}, {f['baseline'].lower()} compared with {f['model'].lower()}: "
            + "; ".join(f"{e['label']}: {e['baseline']}{unit} and {e['model']}{unit}" for e in f["errors"]) + note)


def featured_words(d):
    """The big card in words, for visitors who cannot see it."""
    f = d["featured"]
    out = f"Featured project: {f['name']}. {f['text']} "
    if "errors" in f:
        out += chart_words(f)
    if f["picture"] == "map":
        cases = d["map"]["cases"]
        top = sorted(cases, key=cases.get, reverse=True)[:2]
        out += f"{d['map']['title']}: highest in {top[0]} ({whole(cases[top[0]])}) and {top[1]} ({whole(cases[top[1]])}). "
    if is_file(f["picture"]):
        out += f"Screenshot: {f['picture_words']} "
    if f.get("flow"):
        out += f"{f['flow_title']}: " + "; ".join(f"{step['name']}, {step['note']}" for step in f["flow"]) + ". "
    return f"{out}{f['note']} Built with {', '.join(f['tech'])}."


def section_words(s):
    """A drawn section in words, for visitors who cannot see it."""
    kind = drawn(s)
    if kind == "points":
        words = " ".join(t["text"].rstrip(".") + "." for t in s["points"])
    elif kind == "timeline":
        words = " ".join(f"{t['date']}: {t['text'].rstrip('.')}." for t in s["timeline"])
    elif kind == "quote":
        words = f"\u201c{s['quote']}\u201d {s['by']}"
    else:
        words = f"{s['picture_words']} {s.get('text', '')}".strip()
    return f"{s['title']}. {words}"


def write(d):
    me, f = d["me"], d["featured"]
    repos = f"https://github.com/{me['github']}?tab=repositories"
    card = lambda url, name, words: row(link(url, picture(name, words, "100%")))

    parts = {
        "about": [card(me["linkedin"], "about", f"About {me['name']}. {me['role']}. "
                       + (f"{me['status']}. " if me.get("status") else "") + f"{me['about']} " + " ".join(fact["text"].rstrip(".") + "." for fact in me["facts"]))],
        "links": [row(link(me["linkedin"], picture("button-linkedin", "LinkedIn")),
                      link("mailto:" + me["email"], picture("button-email", "Email")),
                      *(link(b["link"], picture("button-" + slug(b["name"]), b["name"])) for b in me["links"])),
                  # In a browser without an email app the button does nothing. So the address stands here to be copied.
                  f'<p align="center"><samp>{me["email"]}</samp></p>\n'],
        "demos": [card(repos, "heading-demos", f"Live demos. {WAITING}"),
                  row(*(link(p["demo"], picture("demo-" + slug(p["name"]), f"{p['name']}, live demo. {p['big']}: {p['big_words']}. {p['short']}. Screenshot: {p['screen_words']}",
                                                "100%" if across == 1 else "49.9%")) for p, _, across in demo_rows(live(d))))] if live(d) else [],
        "tools": [card(repos, "tools", "Tech stack. " + " ".join(f"{g['name']}: {', '.join(g['items'])}." for g in d["tools"]))],
        "results": [card(repos, "results", "Results. " + " ".join(
            f"{r['name']}: {r['value']}, {r['note']}." for r in d["results"]))],
        "featured": [card(f["link"], slug(f["name"]), featured_words(d)),
                     *([row(*(link(b["link"], picture("button-" + slug(b["words"]), b["words"])) for b in f["buttons"]))] if f["buttons"] else [])],
        "projects": [card(repos, "heading-projects", "Projects"), table(d["projects"])],
        "certificates": [
            card(me["linkedin"], "heading-certificates", "Certificates and awards"),
            row(*(link(c["link"], picture("certificate-" + slug(c["title"]), f"{c['full']}, {c['issuer']}, {c['date']}. Verify.",
                                          "33.3%" if across == 3 else "49.9%"))
                  for c, _, across in certificate_rows(d["certificates"]))),
            "\n".join([*(f"- **Award:** {plain(award)}" for award in me["awards"]), *certificate_lines(d["more_certificates"])]) + "\n"],
    }

    out = [COMMENT, card(repos, "room", (
        f"Pixel-art room with a sign that reads {me['sign']}. One screen scrolls real commit messages, a second shows a dengue "
        "forecast map of Sri Lanka, and a leopard rests on the floor."))]
    for name in d["style"]["order"]:
        for s in d["sections"]:
            if s["before"] == name and drawn(s):
                out.append(card(s.get("link", repos), "section-" + slug(s["title"]), section_words(s)))
            elif s["before"] == name:       # for example OPEN SOURCE: a drawn title above real text with links
                out += [card(s.get("link", repos), "heading-" + slug(s["title"]), s["title"]),
                        "\n".join(f"- {plain(line)}" for line in s["lines"]) + "\n"]
        out += parts[name]

    if d["room"].get("explain", True):
        objects = [*d["room"]["objects"], ("The window", VIEWS[d["style"]["window"]][0])]
        out.append(details("What's in the room?", "Every object stands for something real.\n\n| In the room | What it stands for |\n|---|---|\n"
                           + "\n".join("| " + " | ".join(plain(words).replace("|", "\\|") for words in pair) + " |" for pair in objects)))
    out.append(f"**Email:** [{me['email']}](mailto:{me['email']})\n")          # an empty line between two lines keeps them apart
    out += [f"**{exact(b['name'])}:** [{re.sub('^https://(www[.])?', '', b['link']).rstrip('/')}]({b['link']})\n"
            for b in [dict(name="LinkedIn", link=me["linkedin"]), *me["links"]]]
    return "\n".join(out)
