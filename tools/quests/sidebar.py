"""Original 12px FTB Quests chapter icons and sidebar. See docs/QUEST_SIDEBAR.md."""
from argparse import ArgumentParser
from io import BytesIO
from math import hypot
from pathlib import Path
from random import Random
import re

from PIL import Image, ImageDraw, ImageFont

if __package__:
    from .atlas import GROUP_ORDER, PAGES, filename
else:
    from atlas import GROUP_ORDER, PAGES, filename


ROOT = Path(__file__).resolve().parents[2]
TEXTURES = Path("crust_to_cosmos/textures/quests/sidebar")
THEME = Path("ftbquests/ftb_quests_theme.txt")
COLORS = [
    ("#F0FAFF", "#8CBCEA", "#426490", "#FFD074"),
    ("#69DEFF", "#3599CA", "#1C547E", "#FFBB68"),
    ("#FFD074", "#D78435", "#854528", "#67DEFF"),
    ("#C7A3FF", "#885FD5", "#4C3789", "#7BEEFF"),
    ("#7DE7BC", "#3BA590", "#215765", "#F7C266"),
]
HIGHLIGHT = ("#960C284E", "#85142246")

# Designed at the size used by ChapterPanel.ChapterButton.draw. A one-pixel
# bevel is computed from the silhouette. + marks highlights and * accents.
GLYPHS = {
    "welcome": ".....+ ..*..# ....###. ....###. .####+#### ....###. ....###. .....#..* .....+",
    "works": "...#### ..###### .##..###.## .#..##.### ...##..## ..##.### .##..## ##..## #....#",
    "ritual": "....# ...##..* ..### ..#### .###### .##+### ##+++### ###*#### .###### ..####",
    "minerals": "....# ...### ...#+#..# .#.###.## ###.##### ###.####. ###.###. .#####.. ..###...",
    "steel": ".##....## .##....## .##.#..## .####.### .######## .##+##### .##**#### .##**#### ##########",
    "workshop": "...#### ..##..## .######## .##++++## .######## .#......# .##.**.## .######## ..######",
    "roots": "......#### .....##### .....###.. ##..##.... ####.#.... .#####.... ...##..... ....#...** ....###### ...#######",
    "stock": "########## ###+##+### ########## .##.##.##. .......... ########## ###+##+### ##########",
    "avionics": "....## ....## ....## ...#### .######## ########## ....## ...#### ..######",
    "heavy": "########## ########## ....## ...#### ..###### .......... #..****..# ########## ##########",
    "solar": "....** .#..*..# ..#...# ...###.. **##+##.** ...### ..#...# .#..*..# ....**",
    "pneumatic": "..###### .##....## ##......## #.....**.# #...+**..# #...**...# ##......## .##....## ..######",
    "logic": "##......## ##......## .##....## ..##..## ...#### ....## ....## ....** ....**",
    "network": "..#.#.#. .######## ##......## .#.####.#. ##.#++#.## .#.####.#. ##......## .######## ..#.#.#.",
    "spirit": "...#### ..###### .######## .##.##.## .##.##.## .######## .###**### .##.##.## .#..##..#",
    "launch": "....## ...#### ...#### ...#**# ...#**# ..###### .######## .#.####.# ...**** ....**",
    "return": "...### ..## .##.....* ## ##....* ## .##....## ..###### ...####",
    "atom": ".##....## #..#..#..# #...##...# .#......#. ..#.**.#.. .#......#. #...##...# #..#..#..# .##....##",
    "matter": "....## ...#### ..##..## .##....## .#..**..#. .##....## ..##..## ...#### ....##",
    "reef": ".......** #.....** ##..#..* ### .#### ..####... ...##.... ..##..... .######",
    "power": "...#..# ..#....# .#.####.# #.##**##.# #.#****#.# #.##**##.# .#.####.# ..#....# ...#..#",
    "mill": "...#### ....## ..###### ..#....# ..#.**.# ..#.**.# ..###### ....## ...####",
    "quantum": "..##### .#....## #.####.## #.#..#..# #.#**#..# #.####..# ##.....## .#######",
    "orbit": "....## ###.##.### #+#.##.#+# ########## #+#.##.#+# ###.##.### ....## ...####",
    "astro": "......#### .....##### ....##+### .....#### ...** .#**...... .##.....## ####..#### ##########",
    "cosmos": "....## ...#### ..##++## .###++### ###.**.### .###++### ..##++## ...#### ....##",
    "deep": "....# .+..#..+ ..##### ...#*# ####+#### ...#*# ..##### .+..#..+ ....#",
    "market": ".######## ########## ##**##**## ##..##..## .#......# .#..**..# .######## .########",
    "tools": "......## .....##..# .....##..# ....##### ...### ...## ..## .## ##",
    "energy_map": "....#### ...#### ..#### .#### .######## ....#### ...#### ...### ..## ..#",
}


def badge(key, group):
    light, mid, dark, accent = COLORS[group]
    rows = GLYPHS[key].split()
    w = max(map(len, rows))
    if max(w, len(rows)) > 11:
        raise ValueError(f"Oversize glyph {key}")
    icon = Image.new("RGBA", (12, 12))
    ink = {(x + (12-w)//2, y + (12-len(rows))//2): c
           for y, row in enumerate(rows) for x, c in enumerate(row) if c != "."}
    for x, y in ink:
        icon.putpixel((x, y+1), (*bytes.fromhex(dark[1:]), 255))
    pen = ImageDraw.Draw(icon)
    for (x, y), c in ink.items():
        edge = (x-1, y) not in ink or (x, y-1) not in ink
        pen.point((x, y), {"+": "#F8FFFF", "*": accent}.get(c, light if edge else mid))
    return icon


def panel():
    # Stretched by FTB Library. Keep the centre dark and avoid fixed row markings.
    im = Image.new("RGB", (132, 288))
    for y in range(im.height):
        for x in range(im.width):
            blue = max(0, 1 - hypot(x - 124, y + 12) / 152)
            violet = max(0, 1 - hypot(x - 139, y - 284) / 118)
            im.putpixel((x, y), (8 + int(19*violet), 15 + int(24*blue + 6*violet),
                                 30 + int(31*blue + 30*violet)))
    d = ImageDraw.Draw(im)
    rng = Random(471)
    for _ in range(86):
        x, y = rng.randrange(2, 130), rng.randrange(1, 287)
        d.point((x, y), rng.choice(("#17263E", "#212446", "#1D2641")))
    for x, y in [(123, 17), (127, 73), (124, 152), (126, 236), (5, 272)]:
        d.line((x-1, y, x+1, y), "#315579")
        d.line((x, y-1, x, y+1), "#315579")
        d.point((x, y), "#5982A6")
    for i, color in [(14, "#1E2240"), (5, "#212446"), (2, "#252648"), (0, "#161D3C")]:
        d.ellipse((49-i, 244-i, 279+i, 474+i), fill=color if not i else None, outline=color)
    for i in [0, 8]:
        d.arc((15-i, 271-i, 172+i, 355+i), 206, 324, "#212446")
    d.line((0, 0, 0, 287), "#1F3A55")
    d.line((131, 0, 131, 287), "#365574")
    d.line((131, 0, 131, 17), "#69DEFF")
    d.line((131, 268, 131, 287), "#A189E2")
    return im


def assets(pages):
    if set(GLYPHS) != {p[1] for p in pages}:
        raise ValueError(f"Check atlas.PAGES and GLYPHS: {set(GLYPHS) ^ {p[1] for p in pages}}")
    images = {key: badge(key, group) for group, key, *_ in pages}
    images["panel"] = panel()
    return images


def render(images):
    files = {THEME: f"""[*]
chapter_panel_background: crust_to_cosmos:textures/quests/sidebar/panel.png
selected_chapter_highlight_1: {HIGHLIGHT[0]}
selected_chapter_highlight_2: {HIGHLIGHT[1]}
""".encode("ascii")}
    for key, image in images.items():
        stream = BytesIO()
        image.save(stream, format="PNG")
        files[TEXTURES / (key + ".png")] = stream.getvalue()
    return files


GROUPS = ["", "Ⅰ  地面时代", "Ⅱ  发射时代", "Ⅲ  深空时代", "+  实用指南"]


def preview(images, destination, font):
    """Four open-group examples. Header item, font and progress states are illustrative."""
    unit = 3
    width, height = 120 * unit, 284 * unit
    face = ImageFont.truetype(font, 8*unit)
    label = ImageFont.truetype(font, 6*unit)
    board = Image.new("RGB", (width*4 + 5*18, height+90), "#070C18")
    pen = ImageDraw.Draw(board)
    pen.text((18, 12), "地壳与星海    /    章节导航", font=face, fill="#D8F2FF")
    pen.text((board.width-18, 18), "离线示意    ·    单组展开", font=label, fill="#84ACD1", anchor="ra")
    for active, selected in enumerate(("minerals", "launch", "orbit", "tools"), 1):
        view = images["panel"].resize((width, height), Image.Resampling.NEAREST)
        d = ImageDraw.Draw(view, "RGBA")

        def text(x, y, value, color):
            d.text((x*unit, y*unit), value, font=face, fill=color, anchor="lm")

        def chapter(key, title, y):
            if key == selected:
                start, end = (bytes.fromhex(c[1:]) for c in HIGHLIGHT)
                for i in range(14):
                    a, r, g, b = [round(x + (z-x)*i/13) for x, z in zip(start, end)]
                    d.rectangle((unit, (y+i)*unit, width-unit-1, (y+i+1)*unit-1),
                                (r, g, b, a))
                d.rectangle((unit, y*unit, width-unit-1, (y+14)*unit-1),
                            outline=(128, 128, 128, 192), width=unit)
            x = 2 if key == "welcome" else 9
            icon = images[key].resize((12*unit, 12*unit), Image.Resampling.NEAREST)
            view.paste(icon, (x*unit, (y+1)*unit), icon)
            text(x+14, y+7, title, "#00A6A6" if key == selected else "#A6A6A6")

        # The real file button still shows the pack's existing item stack.
        d.rectangle((3*unit, 4*unit, 13*unit, 14*unit), fill="#6F6871", outline="#9999A0", width=unit)
        for x, y in ((4, 6), (7, 8), (6, 11), (10, 5), (10, 10)):
            d.rectangle((x*unit, y*unit, (x+2)*unit-1, (y+2)*unit-1), fill="#C5856B")
        text(16, 9, "任务书", "#DDEFFF")
        chapter("welcome", PAGES[0][2], 18)
        y = 32
        for group in GROUP_ORDER:
            points = [(4, 7), (10, 7), (7, 10)] if group == active else [(5, 6), (8, 9), (5, 12)]
            d.polygon([(x*unit, (y+dy)*unit) for x, dy in points], fill="#AAAABB")
            text(15, y+9, GROUPS[group], COLORS[group][0])
            y += 18
            if group == active:
                for n, key, title, *_ in PAGES:
                    if n == group:
                        chapter(key, title, y)
                        y += 14
        board.paste(view, (active*18 + (active-1)*width, 56))
    pen.text((18, height+60), "字体、顶栏物品与进度色仅供参考。章徽按游戏内 12 × 12 绘制。", font=label, fill="#84ACD1")
    destination.parent.mkdir(exist_ok=True, parents=True)
    board.save(destination)


def check_book(root):
    book = root / "minecraft/config/ftbquests/quests"
    groups = (book / "chapter_groups.snbt").read_text(encoding="utf-8")
    if re.findall(r'id:\s*"([^"]+)"', groups) != [f"47C10{g}0000000000" for g in GROUP_ORDER]:
        raise ValueError("Unexpected sidebar group order")
    locale = (book / "lang/zh_cn.snbt").read_text(encoding="utf-8")
    for group, label in enumerate(GROUPS[1:], 1):
        expected = f'chapter_group.47C10{group}0000000000.title: "&{COLORS[group][0]}{label}"'
        if expected not in locale:
            raise ValueError(f"Missing group label {expected}")
    for group, key, *_ in PAGES:
        path = book / "chapters" / (filename(key, group) + ".snbt")
        data = path.read_text(encoding="utf-8")
        expected_group = f"47C10{group}0000000000" if group else ""
        if f'\tgroup: "{expected_group}"' not in data:
            raise ValueError(f"Wrong sidebar group in {path}")
        icon = re.search(r'^\ticon: (.+)$', data, re.MULTILINE)
        if not icon or f'"ftbquests:icon": "crust_to_cosmos:textures/quests/sidebar/{key}.png"' not in icon[1]:
            raise ValueError(f"Missing chapter badge in {path}")


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=ROOT, help="pack instance or staging directory")
    cli.add_argument("--write", action="store_true", help="write theme and badges")
    cli.add_argument("--check-book", action="store_true", help="check campaign output references")
    cli.add_argument("--preview", type=Path, help="write a separate offline PNG")
    cli.add_argument("--font", default="C:/Windows/Fonts/msyh.ttc", help="CJK font for preview only")
    args = cli.parse_args()
    images = assets(PAGES)
    out = args.root / "minecraft/kubejs/assets"
    stale = []
    for location, content in render(images).items():
        path = out / location
        if not path.exists() or path.read_bytes() != content:
            if args.write:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
            else:
                stale.append(str(location))
    if args.preview:
        preview(images, args.preview, args.font)
    if args.check_book:
        check_book(args.root)
    print(f"{len(PAGES)} chapter badges, 1 panel, 1 theme; {len(stale)} stale")
    if stale:
        raise SystemExit("\n".join(stale))


if __name__ == "__main__":
    main()
