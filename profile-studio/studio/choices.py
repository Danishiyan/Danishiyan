"""One page with every choice for [style] in profile.toml, drawn with my own words. build.py --choices opens it."""
import base64
import webbrowser

from . import cards, icons, letters, palette
from .art import Art
from .preview import DARK, LIGHT
from .window import VIEWS

READY = {       # styles that look good together; every colour also works with every look, font and window
    "Pixel room": dict(colours="lagoon", look="pixel", font="friendly", window="colombo"),
    "Night shift": dict(colours="midnight", look="clean", font="modern", window="hills"),
    "Code editor": dict(colours="graphite", look="code", font="engineer", window="colombo"),
    "Tea country": dict(colours="forest", look="soft", font="round", window="hills"),
    "Violet evening": dict(colours="violet", look="clean", font="technical", window="beach"),
    "Golden hour": dict(colours="sunset", look="pixel", font="friendly", window="sigiriya"),
}
LOOKS = {
    "pixel": "stepped corners and pixel titles",
    "soft": "round corners and pixel titles",
    "clean": "round corners and normal titles",
    "code": "nearly square corners and titles like code",
}
EXAMPLES = [    # the kinds of [[sections]] that are drawn as a card
    dict(title="Example timeline", timeline=[
        dict(date="Jun 2025", text="The first step"),
        dict(date="Nov 2026", text="The next step, with a few more words about it"),
        dict(date="Now", text="What I am doing at the moment"),
    ]),
    dict(title="Example points", points=[
        dict(icon="star", text="A short point"),
        dict(icon="work", text="Another point, with a few more words"),
        dict(icon="code", text="A third point"),
        dict(icon="globe", text="And a fourth one"),
    ]),
    dict(title="Example quote", by="Name, role and company",
         quote="The exact words that somebody wrote about my work, with a link to the place where everybody can read them."),
]
PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Choices for my profile page</title><style>
body{{margin:0 auto;padding:24px 16px;max-width:1376px;background:#262b33;color:#fff;font:15px/1.5 system-ui,sans-serif}}
h1{{margin:0 0 4px;font-size:30px}} h2{{margin:0 0 16px;font-size:24px}}
h3{{margin:0;font-size:18px}} section{{padding:24px 0}} p{{margin:2px 0 10px}}
code{{color:#ffcf73;font:14px ui-monospace,Menlo,Consolas,monospace}} .grid{{display:grid;gap:28px 24px}}
.three{{grid-template-columns:repeat(auto-fill,minmax(min(100%,400px),1fr))}}
.two{{grid-template-columns:repeat(auto-fill,minmax(min(100%,600px),1fr))}}
.four{{grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr))}} .nine{{grid-template-columns:repeat(auto-fill,minmax(110px,1fr))}}
.many{{grid-template-columns:repeat(auto-fill,minmax(70px,1fr))}} .mood{{padding:12px;text-align:center;line-height:0}} .mood img{{max-width:100%}}
.crop{{overflow:hidden;position:relative;height:284px}} .crop img{{position:absolute;max-width:none;left:-40px;top:-8px;width:1300px}}
.icon{{text-align:center}} .icon img{{display:block;margin:0 auto 4px;max-width:100%}}
</style>
<h1>Choices for my profile page</h1>
<p>The yellow lines belong under <code>[style]</code> in <code>profile.toml</code>. Every colour works with every look, font and window.</p>
<section id="styles"><h2>Ready styles</h2><div class="grid three">{styles}</div></section>
<section id="looks"><h2>Looks</h2><div class="grid two">{looks}</div></section>
<section id="fonts"><h2>Fonts</h2><div class="grid three">{fonts}</div></section>
<section id="windows"><h2>Windows</h2><div class="grid four">{windows}</div></section>
<section id="sections"><h2>New cards</h2><p>One <code>[[sections]]</code> block each</p><div class="grid two">{sections}</div></section>
<section id="icons"><h2>Project icons</h2><div class="grid nine">{projects}</div></section>
<section id="small"><h2>Small icons for facts and buttons</h2><div class="grid many">{small}</div></section>
</html>
"""


def image(art, extra=""):
    return f'<img alt=""{extra} src="data:image/svg+xml;base64,{base64.b64encode(art.svg("").encode()).decode()}">'


def lines(**style):
    return "<p>" + "<br>".join(f'<code>{key} = "{value}"</code>' for key, value in style.items()) + "</p>"


def mood(name, inside):
    return f'<div class="mood" style="background:{(DARK if name == "night" else LIGHT)["back"]}">{inside}</div>'


def styles(draw):
    out = ""
    for name, style in READY.items():
        made = draw(style)
        out += f"<div><h3>{name}</h3>{lines(**style)}" + "".join(mood(m, "".join(image(made[f"{part}-{m}"][0], size) for part, size in (
            ("room", ""), ("about", ""), ("button-linkedin", ' width="84"'), ("button-email", ' width="68"')))) for m in ("night", "day")) + "</div>"
    return out


def looks(draw):
    out = ""
    for look, words in LOOKS.items():
        made = draw({"look": look})
        parts = [n for n in ("about", "button-linkedin", "button-email", "heading-demos", "tools") if f"{n}-night" in made]
        out += f"<div><h3>{words}</h3>{lines(look=look)}" + mood("night", "".join(image(made[f"{n}-night"][0]) for n in parts)) + "</div>"
    return out


def fonts(draw):
    out = ""
    for font, family in letters.FONTS.items():
        made = draw({"font": font})
        parts = [n for n in ("about", "tools") if f"{n}-night" in made]
        out += f"<div><h3>{family}</h3>{lines(font=font)}" + mood("night", "".join(image(made[f"{n}-night"][0]) for n in parts)) + "</div>"
    return out


def sections(p):
    out = ""
    for s in EXAMPLES:
        kind = cards.drawn(s)
        out += f"<div><h3>{kind}</h3><p></p>" + mood("night", image(cards.SECTIONS[kind](p, s))) + "</div>"
    return out


def windows(draw):
    """Only the corner of the room with the window, twice as large."""
    out = ""
    for window, view in VIEWS.items():
        made = draw({"window": window})
        crop = lambda m: f'<div class="crop">{image(made[f"room-{m}"][0])}</div>'
        out += f"<div><h3>{view[0]}</h3>{lines(window=window)}{crop('night')}{crop('day')}</div>"
    return out


def drawing(name, p, small=False):
    """One icon with its name."""
    side = 64 if small else 128
    a = Art(side, side, p)
    a.panel(0, 0, side, side, p["tile"])
    if small:
        a.icon(name, 8, 8, p["accent"], 48)
    else:
        a.pixels(icons.project(name, "auto", p), 8, 8, 7)
    return f'<div class="icon">{image(a)}{name}</div>'


def show(d, pictures, file):
    """pictures = build.pictures; file = where the page is written. Then it opens in the browser."""
    draw = lambda style: pictures({**d, "style": {**d["style"], **style}})
    p = palette.moods(d["style"])[0]
    parts = dict(styles=styles(draw), looks=looks(draw), fonts=fonts(draw), windows=windows(draw))
    letters.use(d["style"]["font"])
    file.write_text(PAGE.format(
        **parts, sections=sections(p),
        projects="".join(drawing(name, p) for name in (*icons.PROJECT, "auto")),
        small="".join(drawing(name, p, small=True) for name in icons.SMALL)), encoding="utf-8")
    print(f"Every choice: {file}")
    webbrowser.open(file.resolve().as_uri())
