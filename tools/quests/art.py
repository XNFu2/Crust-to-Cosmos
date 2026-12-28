"""Render the original CTC chapter artwork. Run with --write to replace the PNGs."""

import argparse
import math
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageOps


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "minecraft/kubejs/assets/crust_to_cosmos/textures/quests/orbit"
INK, SHADE, ROCK, SLATE = "#0d1426", "#1c263d", "#353f56", "#596079"
RUST, COPPER, GOLD, HOT = "#8c463d", "#dc7041", "#ffb451", "#fff0b2"
PETROL, TEAL, ICE = "#247184", "#53c3c2", "#bcfff1"
INDIGO, IRIS, LILAC = "#3d3973", "#856ac9", "#d3afff"
STEEL, SILVER, LIGHT = "#646a6e", "#a2abb2", "#f6f4e8"
TABS = [
    ("#1a2b41", "#425979", "#8db3da", "#e3f3ff"),
    ("#392431", RUST, COPPER, GOLD),
    ("#102937", PETROL, TEAL, ICE),
    ("#29213c", INDIGO, IRIS, LILAC),
]


def cut_corners(im, n):
    """Shear the corners off the painted plate, keeping a binary alpha channel."""
    w, h = im.size
    d = ImageDraw.Draw(im)
    for i in range(n):
        for y in (i, h - 1 - i):
            d.line((0, y, n - i - 1, y), (0, 0, 0, 0))
            d.line((w - n + i, y, w - 1, y), (0, 0, 0, 0))
    return im


def plate(palette):
    bg, seam, edge, gleam = palette
    im = Image.new("RGBA", (144, 24), INK)
    d = ImageDraw.Draw(im)
    d.rectangle((1, 1, 142, 21), bg)
    d.line((1, 1, 142, 1), seam)
    d.line((1, 21, 142, 21), seam)
    for x in (0, 138):
        d.rectangle((x + 1, 2, x + 4, 20), edge)
        d.line((x + 1, 3, x + 1, 18), gleam)
        d.line((x + 1, 19, x + 4, 16), seam, 2)
    d.line((3, 1, 28, 1), gleam)
    d.line((116, 21, 140, 21), edge)
    for x in (7, 11, 15, 129, 133, 137):
        d.line((x, 1, x - 2, 3), edge if x < 20 else seam)
    return cut_corners(im, 3)


def sky(d, rng, sun, theme):
    # Each band terminates in the night sky. Horizontal cloud banks break up the steps.
    colours = {
        "ground": [HOT, GOLD, "#ed8b52", "#bb5d54", "#774464", "#493960", "#302e53"],
        "home": [HOT, GOLD, "#ed8b52", "#a35558", "#644363", "#374369", "#253256"],
        "launch": [ICE, TEAL, PETROL, "#205474", "#213c64", "#1d2b50", "#19203d"],
        "space": [IRIS, "#5d4a96", INDIGO, "#292959", "#1e224b", "#151b37", INK],
    }[theme]
    scale = {"ground": 8, "home": 5, "launch": 7, "space": 6}[theme]
    for i in range(6, -1, -1):
        ry = 10 + i * 11
        rx = ry * scale
        if theme == "space":
            for x in range(512):
                y = round(62 - x / 9 + math.sin(x / 40) * 6)
                reach = round((ry / 2 + math.sin(x / 26) * 4) * max(0, 1 - abs(x - sun) / 230))
                if reach > 0:
                    d.line((x, y - reach, x, y + reach), colours[i])
        else:
            d.ellipse((sun - rx, 47 - ry, sun + rx, 47 + ry), colours[i])
    for _ in range(110):
        x, y = rng.randrange(512), rng.randrange(1, 47)
        if theme == "launch" and 107 <= x <= 133 and 5 <= y <= 29:
            continue
        if theme == "space" or 47 - y + abs(sun - x) / scale > 55:
            d.point((x, y), rng.choice((SLATE, SLATE, SILVER, IRIS, LIGHT)))
    for _ in range(7):
        x, y = rng.randint(4, 506), rng.randint(4, 27)
        if theme == "launch" and 107 <= x <= 133 and 5 <= y <= 29:
            continue
        if theme == "space" or 47 - y + abs(sun - x) / scale > 51:
            d.line((x - 1, y, x + 1, y), LILAC)
            d.line((x, y - 2, x, y + 2), TEAL)
            d.point((x, y), LIGHT)
    if theme != "space":
        for _ in range(42):
            x, y = rng.randrange(490), rng.randrange(6, 43)
            if x > sun + scale * 41:
                continue
            index = min(6, int(math.hypot((x - sun) / scale, y - 47) / 11))
            width = rng.randint(10, 65)
            d.rectangle((x, y, x + width, y + rng.randrange(3)), colours[min(6, index + 2)])
            d.line((x - 4, y + 2, x + width // 2, y + 2), colours[index])


def earth(d, rng, center, radius, top):
    # Cross-section of the planet. Blue-white atmospheric rim above broken cloud decks.
    for x in range(max(0, center - radius), min(512, center + radius + 1)):
        y = round(top + radius - math.sqrt(radius ** 2 - (x - center) ** 2))
        for offset, colour in [(-5, "#172e54"), (-2, PETROL), (0, ICE), (1, TEAL),
                               (4, "#286289"), (8, "#254976"), (16, "#193259"), (22, SHADE)]:
            d.line((x, y + offset, x, 70), colour)
        if x % 13 == 0 and y < 57:
            for _ in range(2):
                dy = rng.randint(4, 19)
                a = 1 if center > x else -1
                b = rng.randint(3, 16)
                dy2 = round(b * abs(x - center) / radius)
                d.line((x, y + dy, x + a * b, y + dy - dy2), TEAL if dy < 9 else PETROL, 2)


def planet(d, x, y, r):
    # Draw far and near arcs separately so the rings pass behind the planet.
    def ring(side):
        for i in range(-2 * r, 2 * r + 1):
            h = math.sqrt((2 * r) ** 2 - i * i)
            v = y - round(i / 3 + side * h / 6)
            d.line((x + i, v, x + i, v + 2), INDIGO if side > 0 else IRIS)
            d.point((x + i, v), IRIS if side > 0 else LILAC)
    ring(1)
    for j in range(-r, r + 1):
        w = round(math.sqrt(r * r - j * j))
        tint = IRIS if (j + r) % 9 in (0, 1) else "#695096"
        d.line((x - w, y + j, x + w, y + j), INDIGO)
        d.line((x - w, y + j, x - w + round(w * (r - j) / r), y + j), tint)
        if j < r // 2:
            d.line((x - w, y + j, x - w + 1, y + j), LILAC)
    ring(-1)


def station(im, x, y):
    # A single lattice for the truss, paired solar wings and four docking collars.
    part = Image.new("RGBA", (98, 42))
    d = ImageDraw.Draw(part)
    d.rectangle((1, 19, 96, 22), STEEL)
    d.line((1, 19, 96, 19), SILVER)
    for a in (3, 18, 66, 81):
        for b in (6, 23):
            d.rectangle((a, b, a + 13, b + 12), "#213767", GOLD)
            for i in (4, 8):
                d.line((a + i, b + 1, a + i, b + 11), "#536499")
                d.line((a + 1, b + i, a + 12, b + i), "#536499")
            d.line((a, b, a + 12, b), HOT)
    d.rectangle((47, 0, 50, 41), STEEL)
    d.rectangle((45, 4, 52, 37), SILVER)
    d.rectangle((46, 4, 47, 36), LIGHT)
    for b in (6, 12, 28, 34):
        d.rectangle((44, b, 53, b + 1), COPPER)
    d.rectangle((33, 16, 64, 25), STEEL)
    d.rectangle((33, 16, 64, 21), SILVER)
    d.line((33, 17, 64, 17), LIGHT, 2)
    for a in (35, 40, 56, 61):
        d.rectangle((a, 15, a + 1, 26), INK)
        d.point((a, 20), ICE)
    d.ellipse((41, 13, 56, 28), GOLD, LIGHT)
    d.ellipse((43, 15, 54, 26), INK)
    d.ellipse((45, 17, 52, 24), PETROL, TEAL)
    d.rectangle((46, 18, 49, 20), ICE)
    for i in range(part.width):
        im.alpha_composite(part.crop((i, 0, i + 1, part.height)), (x + i - 49, y - 21 + (49 - i) // 5))


def hills(d, rng, end, day):
    for level, colour in enumerate(("#724062" if day else "#244763", "#373554" if day else "#18334d", SHADE)):
        x, y = -4, 33 + level * 7
        while x < end:
            w = rng.randint(10, 32)
            h = rng.randint(22, 39) + level * 9
            if end < 512:
                h = max(h, 64 + min(0, x + w - end))
            d.polygon([(x, y), (x + w, h), (x + w, 63), (x, 63)], colour)
            if h > y + 4:
                d.line((x, y, x + w, h), "#ac6255" if day and level == 0 else ROCK, 2)
            x, y = x + w, h


def seam(d, rng, width):
    # The ore lens follows the folded rock, with pockets and small exposed copper faces.
    for x in range(width):
        bend = round(5 * math.sin(x / 11) + 2 * math.sin(x / 4))
        depth = 13 + round(x * 48 / width)
        d.line((x, depth + bend, x, 63), INK)
        for level in (0, 15, 28):
            y = depth + bend + level
            d.line((x, y, x, y + 4), ROCK if level == 0 else SHADE)
            d.point((x, y), SLATE)
        y = depth + 9 + bend
        thick = 2 + round(1.8 * math.sin(x / 6))
        if thick > 0:
            d.line((x, y, x, y + thick + 2), RUST)
            if x % 14 < 11:
                d.line((x, y, x, y + thick - 1), COPPER)
                if x % 14 in (2, 3, 4, 8):
                    d.point((x, y), GOLD)
        if rng.randrange(9) == 0:
            d.rectangle((x, y + 11, x + 2, y + 12), TEAL if x % 3 else PETROL)


def tower(d, x, y, base, frame, cross):
    for i in range(y, base, 8):
        d.line((x, i, x + 8, i + 8), cross)
        d.line((x + 8, i, x, i + 8), cross)
        d.line((x - 1, i, x + 9, i), frame)
    for a in (x, x + 8):
        d.rectangle((a, y, a + 1, base), frame)
    d.rectangle((x - 1, y - 2, x + 10, y), frame)
    d.point((x, y - 3), HOT)


def mill(d, x, rng):
    for i, h in [(8, 17), (21, 10), (78, 22)]:
        a = x + i
        for z in range(5):
            b = h - z * 2 - 1
            d.ellipse((a - z * 6, b - 5, a + 5 - z * 4, b + 1), "#584055")
            d.line((a - z * 6, b, a + 3 - z * 4, b), "#724062")
        d.rectangle((a, h, a + 6, 58), SHADE)
        d.rectangle((a + 4, h, a + 5, 58), RUST)
        for y in range(h + 3, 32, 8):
            d.rectangle((a, y, a + 5, y + 2), SLATE)
        d.line((a - 1, h, a + 7, h), INK, 2)
        d.line((a + 4, h, a + 6, h), GOLD)
    for i, h in [(0, 34), (18, 42), (37, 26), (58, 32), (80, 39)]:
        a = x + i
        d.rectangle((a, h, a + 20, 61), INK)
        d.rectangle((a + 2, h + 1, a + 19, h + 8), SHADE)
        d.line((a, h, a + 20, h), COPPER)
        for j in range(2, 20, 4):
            d.rectangle((a + j, h + 4, a + j + 1, h + 6), rng.choice((GOLD, HOT, RUST)))
    d.line((x - 8, 50, x + 48, 50, x + 48, 41, x + 74, 41), STEEL, 4)
    d.line((x - 8, 49, x + 46, 49, x + 46, 39, x + 74, 39), SILVER)
    for i in range(0, 46, 9):
        d.rectangle((x + i, 48, x + i + 1, 52), ROCK)
    for i in (64, 86):
        a = x + i
        d.ellipse((a, 42, a + 16, 55), SLATE)
        d.rectangle((a, 49, a + 16, 63), SLATE)
        d.rectangle((a + 11, 47, a + 16, 63), SHADE)
        d.line((a + 4, 45, a + 4, 58), SILVER, 2)
        d.rectangle((a, 50, a + 16, 52), RUST)
    d.rectangle((x - 12, 57, x + 108, 63), INK)


def rocket(d, x, y, airborne):
    tower(d, x - 25, 16 if airborne else 9, 58, RUST, COPPER)
    for b in (19, 30, 41):
        d.rectangle((x - 24, b, x - (13 if airborne else 5), b + 2), SHADE)
        d.line((x - 24, b, x - (13 if airborne else 5), b), COPPER)
    d.rectangle((x - 35, 53, x + 28, 63), INK)
    d.rectangle((x - 27, 51, x + 19, 54), SLATE)
    for a in (-8, 0, 8):
        v = x + a
        b = y + 37
        d.polygon([(v - 3, b), (v + 3, b), (v + 7, 63), (v - 7, 63)], COPPER)
        d.line((v, b, v, 58), GOLD, 5)
        d.line((v, b, v, 54), HOT, 3)
        if a:
            d.polygon([(v, y + 14), (v + 3, y + 22), (v + 3, b), (v - 3, b), (v - 3, y + 22)], SILVER)
            d.rectangle((v - 2, y + 22, v - 1, b), LIGHT)
            d.rectangle((v - 3, y + 28, v + 3, y + 30), COPPER)
        d.rectangle((v - 3, b - 1, v + 3, b + 1), ROCK)
    d.polygon([(x, y), (x + 5, y + 10), (x + 5, y + 35), (x - 5, y + 35), (x - 5, y + 10)], SILVER)
    d.polygon([(x, y), (x + 1, y + 10), (x + 1, y + 35), (x - 4, y + 35), (x - 4, y + 10)], LIGHT)
    d.rectangle((x - 5, y + 18, x + 5, y + 32), COPPER)
    d.rectangle((x + 2, y + 18, x + 5, y + 32), RUST)
    d.rectangle((x - 3, y + 18, x - 2, y + 32), GOLD)
    d.rectangle((x - 3, y + 10, x + 2, y + 13), INK)
    d.line((x - 2, y + 11, x, y + 11), TEAL)
    for sign in (-1, 1):
        for i, r in [(42, 10), (27, 13), (15, 10), (5, 7)]:
            v = x + i * sign
            d.ellipse((v - r, 61 - r, v + r, 61 + r), SILVER if i > 17 else HOT)
            d.ellipse((v - r, 65 - r, v + r, 65 + r), SLATE if i > 17 else GOLD)


def probe(d, x, y):
    d.line((x - 42, y + 8, x, y), INDIGO)
    d.line((x - 21, y + 4, x, y), TEAL)
    d.line((x - 7, y + 1, x, y), ICE, 2)
    d.polygon([(x, y - 3), (x + 7, y - 3), (x + 14, y), (x, y + 2)], SILVER)
    d.line((x + 2, y - 3, x + 9, y - 3), LIGHT)
    d.rectangle((x + 2, y - 3, x + 3, y + 1), COPPER)
    d.line((x + 7, y - 1, x + 10, y - 1), INK)
    d.polygon([(x + 4, y), (x - 1, y + 6), (x + 9, y)], STEEL)


def banner(theme):
    im = Image.new("RGBA", (512, 64), INK)
    d = ImageDraw.Draw(im)
    rng = Random(theme)
    sun = dict(home=180, ground=296, launch=319, space=206)[theme]
    sky(d, rng, sun, theme)
    if theme in ("home", "ground"):
        home = theme == "home"
        d.ellipse((sun - 13, 16, sun + 13, 42), HOT)
        hills(d, rng, 312 if home else 512, True)
        x = 85 if home else 138
        tower(d, x, 18, 60, INK, ROCK)
        d.line((x + 4, 18, x - 52, 39), INK, 3)
        d.line((x + 4, 17, x - 52, 38), SLATE)
        d.line((x + 4, 16, x + 23, 55), INK, 3)
        d.ellipse((x, 12, x + 8, 20), INK, GOLD)
        d.point((x + 4, 16), GOLD)
        seam(d, rng, 119 if home else 186)
        mill(d, 105 if home else 355, rng)
        if home:
            earth(d, rng, 455, 540, 38)
            planet(d, 365, 18, 12)
            rocket(d, 253, 9, False)
            station(im, 444, 30)
        else:
            for a in (460, 478, 496):
                tower(d, a, 28, 60, SHADE, ROCK)
            d.rectangle((453, 28, 511, 32), INK)
            d.line((453, 28, 511, 28), RUST)
            d.rectangle((449, 50, 511, 63), INK)
            for a in range(456, 511, 6):
                d.line((a, 53, a + 2, 53), GOLD)
            for a in range(175, 350, 30):
                d.rectangle((a, 42, a + 3, 63), INK)
                d.line((a, 42, a + 11, 53), INK, 2)
            d.rectangle((139, 39, 355, 42), INK)
            d.line((139, 39, 355, 39), COPPER)
            for a in range(208, 265, 16):
                d.ellipse((a + 2, 28, a + 12, 34), ROCK)
                d.polygon([(a, 31), (a + 14, 31), (a + 11, 37), (a + 3, 37)], SHADE)
                d.line((a, 31, a + 14, 31), GOLD)
                d.line((a + 3, 33, a + 11, 33), RUST)
                for b in (a + 3, a + 9):
                    d.rectangle((b, 37, b + 2, 39), INK)
    elif theme == "launch":
        hills(d, rng, 512, False)
        crescent = Image.new("1", (28, 27))
        mask = ImageDraw.Draw(crescent)
        mask.ellipse((0, 3, 21, 24), 1)
        mask.ellipse((5, 0, 27, 22), 0)
        d.bitmap((109, 3), crescent, ICE)
        for a in (52, 432):
            d.polygon([(a - 9, 60), (a, 32), (a + 9, 60)], SHADE)
            d.pieslice((a - 16, 8, a + 16, 40), 35, 215, SILVER)
            d.pieslice((a - 14, 12, a + 14, 40), 35, 120, STEEL)
            d.pieslice((a - 9, 14, a + 9, 34), 35, 215, STEEL)
            d.line((a - 13, 15, a + 13, 33), LIGHT, 2)
            d.line((a, 24, a + 9, 11), STEEL, 2)
            d.rectangle((a + 8, 9, a + 11, 12), COPPER)
        for a in (161, 188, 232, 371):
            tower(d, a, 31 - a % 14, 57, SHADE, ROCK)
            d.line((a + 2, 29 - a % 14, a + 2, 23 - a % 14), SHADE)
            d.point((a + 2, 22 - a % 14), GOLD)
        for a, b, w in ((-5, 45, 86), (121, 42, 92), (158, 34, 54), (397, 43, 86), (462, 38, 58)):
            d.rectangle((a, b, a + w, 57), INK)
            d.line((a, b, a + w, b), PETROL)
            for v in range(a + 3, a + w - 3, 6):
                d.rectangle((v, b + 3, v + 3, b + 5), rng.choice((TEAL, ICE, PETROL, SHADE)))
        d.rectangle((0, 54, 512, 63), INK)
        for a in range(0, 512, 14):
            d.line((a, 55, a + 4, 55), TEAL)
        rocket(d, 312, 2, True)
    else:
        planet(d, 212, 30, 26)
        earth(d, rng, 22, 410, 23)
        station(im, 388, 32)
        probe(d, 108, 11)
        probe(d, 478, 44)
    return cut_corners(im, 6)


def night_sky(d, rng):
    # Deep blue behind the graph. The dusty violet bands and star clusters
    # follow the outer edges instead of making a second set of graph lines.
    for y in range(432):
        t = max(0, 120-y) // 12
        d.line((0, y, 767, y), (13+t, 22+t, 37+2*t))
    for x in range(768):
        h = round(46 - x/3 + 7*math.sin(x/32) + 2*math.sin(x/9))
        for span, colour in [(65, "#141d34"), (44, "#1a203d"), (25, "#202343"), (12, "#28284b")]:
            w = round(span * (1 + .07*math.sin(x/8) + .12*math.sin(x/19)))
            d.line((x, h-w, x, h+w), colour)
        if x % 7 == 0:
            y = h + rng.randint(-28, 28)
            d.line((x, y, x-rng.randrange(3, 25), y+3), "#1b213c", rng.randint(1, 3))
    for _ in range(950):
        x, y = rng.randrange(768), rng.randrange(410)
        colour = rng.choice(("#192a3b", "#172536", "#203047", "#273549"))
        if 130 < x < 638 and 85 < y < 363:
            d.point((x, y), colour)
        elif rng.randrange(10):
            d.point((x, y), rng.choice((colour, "#3b4a62", "#283c54")))
        else:
            d.line((x-1, y, x+1, y), "#2a3a57")
            d.line((x, y-2, x, y+2), "#2a3a57")
            d.point((x, y), rng.choice(("#6a5870", "#475c70", "#386273")))


def atmosphere(d, rng):
    # A limb cropped at both ends remains legible across aspect ratios.
    # Broken cloud bands slope along the atmospheric shell.
    for x in range(520, 768):
        y = round(math.sqrt(306**2 - (x-791)**2)) - 178
        for offset, colour in [(40, "#101b2f"), (21, "#14233a"), (11, "#172e45"),
                               (5, "#1e394e"), (2, "#285263"), (0, "#436572"),
                               (-2, "#234a5e"), (-6, "#1a3951"), (-11, "#182e46"),
                               (-18, "#172941"), (-31, "#132136"), (-48, "#101b30")]:
            if y+offset >= 0:
                d.line((x, y+offset, x, 0), colour)
        if x % 4 == 0:
            gap = rng.randint(6, 51)
            length = rng.randrange(3, 20)
            slope = round((791-x)*length/(y+178))
            tint = "#234257" if gap < 15 else "#1a324a" if gap < 32 else "#15253b"
            d.line((x, y-gap, x-length, y-gap-slope), tint, rng.randint(1, 3))


def skyline(im, rng):
    d = ImageDraw.Draw(im)
    # Glowing haze above the smelter fades to a cold ridge in the east.
    for x in range(768):
        west = max(0, 1 - ((84-x)/163)**2)
        east = max(0, 1 - ((694-x)/165)**2)
        for i in range(1, 21):
            y = round(384 - (20-i)*(5*west+5*east+1))
            d.line((x, y, x, 431), (13+round(i*(4*west+.8*east)),
                                    22+round(i*(1.45*west+2.2*east)),
                                    37+round(i*(1.2*west+2.4*east))))
    for _ in range(64):
        x = rng.choice([rng.randrange(160), rng.randrange(615, 768)])
        y = rng.randrange(319, 379)
        if rng.randrange(3):
            d.line((x, y, x+rng.randrange(6, 40), y), "#3b2b38" if x < 200 else "#1d2d43")
    for depth, colour in enumerate(("#1c2739", "#132033", "#0b1322")):
        x, y = -8, 385
        while x < 768:
            width = rng.randint(8, 34)
            h = round(390 + depth*14 + rng.randint(-12, 9) - abs(x-384)**2/4500)
            d.polygon([(x, y), (x+width, h), (x+width, 431), (x, 431)], colour)
            if h > y + 5 and not depth:
                d.line((x, y, x+width, h), "#263648")
            x, y = x+width, h
    # Reuse the mill from the ground banner in silhouette. Chimneys,
    # windows, pipe joints and the loading bridge catch the furnace glow.
    works = Image.new("RGBA", (136, 66))
    mill(ImageDraw.Draw(works), 18, rng)
    shade = ImageOps.colorize(works.convert("L"), "#050b18", "#b26842", "#382435", midpoint=125)
    im.paste(shade, (16, 345), works)
    d.line((116, 383, 188, 403), "#080f1f", 6)
    d.line((116, 380, 188, 400), "#684442")
    for x in (133, 162, 184):
        y = 384 + round((x-116)*20/72)
        for j in range(y, 419, 7):
            d.line((x, j, x+7, j+7, x+7, j, x, j+7, x, j), "#080f1f")
    # A ground tracking dish against the opposite ridge.
    for x, y, r in ((633, 373, 16), (696, 345, 29)):
        dark = "#0a1322"
        d.polygon([(x, y), (x-r//3, 410), (x+r//3, 410)], dark)
        arc = []
        for i in range(-r, r+1):
            depth = r * (.2 - .65*(i/r)**2)
            arc.append((x+round(.82*i+.57*depth), y+round(.82*depth-.57*i)))
        focus = (x-round(.7*r), y-r)
        d.polygon(arc, dark)
        d.line([arc[0], focus, arc[-1]], "#365268")
        d.line([arc[0], arc[-1]], "#527186", 2)
        d.line([focus, (x, y)], dark, 2)
        d.line(arc, "#162438")
        d.rectangle((focus[0]-1, focus[1]-1, focus[0]+1, focus[1]+1), "#527186")
        d.line((x, y+4, x+2, y+26), "#20384c")
        d.rectangle((x-5, y+10, x+5, y+13), "#20384c")
    for a in range(0, 768, 9):
        y = round(420 - abs(a-383)**2 / 4100 + rng.randint(-5, 5))
        d.rectangle((a, y, a+10, 431), "#080f1d")
        if a < 193 or a > 580:
            d.line((a, y, a+7, y), "#263044")
            if rng.randrange(2):
                d.line((a+2, y+4, a+5, y+4), "#78443c" if a < 193 else "#204a5d")


def canvas():
    """Fixed screen layer drawn once by Quest Enhance behind each chapter."""
    im = Image.new("RGBA", (768, 432), INK)
    d = ImageDraw.Draw(im)
    rng = Random("CTC night shift")
    night_sky(d, rng)
    # Small survey satellite. Offset the panel rows to tilt the arrays
    # without resampling a second copy of the banner's station.
    d.line((33, 46, 80, 34), "#44516a", 2)
    for base in (33, 63):
        for x in range(base, base+18):
            y = 54-x//4
            d.line((x, y-5, x, y+5), "#353d62" if (x-base)%4 == 0 else "#151e3a")
            for j in (-5, 0, 5):
                d.point((x, y+j), "#454767")
    d.line((53, 29, 60, 51), "#3e4965", 2)
    for x in range(51, 62):
        y = 54-x//4
        d.line((x, y-4, x, y+4), "#212c48" if x%4 else "#555671")
        d.point((x, y+4), "#576584")
    d.rectangle((55, 39, 58, 42), "#131d37", "#6c5670")
    atmosphere(d, rng)
    skyline(im, rng)
    return im


def matches(path, expected):
    if not path.is_file():
        return False
    with Image.open(path) as actual:
        return (actual.mode == expected.mode and actual.size == expected.size
                and actual.tobytes() == expected.tobytes())


def white_contrast(image):
    """Worst-case sRGB contrast against white, before client compositing."""
    def linear(c):
        c /= 255
        return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4

    lightest = max(.2126*linear(r) + .7152*linear(g) + .0722*linear(b)
                   for _, (r, g, b, _) in image.getcolors(image.width*image.height))
    return 1.05/(lightest+.05)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the generated PNGs")
    args = parser.parse_args()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
    scenes = {name: banner(name) for name in ("home", "ground", "launch", "space")}
    scenes.update({f"tab{i}": plate(p) for i, p in enumerate(TABS)})
    scenes["canvas"] = canvas()
    backdrop = scenes["canvas"]
    if backdrop.getextrema()[3] != (255, 255):
        parser.error("The chapter background must be opaque")
    quiet = backdrop.crop((154, 108, 614, 324))
    for area, image, minimum in (("canvas", backdrop, 5), ("center", quiet, 12)):
        ratio = white_contrast(image)
        print(f"{area} minimum contrast with white {ratio:.2f}:1")
        if ratio < minimum:
            parser.error(f"{area} contrast below {minimum}:1")
    for name, expected in scenes.items():
        path = OUT / f"{name}.png"
        if args.write and not matches(path, expected):
            expected.save(path)
        if not matches(path, expected):
            parser.error(f"Missing or out of date: {path}")
        colours = expected.getcolors(maxcolors=expected.width * expected.height)
        print(name, expected.size, sum(c[3] > 0 for _, c in colours), "visible colours")


if __name__ == "__main__":
    main()
