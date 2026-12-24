"""Pixel icons: my own drawings for projects, and the free Pixelarticons for facts, buttons and steps."""
import hashlib
import json
from pathlib import Path

from . import sprites as S
from .canvas import Canvas

PROJECT = {     # name: (drawing, colours by palette name)
    "mosquito": (S.MOSQUITO, S.MOSQUITO_KEY),
    "letter": (S.LETTER_A, dict(w="paper", r="block1", b="red_lo")),
    "leopard": (S.LEOPARD_FACE, S.LEOPARD_KEY),
    "antenna": (S.ANTENNA, dict(a="accent", m="metal", n="metal_lo", g="t_feat", k="bezel")),
    "scales": (S.SCALES, dict(g="accent")),
    "sea": (S.SEA, dict(w="foam", b="wave", a="wave_lo", r="red")),
    "bin": (S.BIN, dict(m="metal", n="metal_lo", x="bin1", y="bin2", z="bin3", w="paper", k="bezel")),
    "robot": (S.ROBOT, dict(m="metal", n="metal_lo", s="screen", e="t_feat", a="accent")),
    "cloud": (S.CLOUD, dict(w="wing", b="block2", a="accent")),
    "chart": (S.CHART, dict(l="metal_lo", b="base", a="model")),
    "chat": (S.CHAT, dict(b="block2", w="paper", a="accent")),
    "database": (S.DATABASE, dict(m="metal", n="metal_lo", g="t_feat")),
    "camera": (S.CAMERA, dict(k="stand", m="metal", g="block2", w="paper", r="red")),
    "brain": (S.BRAIN, dict(p="petal", q="petal_lo")),
    "network": (S.NETWORK, dict(b="block2", a="accent", g="bin2", m="metal")),
    "document": (S.DOCUMENT, dict(w="mug", n="mug_lo", l="metal", a="accent", c="wave")),
    "mic": (S.MIC, dict(m="metal", h="silver", n="metal_lo", a="accent")),
    "eye": (S.EYE, dict(a="accent", w="foam", b="block2", k="dark")),
    "shield": (S.SHIELD, dict(b="block2", w="paper")),
    "heart": (S.HEART, dict(r="block1", w="paper")),
    "leaf": (S.LEAF, dict(l="leaf", h="leaf_hi")),
    "car": (S.CAR, dict(r="red", q="red_lo", g="wing", k="dark", m="metal", y="gold")),
    "coin": (S.COIN, dict(g="gold", o="gold_lo")),
    "cart": (S.CART, dict(m="metal", a="accent", k="metal_lo")),
    "rocket": (S.ROCKET, dict(r="red", w="foam", m="metal", b="block2", k="wing", a="gold")),
    "gear": (S.GEAR, dict(m="metal", n="metal_lo", a="accent")),
    "bell": (S.BELL, dict(g="gold", o="gold_lo", h="paper", r="red")),
}
SMALL = json.loads((Path(__file__).parent / "icons.json").read_text(encoding="utf-8"))       # name: outline on a grid of 24 x 24


def project(name, seed, p):
    """The icon called `name`; "auto" makes a symmetric pattern out of the project name."""
    c = Canvas(16, 16)
    if name == "auto":
        bits = int(hashlib.sha256(seed.encode()).hexdigest(), 16)
        for y in range(7):
            for x in range(4):
                step, bits = bits % 5, bits // 5
                if step > 1:
                    for col in (x, 6 - x):
                        c.rect(1 + col * 2, 1 + y * 2, 2, 2, p["accent"] if step == 4 else p["base"])
        return c
    drawing, key = PROJECT[name]
    c.sprite(0, 0, drawing, {ch: p[colour] for ch, colour in key.items()})
    return c
