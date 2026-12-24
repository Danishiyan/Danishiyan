"""Builds the profile: README.md and all pictures, from the words in profile.toml.

    python3 profile-studio/build.py             check everything, then write the files of this repository
    python3 profile-studio/build.py --preview   the same, and open the page in a browser to look at it
    python3 profile-studio/build.py --check     change nothing; tell whether the files match profile.toml
    python3 profile-studio/build.py --choices   change nothing; show every colour, look, window and icon as pictures
"""
import sys

if sys.version_info < (3, 11):
    sys.exit(f"This needs Python 3.11 or newer, and this is {sys.version.split()[0]}. Try: python3.12 {sys.argv[0]}")

import argparse
import hashlib
from pathlib import Path

from studio import cards, choices, letters, posters, preview, readme, room
from studio.palette import moods

HERE = Path(__file__).resolve().parent


class SameName(Exception):
    """Two parts of the page would write the same file, and one of them would show the wrong picture."""


def pictures(d):
    """Every picture of the page as {file name: (Art, title)}."""
    me, f, order = d["me"], d["featured"], d["style"]["order"]
    night, day = moods(d["style"])
    letters.use(d["style"]["font"])
    out = {}

    def three(name, title, draw, phone=True):
        """One card in all its versions: night, day, and a narrow night version for phones."""
        if f"{name}-night" in out:
            raise SameName(f"\"{out[f'{name}-night'][1]}\" and \"{title}\" would share one picture. Give one of them another name.")
        out[f"{name}-night"] = (draw(night, False), title)
        out[f"{name}-day"] = (draw(day, False), title)
        if phone:
            out[f"{name}-phone"] = (draw(night, True), title)

    three("room", f"{me['name']}'s pixel room", lambda p, phone: room.build(
        p, me["sign"], d["room"]["commits"], d["map"]["cases"], len(d["certificates"]), d["room"].get("frame"),
        d["style"]["window"], p is night, phone))
    three("about", f"About {me['name']}", lambda p, phone: cards.about(p, me, phone))
    if "results" in order:
        three("results", "Results", lambda p, phone: cards.results(p, d["results"], phone))
    if "featured" in order:
        three(readme.slug(f["name"]), f["name"], lambda p, phone: cards.featured(p, f, d["map"], phone))
    three("heading-projects", "Projects", lambda p, phone: cards.heading(p, "Projects", "Click a name to see the code", phone))
    for item in d["projects"]:
        three("icon-" + readme.slug(item["name"]), item["name"], lambda p, phone: cards.table_icon(p, item), phone=False)
    for s in d["sections"]:
        kind, title = cards.drawn(s), s["title"]
        if kind:
            three("section-" + readme.slug(s["title"]), title, lambda p, phone: cards.SECTIONS[kind](p, s, phone))
        else:
            three("heading-" + readme.slug(s["title"]), title, lambda p, phone: cards.heading(p, s["title"], "", phone))
    if "tools" in order:
        three("tools", "Tech stack", lambda p, phone: cards.tools(p, d["tools"], phone))
    three("heading-certificates", "Certificates and awards", lambda p, phone: cards.heading(
        p, "Certificates and awards", "Click a badge or a name to verify it", phone))
    for item, place, across in readme.certificate_rows(d["certificates"]):
        three("certificate-" + readme.slug(item["title"]), item["full"], lambda p, phone: cards.certificate(p, item, place, across, phone))
    if "demos" in order and readme.live(d):
        three("heading-demos", "Live demos", lambda p, phone: cards.heading(p, "Live demos", readme.WAITING, phone))
        for item, place, across in readme.demo_rows(readme.live(d)):
            three("demo-" + readme.slug(item["name"]), item["name"], lambda p, phone: posters.demo(p, item, place, across, phone))
    buttons = [dict(words="LinkedIn", icon="linkedin", main=True), dict(words="Email", icon="mail"),
               *(dict(words=b["name"], icon=b["icon"]) for b in me["links"]), *(f["buttons"] if "featured" in order else [])]
    for b in buttons:
        three("button-" + readme.slug(b["words"]), b["words"],
              lambda p, phone: cards.button(p, b["words"], b["icon"], b.get("main", False)), phone=False)
    return out


def fingerprint(text, done):
    """A short number for the whole page. The same number on two computers means the same page, letter for letter."""
    whole = text + "".join(art.svg(title) for _, (art, title) in sorted(done.items()))
    return hashlib.sha256(whole.encode()).hexdigest()[:8]


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--out", type=Path, default=HERE.parent, help="folder to write into (normally this repository)")
    ask.add_argument("--check", action="store_true", help="change nothing, only compare")
    ask.add_argument("--preview", action="store_true", help="open the finished page in a browser")
    ask.add_argument("--choices", action="store_true", help="show every colour, look, window and icon")
    args = ask.parse_args()
    out = args.out.expanduser()

    import check
    d, done, text, problems = check.run()
    if problems:
        print("Nothing was written. Please fix this in profile.toml first:\n")
        print("\n".join(f"  - {p}" for p in problems))
        sys.exit(1)
    if args.choices:
        return choices.show(d, pictures, HERE / "choices.html")
    if args.check:
        old = check.outdated(out, done, text)
        print("\n".join(old) or f"All checks passed. The page matches profile.toml. Page {fingerprint(text, done)}")
        sys.exit(bool(old))

    folder = out / readme.FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.svg"):        # this folder belongs to the builder
        old.unlink()
    for name, (art, title) in done.items():
        (folder / f"{name}.svg").write_text(art.svg(title), encoding="utf-8", newline="\n")
    (out / "README.md").write_text(text, encoding="utf-8", newline="\n")
    size = sum(p.stat().st_size for p in folder.glob("*.svg")) / 1024
    print(f"All checks passed. Wrote README.md and {len(done)} pictures ({size:.0f} KB) into {out}. Page {fingerprint(text, done)}")
    if args.preview:
        preview.show(text, out, HERE / "preview.html")


if __name__ == "__main__":
    main()
