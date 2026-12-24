"""Colours and shapes for the two moods: night (dark mode) and day (light mode).

Text colours are checked by check.py: every text needs a contrast of at least 4.5 to 1.
"""
from .themes import THEMES

LOOKS = {               # name: (corners of the cards, letters of the titles)
    "pixel": ("pixel", "pixel"),
    "soft": ("round", "pixel"),
    "clean": ("round", "plain"),
    "code": ("square", "code"),
}

NIGHT = dict(
    # cards
    card="#0f2126", line="#2a4a50", ink="#eef6f3", soft="#a3bfbd", accent="#ffb454", on_accent="#1d1206",
    chip="#1a343a", tile="#1a343a", good="#8fe0b0",
    # charts: the simple method, my model, and four map steps from few cases to many
    base="#4b8287", model="#e6852f", m0="#6f4e36", m1="#9e5d27", m2="#e6852f", m3="#ffcb85",
    on_m0="#fff6e8", on_m1="#fff6e8", on_m2="#1d1206", on_m3="#1d1206",
    # room
    wall="#123039", stripe="#0f2932", skirt="#0a1d23", floor="#5a3822", plank="#472b19", floor_hi="#6b4429",
    wood="#8d5a33", wood_hi="#b07a48", wood_lo="#653d21",
    sign="#ffe9c2", sign_ink="#2c1a10", sign_edge="#c79a5b",
    bezel="#0a1417", bezel_hi="#47646b", screen="#0b191d", stand="#2b4047",
    sky1="#0e1b3a", sky2="#15284f", sky3="#26406b", sea="#12304f", glint="#4d7ba6",
    city="#0a1428", lit="#ffcf73", orb="#ffeebb", orb_lo="#e9cf8d", cloud="#3b5078", star="#dfe9ff",
    tower="#7fae9a", petal="#d78fd0", petal_lo="#a566ad", palm="#071a1c", palm_hi="#0f2f2d",
    hill1="#1b3350", hill2="#123226", hill3="#1f4d33", hill4="#2c6640", rock="#6b4a3a", rock_lo="#4f3530", rock_hi="#86604a",
    stone="#7a7f88", stone_lo="#565b66", train="#2f6fbe", train_lo="#1f4a86", shore="#7a6a55", shore_lo="#5f5243",
    skin="#7a4d33", sail="#c9bfa8",
    leaf="#3f9a5b", leaf_lo="#2a6f42", leaf_hi="#66c27c", pot="#b5603a", pot_lo="#8a4427",
    mug="#efe7d8", mug_lo="#c4b7a0", steam="#7f9ca0",
    rug1="#1f5a5c", rug2="#2b7472", rug3="#e0a457", glow="#ffcf73",
    # screens stay dark by day too
    r0="#6f4e36", r1="#9e5d27", r2="#e6852f", r3="#ffcb85", flash="#fff3dc",
    t_ink="#dfeae7", t_feat="#8fe0b0", t_fix="#ffb454", t_test="#8cc8ff", t_docs="#a3bfbd", t_build="#f0a3b4",
    # things
    gold="#ffc94d", gold_lo="#c98d22", silver="#dfe8ea", red="#d9534a", red_lo="#a33a34",
    teal="#2fa39a", teal_lo="#1f6f6b", teal_hi="#55c2b8", emblem="#ffe08a",
    paper="#fff6e0", block1="#e4574c", block2="#3f86d6",
    fur="#e6a14a", fur_lo="#c07d33", belly="#f8dfab", spot="#54301a", nose="#b45a55", dark="#22140c",
    metal="#8fa3a8", metal_lo="#5f757b", bin1="#4a90d9", bin2="#4fae62", bin3="#e88a34", led="#ff6257",
    sand="#f4d9a6", foam="#ffffff", wave="#3a9cc4", wave_lo="#1f6f9c",
    wing="#a9cdd3", bug="#e9f2f0", eye="#e6852f",
)
DAY = dict(
    NIGHT,
    card="#f4faf8", line="#c3dad5", ink="#0f2a2e", soft="#47646a", accent="#a4430f", on_accent="#ffffff",
    chip="#dfeeea", tile="#dcece8", good="#1d7a48",
    base="#6c9794", model="#c4601a", m0="#dba368", m1="#c97a35", m2="#a14a0c", m3="#662705",
    on_m0="#241407", on_m1="#1d1206", on_m2="#ffffff", on_m3="#ffffff",
    wall="#cfe6e0", stripe="#c3ded7", skirt="#a9cbc3", floor="#c4925f", plank="#ab7a4a", floor_hi="#d6a876",
    wood="#a76d3f", wood_hi="#c98e5b", wood_lo="#80502c",
    sign="#fff8e6", sign_ink="#3a2314",
    bezel="#1c2f35", bezel_hi="#5d7a81", stand="#50686f",
    sky1="#7cc6ec", sky2="#9ed8f3", sky3="#c9ecf7", sea="#2f9fc4", glint="#a9e4f2",
    city="#8fb6c4", lit="#e9f6fa", orb="#ffe27a", orb_lo="#ffc94d", cloud="#ffffff", star="#ffffff",
    tower="#5f9c84", palm="#2f7d4a", palm_hi="#4fa564",
    hill1="#9cc7c9", hill2="#4f9a5e", hill3="#6db868", hill4="#8bcf79", rock="#c07f55", rock_lo="#9a5f42", rock_hi="#dba077",
    stone="#c3bdb0", stone_lo="#9a9488", train="#2f74c9", train_lo="#1f5296", shore="#f3dcaa", shore_lo="#e0c288",
    skin="#6b422c", sail="#fff6e0",
    steam="#ffffff", rug1="#3f8d8a", rug2="#57a9a3", rug3="#f2c078",
    wing="#8fbcc4", bug="#1c3a40",
)


def moods(style):
    """(night, day): the colours of the chosen theme, with the corners and letters of the chosen look."""
    corners, titles = LOOKS[style["look"]]
    return tuple({**base, **change, "corners": corners, "titles": titles}
                 for base, change in zip((NIGHT, DAY), THEMES[style["colours"]]))
