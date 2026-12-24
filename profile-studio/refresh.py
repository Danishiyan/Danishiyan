"""Looks for news and writes it down for the next build. GitHub runs it every day (.github/workflows/profile.yml).

    python3 profile-studio/refresh.py

photo     my GitHub profile photo, when it is a new one (needs Pillow)
commits   my newest commit messages, a few of every public project, once a week
forecast  the dengue map from my live API
demos     a demo that does not answer two days in a row leaves the page until it answers again

[auto] in profile.toml switches each of them on or off. When a site does not answer, or answers with something
strange, the old facts stay.
"""
import hashlib
import http.client
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date
from functools import wraps

import check
import form
from studio import art, letters, room

KIND = re.compile(r"(feat|fix|docs|test|build|ci|refactor|perf|chore)(\([\w ./-]+\))?!?: \w")
QUIET = re.compile(r"\b(wip|typos?|bump|releases?)\b", re.I)        # nothing to show on a wall
NOTES = ("docs", "chore")       # they only fill up the screen
SHOWN = 9       # how many commit messages scroll on the screen
# A long message is cut before one of these words: "redeploy automatically | when the source has new data". After "and"
# only a verb starts something new, so "EU and Sri Lanka rules" stays in one piece.
PAUSE = re.compile(r" (?=(with|for|so|when|while|before|after|in|without|instead|across|behind|during|until|if|because|using"
                   r"|and (add|allow|build|check|choose|clean|compare|cover|drop|explain|fix|hide|keep|load|log|make|measure|move|open|preserve"
                   r"|reject|remove|replace|report|run|save|send|serve|set|show|skip|stop|store|test|train|update|use|validate|warn|write)) )")


def fetch(url, waits=(0, 5, 20)):
    """The content of a page, or None. waits = the seconds before each try."""
    head = {"User-Agent": "profile-page"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        head["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    for wait in waits:
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=90) as page:
                return page.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:      # for example "not found": waiting would not change that
                break
        except (OSError, http.client.HTTPException):       # no connection, too slow, half an answer
            pass
    return None


def data(url, *waits):
    try:
        return json.loads(fetch(url, *waits) or "null")
    except ValueError:
        return None


def careful(step):
    """An answer in another form than expected, for example an error page, must not stop the tour. Neither must a computer
    with half a Pillow, or without it, which leaves with SystemExit."""
    @wraps(step)
    def tried(*words):
        try:
            return step(*words)
        except (Exception, SystemExit) as e:
            print(f"The {step.__name__} cannot be used, so the old one stays: {e!r}")
            return False
    return tried


@careful
def photo(me, news):
    """Save a new GitHub photo as pictures/photo.jpg."""
    raw = fetch(f"https://github.com/{me}.png?size=460")
    if not raw or art.photo_kind(raw) is None:
        return False
    mark = hashlib.sha256(raw).hexdigest()[:16]
    if mark == news.get("photo"):
        return False
    import prepare_picture
    prepare_picture.photo(prepare_picture.opened(io.BytesIO(raw)), "")
    news["photo"] = mark
    return True


def shorter(message):
    """The message when it fits on the screen, or its main part, or "" when half a sentence would be left."""
    message = re.sub(r" \(#\d+\)$", "", message)
    if not set(message) <= set(letters.DATA["mono"]["glyphs"]):
        return ""
    if room.fits(message, wide=True):
        return message
    for end in reversed([cut.start() for cut in PAUSE.finditer(message)]):
        part, rest = message[:end], message[end:]
        if room.fits(part, wide=True) and len(part.split()) > 2 and not re.search(r" (to|as) ", rest):
            return part
    return ""


@careful
def commits(me, news):
    """My newest commit messages. The projects take turns, and so do features, fixes and tests."""
    repos = data(f"https://api.github.com/users/{me}/repos?per_page=100&sort=pushed") or []
    found = {}
    for repo in [r["name"] for r in repos if not r["private"] and r["name"] != me][:8]:
        mine, times = [], Counter()
        for item in data(f"https://api.github.com/repos/{me}/{repo}/commits?author={me}&per_page=100") or []:
            message = shorter(item["commit"]["message"].partition("\n")[0].strip())
            kind = KIND.match(message)
            if kind and not QUIET.search(message):
                times[kind[1]] += 1
                turn = (kind[1] in NOTES, times[kind[1]], ("feat", "fix", kind[1]).index(kind[1]))
                mine.append((turn, item["commit"]["author"]["date"], message))
        mine.sort(key=lambda m: m[0])                   # the newest feature, the newest fix, the newest test, the second feature ...
        for place, (turn, day, message) in enumerate(mine):
            found.setdefault(message, (turn[0], place, day))
    best = sorted(found, key=lambda m: found[m][:2])                    # the first of every project, the second of every project ...
    short = [m for m in best if room.fits(m, wide=False)][:4]           # the phone picture needs some short ones
    others = [m for m in best if m not in short][:SHOWN - len(short)]
    chosen = sorted(short + others, key=lambda m: found[m][2], reverse=True)
    if len(chosen) < 6 or len(short) < 3 or chosen == news.get("commits"):
        return False
    news["commits"] = chosen
    return True


@careful
def forecast(url, news):
    """The newest forecast for all 26 health areas. Its server may still sleep."""
    new = data(url, check.WAKE)
    cases = {a["district"]: a["forecast_cases"] for a in new["areas"]}
    if cases.keys() != room.AREAS.keys() or any(map(form.cases, cases.values())):
        return False
    day = date.fromisoformat(new["forecast_week_starting"])
    new = dict(week=f"{day.day} {check.MONTHS[day.month - 1]} {day.year}", cases=dict(sorted(cases.items())))
    if new == news.get("forecast"):
        return False
    news["forecast"] = new
    return True


def demos(me, projects, news):
    """Which demos are gone? Returns (something changed, the names that are gone since today)."""
    today, missed, gone = date.today().isoformat(), news.get("missed", {}), news.get("gone", [])
    codes = check.answers(p["demo"] for p in projects if p.get("demo"))
    still = {url: missed.get(url, today) for url, code in codes.items() if check.asleep(code) or code in ("404", "410")}       # since which day
    if still and check.code(f"https://github.com/{me}")[:1] != "2":
        return False, []                    # not even GitHub answers, so the demos are not the problem
    now = [url for url, since in still.items() if since < today]        # a second tour on the same day proves nothing new
    names = [p["name"] for p in projects if p.get("demo") in now and p["demo"] not in gone]
    changed = now != gone or still != missed
    news["missed"], news["gone"] = still, now
    return changed, names


def main():
    settings, problems = check.settings()
    if problems:
        sys.exit("Please fix this in profile.toml first:\n\n" + "\n".join(f"  - {p}" for p in problems))
    news, auto, me, changed, lost = check.latest(), settings.get("auto", {}), settings["me"]["github"], [], []
    if auto.get("photo") and photo(me, news):
        changed.append("photo")
    week = "{}-{}".format(*date.today().isocalendar())      # a new one starts on Monday; the first tour of it brings the messages
    if auto.get("commits") and week != news.get("commits_week") and commits(me, news):
        news["commits_week"] = week
        changed.append("commit messages")
    if auto.get("demos"):
        moved, lost = demos(me, settings["projects"], news)
        if moved:
            changed.append("demos")
    if auto.get("forecast") and forecast(auto["forecast"], news):          # after the demos, because now its server is awake
        changed.append("forecast")
    if changed:
        check.AUTO.write_text(json.dumps(news, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    words = ", ".join(changed)
    print(f"New: {words}." if changed else "Nothing new.")
    if lost:
        print(f"::error::These demos have not answered for two days and leave the page until they answer again: {', '.join(lost)}")
    if os.environ.get("GITHUB_OUTPUT"):         # the next steps of the workflow read this
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.write(f"news={words}\nlost={', '.join(lost)}\n")


if __name__ == "__main__":
    main()
