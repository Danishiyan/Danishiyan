"""Small helpers for colours written as #rrggbb."""


def rgb(colour):
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


def tone(colour, amount):
    """A lighter (amount > 0) or darker (amount < 0) step of a colour. Shadows turn a little blue, highlights a little warm."""
    r, g, b = rgb(colour)
    if amount >= 0:
        r, g, b = r + (255 - r) * amount, g + (248 - g) * amount * 0.96, b + (232 - b) * amount * 0.86
    else:
        r, g, b = r * (1 + amount), g * (1 + amount * 0.94), b * (1 + amount * 0.8)
    return "#%02x%02x%02x" % (round(r), round(g), round(b))


def mix(one, two, share):
    """`share` of the second colour in the first."""
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * share) for a, b in zip(rgb(one), rgb(two)))


def contrast(one, two):
    """How different two colours are for the eye: 1 = the same, 21 = black on white. Text needs 4.5, a logo needs 3."""
    def light(colour):
        r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (v / 255 for v in rgb(colour)))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    a, b = sorted((light(one), light(two)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def visible(colour, background, least=3.0):
    """The same colour, made lighter or darker only as far as needed to stand out from the background."""
    aim = "#ffffff" if contrast("#ffffff", background) > contrast("#000000", background) else "#000000"
    share = 0.0
    while contrast(mix(colour, aim, share), background) < least and share < 1:
        share += 0.05
    return mix(colour, aim, share) if share else colour
