"""Looks at the finished page like a visitor, in Chrome. Needs Playwright: pip install playwright

    python3 profile-studio/look.py            4 pictures of the page: computer and phone, dark and light
    python3 profile-studio/look.py --all      also opens it in 114 combinations of window size, device theme and GitHub theme
    python3 profile-studio/look.py --choices  pictures of every colour, look, window and icon (run build.py --choices first)

New words do not need --all, because build.py checks them. It is for changes in the drawings or in the HTML.
"""
import re
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from studio import preview

HERE = Path(__file__).resolve().parent
OUT = HERE / "looks"        # not in Git
SETTLE = 2500               # milliseconds until the commits are typed and the forecast has filled in

# window width: width of the README column, measured on live GitHub profiles
SIZES = {320: 238, 360: 278, 390: 308, 412: 330, 500: 403, 600: 503, 700: 603, 767: 670, 783: 398, 915: 530, 980: 560, 981: 561,
         1039: 590, 1195: 746, 1263: 814, 1280: 831, 1296: 846, 1440: 846, 1920: 846}

SEEN = """() => {
  const main = document.querySelector("main").getBoundingClientRect(), name = i => i.currentSrc.split("/").pop();
  return {
    left: main.left, right: main.right, sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    broken: [...document.images].filter(i => !i.complete || !i.naturalWidth).map(name),
    icons: [...document.querySelectorAll("td img")].map(name),
    rows: [...document.querySelectorAll("main > div")].map(row => [...row.querySelectorAll("img")].map(i => {
      const box = i.getBoundingClientRect(), share = (i.getAttribute("width") ?? "").match(/(.*)%/);
      return { name: name(i), share: share ? parseFloat(share[1]) : 0, top: Math.round(box.top), left: box.left, right: box.right };
    })),
  };
}"""


def chrome():
    """Where Chrome is on this computer; None means the browser that Playwright brings along."""
    names = "google-chrome", "chromium", "chromium-browser", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    return next(filter(None, map(shutil.which, names)), None)


def page(shown, setting, column):
    """The README as GitHub serves it. With a fixed GitHub theme, GitHub replaces every colour-scheme rule."""
    text = (HERE.parent / "README.md").read_text(encoding="utf-8")
    body = preview.html(text)
    if setting != "auto":
        body = re.sub(r'media="[^"]*prefers-color-scheme: (dark|light)[^"]*"',
                      lambda m: f'media="{"all" if m[1] == setting else "not all"}"', body)
    made = re.sub(r"<main>.*</main>", lambda m: f"<main>{body}</main>", preview.page(text, shown == "dark", HERE.parent), flags=re.S)
    return made.replace("main{width:846px;max-width:calc(100% - 82px);", f"main{{width:{column}px;")


def problems(seen, window, shown):
    """What a visitor would see go wrong."""
    phone = window <= 640 or 768 <= window <= 980       # these windows have a narrow README column
    normal = "-night.svg" if shown == "dark" else "-day.svg"
    out = [f"does not load: {name}" for name in seen["broken"]]
    out += [f"wrong version: {name}" for name in seen["icons"] if not name.endswith(normal)]
    if seen["sideways"] > 0:
        out.append(f"the page scrolls sideways by {seen['sideways']} px")
    for row in seen["rows"]:
        buttons = row[0]["name"].startswith("button")
        want = normal if not phone else "-night.svg" if buttons else "-phone.svg"
        line = []
        for card in row:
            if not card["name"].endswith(want):
                out.append(f"wrong version: {card['name']} (wanted {want})")
            if card["left"] < seen["left"] - 0.6 or card["right"] > seen["right"] + 0.6:
                out.append(f"sticks out: {card['name']}")
            line.append(card)
            if sum(c["share"] for c in line) > 99:      # one full line: a card of 100%, two of 49.9% or three of 33.3%
                if max(c["top"] for c in line) - min(c["top"] for c in line) > 1:
                    out.append(f"these cards do not fit side by side: {', '.join(c['name'] for c in line)}")
                line = []
    return out


def look(browser, window, device, setting="auto", picture=None):
    """Open the page once, take a picture if wanted, and return the problems."""
    shown = device if setting == "auto" else setting
    tab = browser.new_page(viewport={"width": window, "height": 900}, color_scheme=device, device_scale_factor=2 if picture else 1)
    file = OUT / "page.html"
    file.write_text(page(shown, setting, SIZES[window]), encoding="utf-8")
    tab.goto(file.as_uri())
    tab.wait_for_function("[...document.images].every(i => i.complete)")
    if picture:
        tab.wait_for_timeout(SETTLE)
        tab.screenshot(path=str(OUT / picture), full_page=True)
    seen = tab.evaluate(SEEN)
    tab.close()
    file.unlink()
    return [f"window {window}, device {device}, GitHub theme {setting}: {p}" for p in problems(seen, window, shown)]


def choices(browser):
    """One picture for each part of the page that build.py --choices made."""
    tab = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1.5)
    tab.goto((HERE / "choices.html").as_uri())
    tab.wait_for_timeout(SETTLE)
    for part in tab.locator("section").all():
        part.screenshot(path=str(OUT / f"choices-{part.get_attribute('id')}.png"))
    print(f"The pictures are in {OUT}")


def main():
    OUT.mkdir(exist_ok=True)
    views = [(1440, "dark", "auto", "computer-dark.png"), (1440, "light", "auto", "computer-light.png"),
             (390, "dark", "auto", "phone-dark.png"), (390, "light", "auto", "phone-light.png")]
    if "--all" in sys.argv:
        views += [(w, device, setting, None) for w in SIZES for device in ("dark", "light") for setting in ("auto", "dark", "light")]
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome(), args=["--no-sandbox", "--disable-background-networking"])
        if "--choices" in sys.argv:
            return choices(browser)
        found = [line for view in views for line in look(browser, *view)]
        browser.close()
    print("\n".join(found) or "No problems.")
    print(f"Opened the page {len(views)} times. The pictures are in {OUT}")
    sys.exit(bool(found))


if __name__ == "__main__":
    main()
