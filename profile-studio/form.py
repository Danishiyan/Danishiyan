"""What every line of profile.toml looks like. A mistake gets a message with its place, and nothing is drawn.

A name with ? may be left out, and an empty text there means the same. A new kind of line belongs into FORM.
"""
import difflib
import re
import unicodedata

from studio.room import AREAS

WEEK = r"\d{1,2} \w+ 20\d\d"      # how a week is written on the map: 17 Aug 2026


# --------------------------------------------------------------------------- one value: each function returns what is wrong with it, or None
def text(v):
    if not isinstance(v, str):
        return "must be words in quotes"
    if not v.strip():
        return "is empty"
    if any(unicodedata.category(c) == "Cc" for c in v):
        return "must stand on one line, without line breaks and tabs"


def short(most):
    """Words in a narrow place, for example a column of the projects table."""
    return lambda v: text(v) or (f"has {len(v)} letters; use at most {most}" if len(v) > most else None)


def link(v):
    """Brackets only in pairs, because in a README the address itself stands in brackets."""
    sign = r"[\w.~:/?#\[\]@!$&'*+,;=%-]"
    address = rf"https://[a-z0-9.-]+\.[a-z]{{2,}}(:\d+)?([/?#]({sign}|\({sign}*\))*)?"
    if text(v) or not re.fullmatch(address, v, re.I | re.A):
        return 'must be a full address without spaces, for example "https://example.com"'


def mail(v):
    if text(v) or not re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", v):
        return 'must be an email address, for example "me@example.com"'


def file(v):
    if text(v) or not re.fullmatch(r"pictures/\w[\w .-]{0,80}", v):
        return 'must be a file in the folder pictures, for example "pictures/app.jpg"'


def drawing(v):
    """The picture on the big card: "map", the name of an icon, or a file."""
    return text(v) or (file(v) if re.search(r"[./]", v) else None)


def commit(v):
    return text(v) or (None if ": " in v else f"(\"{v}\") needs a type, for example \"feat: {v}\"")


def number(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v < 1e12:      # "not a number" is also outside
        return "must be a number, 0 or more, without quotes"


def cases(v):
    """Cases of one week in one health area. A bigger number is a mistake, and it would not fit on the map."""
    return number(v) or (None if v < 100_000 else "must be less than 100 000")


def more_than_0(v):
    return "must be a number of more than 0, without quotes" if number(v) or v == 0 else None


def day(v):
    if text(v) or not re.fullmatch(r"20\d\d-\d\d-\d\d", v):
        return "must be a day such as 2027-01-31"


def week(v):
    if text(v) or not re.fullmatch(WEEK, v):
        return 'must be a date such as "17 Aug 2026"'


def switch(v):
    return None if isinstance(v, bool) else "must be true or false, without quotes"


def link_or_false(v):
    return None if v is False else link(v) and 'must be an address that starts with https://, or false'


# --------------------------------------------------------------------------- the whole file
# {name: value} = a block, [value] = a list of any length, (value, value) = a list of exactly these, ANY = any name
ANY = "*"
FORM = {
    "style?": {"colours?": text, "look?": text, "font?": text, "window?": text, "order?": [text]},
    "auto?": {"photo?": switch, "commits?": switch, "forecast?": link_or_false, "demos?": switch},
    "me": {"github": text, "name": text, "sign": text, "role": text, "status?": text, "about": text, "photo?": file, "linkedin": link, "email": mail,
           "awards?": [text], "facts": [{"icon": text, "text": text}], "links?": [{"name": text, "icon": text, "link": link}]},
    "results?": [{"name": text, "value": text, "note": text}],
    "featured": {"name": text, "link": link, "text": text, "note": text, "tech": [text], "picture": drawing, "picture_words?": text,
                 "chart_title?": text, "chart_note?": text, "baseline?": text, "model?": text, "unit?": text, "block?": more_than_0,
                 "errors?": [{"label": text, "baseline?": number, "model": number}],
                 "flow_title?": text, "flow?": [{"name": text, "icon": text, "note": text}],
                 "buttons": [{"words": text, "icon": text, "link": link, "main?": switch}]},
    "map": {"title": text, "cases": dict.fromkeys(AREAS, cases)},
    "projects": [{"name": short(32), "icon": text, "link": link, "demo?": link, "docs?": link, "tag?": short(24), "text": text, "short?": text,
                  "big?": short(9), "big_words?": short(48), "colour?": text, "screen?": file, "screen_phone?": file, "screen_words?": text, "tech": [short(26)]}],
    "tools?": [{"name": text, "items": [text]}],
    "proof?": {ANY: text},
    "sections?": [{"title": text, "before?": text, "lines?": [text], "timeline?": [{"date": text, "text": text}], "points?": [{"icon": text, "text": text}],
                   "quote?": text, "by?": text, "link?": link, "picture?": file, "picture_words?": text, "text?": text}],
    "certificates": [{"title": text, "badge?": file, "short": text, "full": text, "issuer": text, "date": text, "link": link}],
    "more_certificates?": [{"full": text, "issuer": text, "date": text, "link": link}],
    "room": {"explain?": switch, "frame?": text, "commits": [commit], "objects": [(text, text)]},
}
# auto.json, where refresh.py keeps its news
NEWS = {"photo?": text, "commits?": [commit], "commits_week?": text, "forecast?": {"week": week, "cases": dict.fromkeys(AREAS, cases)},
        "gone?": [link], "missed?": {ANY: day}}


def nothing(v):
    return v in ([], {}) or isinstance(v, str) and not v.strip()


def wrong(value, what, place="", name=""):
    """Everything that is wrong in `value`, in plain words. place = the block it stands in, name = its line.
    Empty lines that may be left out are taken out here."""
    if callable(what):
        problem = what(value)
        return [f"{place}: {name} {problem}."] if problem else []
    here = f"{place}: {name}" if name else place
    if isinstance(what, dict):
        return block(value, what, here)
    if not isinstance(value, list):
        return [f"{here} must be a list, for example [\"Python\", \"Docker\"]." if name else f"{here} must stand in double brackets, once for each one."]
    if isinstance(what, tuple):
        if len(value) != len(what):
            return [f"{here} needs exactly {len(what)} texts."]
        return [p for one, form in zip(value, what) for p in wrong(one, form, place, name)]
    out = [] if value else [f"{here} is empty."]
    for i, one in enumerate(value, 1):
        if name:
            out += wrong(one, what[0], place, f"{name} number {i}")
        else:                                       # [[projects]] and the like: say which one it is
            title = one.get(next(iter(what[0]))) if isinstance(one, dict) else None
            out += wrong(one, what[0], f"{place} number {i}" + (f" (\"{title}\")" if isinstance(title, str) else ""))
    return out


def block(value, what, here):
    if not isinstance(value, dict):
        return [f"{here or 'profile.toml'} must be a block with a line for each of: {', '.join(n.rstrip('?') for n in what)}."]
    known = {line.rstrip("?"): form for line, form in what.items()}
    out = []
    for line in list(value):
        if f"{line}?" in what and nothing(value[line]):
            del value[line]
        elif line not in known and ANY not in what:
            close = difflib.get_close_matches(line, known, 1)
            out.append((f"{here} has a line \"{line}\" that does not exist." if here else f"There is no block called \"{line}\".")
                       + (f" Did you mean \"{close[0]}\"?" if close else ""))
    for line, form in what.items():
        name = line.rstrip("?")
        if line == ANY:
            for name in value:
                out += wrong(value[name], form, here, name)
        elif name not in value:
            if not line.endswith("?"):
                out.append(f"{here} has no line \"{name} = ...\"." if here else f"The block {brackets(name, form)} is missing.")
        elif here:
            out += wrong(value[name], form, here, name)
        else:
            out += wrong(value[name], form, brackets(name, form))
    return out


def brackets(name, form):
    return f"[[{name}]]" if isinstance(form, list) else f"[{name}]"
