"""Small readable text drawn as shapes, so it looks the same on every device.

The folder fonts holds the outlines of open-licensed fonts. Each family has the styles "body" and "bold"; code is
always "mono" (JetBrains Mono) and pixel titles are always "pixel" (Jersey 15). use() changes the family.
"""
import json
from functools import lru_cache
from pathlib import Path

FONTS = {           # our name: the font it comes from
    "friendly": "Rubik",
    "modern": "Inter",
    "technical": "Space Grotesk",
    "engineer": "IBM Plex Sans",
    "round": "Nunito",
    "book": "Source Serif",
}


@lru_cache
def load(name):
    return json.loads((Path(__file__).parent / "fonts" / f"{name}.json").read_text(encoding="utf-8"))


DATA = {**load("friendly"), **load("code"), **load("pixel")}     # the styles in use


def use(font):
    """Draw everything that follows in this family."""
    DATA.update(load(font))


def width(text, style="body", size=16):
    f = DATA[style]
    units = sum(f["glyphs"][c][0] for c in text)
    units += sum(f["kern"].get(a + b, 0) for a, b in zip(text, text[1:]))
    return units * size / f["upem"]


def wrap(text, style, size, max_width):
    """Split text into lines that fit max_width. A short word never stands alone on the last line."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and width(trial, style, size) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    if lines and " " not in line and lines[-1].count(" ") > 2 and width(line, style, size) < 0.15 * max_width:
        lines[-1], _, word = lines[-1].rpartition(" ")
        line = f"{word} {line}"
    return lines + [line]


def path(text, x, y, colour, style="body", size=16, anchor="start"):
    """One <path> for a line of text; y is the baseline."""
    f = DATA[style]
    if anchor != "start":
        x -= width(text, style, size) * (1 if anchor == "end" else 0.5)
    d, pen, prev = "", 0, ""
    for ch in text:
        advance, sx, sy, outline = f["glyphs"][ch]
        pen += f["kern"].get(prev + ch, 0)
        if outline:
            d += f"M{pen + sx} {sy}{outline}"
        pen += advance
        prev = ch
    scale = f"{size / f['upem']:.5f}".lstrip("0")
    return f'<path fill="{colour}" transform="translate({x:.2f} {y:.2f})scale({scale})" d="{d}"/>'
