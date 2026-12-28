"""Offline mock-up of chapter art and geometry. No game or screenshot access.

python -B tools/quests/preview.py --pages welcome works launch orbit --write review.png
Defaults to every chapter and no output file. Markers stand in for item models.
"""

import argparse
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

if __package__:
    from . import art, atlas, campaign
else:
    import art, atlas, campaign


@lru_cache(None)
def texture(name):
    with Image.open(art.OUT / (name + ".png")) as source:
        return source.convert("RGBA")


def mockup(key, book, size, font):
    page = book[key]
    page["links"], hidden = atlas.layout(page)
    locations = {q["id"]: (q["x"], q["y"]) for q in page["quests"]}
    locations.update(page["links"])
    decorations = list(atlas.decorations(key, page, book))
    # QuestScreen uses 1.5 * zoom for image units and another zoom / 4
    # between centers with the bundled FTBQ theme (quest_spacing = 1).
    step = 7 / 6
    boxes = [(x*step, y*step, w/2, h/2) for _, x, y, w, h, *_ in decorations]
    boxes.extend((x*step, y*step, .675, .675) for x, y in locations.values())
    left = min(x-w for x, _, w, _ in boxes)
    right = max(x+w for x, _, w, _ in boxes)
    top = min(y-h for _, y, _, h in boxes)
    bottom = max(y+h for _, y, _, h in boxes)
    width, height = size
    scale = min(width*.80/(right-left), height*.90/(bottom-top))

    def center(x, y):
        return (round(width/2 + (step*x - (left+right)/2)*scale),
                round(height/2 + (step*y - (top+bottom)/2)*scale))

    view = texture("canvas").resize(size, Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(view)
    for name, x, y, w, h, title, _ in decorations:
        u, v = center(x, y)
        tw, th = round(w*scale), round(h*scale)
        tab = texture(name).resize((tw, th), Image.Resampling.NEAREST)
        view.alpha_composite(tab, (u-tw//2, v-th//2))
        if title:
            points = max(5, int(min(th*.61, tw*.82/len(title))))
            draw.text((u, v), title, anchor="mm", fill="white", font=font(points))
    for q in page["quests"]:
        for parent in q["needs"]:
            if (parent, q["id"]) not in hidden:
                draw.line([center(*locations[parent]), center(*locations[q["id"]])],
                          "#645661", max(1, round(scale*.10)))
    nodes = {q["id"]:q for q in page["quests"]}
    for name, xy in locations.items():
        u, v = center(*xy)
        radius = round(scale*(.675 if name.endswith("_exit") or name == "g_0600" else .5))
        frame = (u-radius, v-radius, u+radius, v+radius)
        edge,fill = "#9da2a8","#393a40"
        if name in page["links"]:
            draw.ellipse(frame,fill,"#8db3da")
        elif name.endswith("_exit"):
            draw.polygon([(u,v-radius),(u+radius,v),(u,v+radius),(u-radius,v)],fill,edge)
        elif nodes[name]["optional"]:
            draw.rounded_rectangle(frame,radius*.3,fill,edge)
        elif name=="g_0600" or len(nodes[name]["needs"])>1:
            sides = 6 if name=="g_0600" else 16
            shape = []
            for i in range(sides):
                angle = 2*pi*i/sides
                r = radius*(.8 if sides==16 and i%2 else 1)
                shape.append((round(u+r*cos(angle)),round(v+r*sin(angle))))
            draw.polygon(shape,fill,edge)
        else:
            draw.ellipse(frame,fill,edge)
        gap = radius//3
        draw.rectangle((u-gap, v-gap, u+gap, v+gap), "#b1a693")
    return view


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", nargs="+", choices=[p[1] for p in atlas.PAGES])
    parser.add_argument("--size", nargs=2, type=int, default=[768, 432], metavar=("WIDTH", "HEIGHT"))
    parser.add_argument("--font", default="C:/Windows/Fonts/msyh.ttc")
    parser.add_argument("--write", type=Path, help="Write or replace the labelled PNG mock-up")
    args = parser.parse_args()
    width, height = args.size
    if width < 384 or height < 216:
        parser.error("Use at least 384 x 216 pixels per view")
    if args.write and args.write.suffix.lower() != ".png":
        parser.error("Use a .png output path")

    @lru_cache(None)
    def font(points):
        return ImageFont.truetype(args.font, points)

    book = {key: page for key, _, page in campaign.read_pages()}
    pages = args.pages or list(book)
    columns = 1 if len(pages) == 1 else 2
    sheet = Image.new("RGB", (columns*width, ((len(pages)+columns-1)//columns)*(height+32)), "#0a0f1a")
    draw = ImageDraw.Draw(sheet)
    for i, key in enumerate(pages):
        view = mockup(key, book, (width, height), font)
        x, y = (i % columns)*width, (i // columns)*(height+32)
        sheet.paste(view, (x, y+32))
        draw.text((x+10, y+16), book[key]["title"], font=font(15), anchor="lm", fill="#d9ecff")
        draw.text((x+width-10, y+16), "离线示意 · 节点占位", font=font(13), anchor="rm", fill="#85a7ba")
    if args.write:
        sheet.save(args.write)
    print(f"{len(pages)} offline mock-ups at {width} x {height}", args.write or "(read-only)")


if __name__ == "__main__":
    main()
