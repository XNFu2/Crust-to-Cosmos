"""Original CTC menu ornaments, journey banners and bilingual copy. No file writes."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

QUEST = Path("kubejs/assets/crust_to_cosmos/textures/quests")
ICE = "#79E3F1"
GOLD = "#FFBC62"
PEARL = "#E7FAFF"
CHAPTERS = (("ground", "minerals", "#69DEFF"), ("launch", "launch", "#FFD074"),
            ("space", "orbit", "#C7A3FF"))
COPY = {
    "journey": ("旅程一览", "Journey"),
    "intro": ("从脚下的第一条矿脉，到星海铸造核心。", "From your first vein to the Stellar Foundry Core"),
    "ground": ("地面时代", "Industry"),
    "ground1": ("沿着矿脉采铁，炼钢，架起电网。", "Mine iron, make steel, build a grid."),
    "ground2": ("照蓝图组装第一件工业控制单元。", "Build an Industrial Control Unit."),
    "launch": ("发射时代", "Liftoff"),
    "launch1": ("给火箭加注燃料，给宇航服充氧。", "Fuel the rocket. Fill your suit."),
    "launch2": ("采集月球样本，乘火箭返回地球。", "Bring lunar samples back to Earth."),
    "space": ("深空时代", "Deep Space"),
    "space1": ("随空间站一起跃迁到月球轨道。", "Warp the station to lunar orbit."),
    "space2": ("用远征材料制成星海铸造核心。", "Craft the Stellar Foundry Core."),
    "back": ("返回主菜单", "Back to Title"),
    "startup": ("正在加载资源", "Loading resources"),
    "reload": ("正在重新加载资源", "Reloading resources"),
}
LOCALES = ("zh_cn", "en_us")
NEAREST = Image.Resampling.NEAREST


def plate(d, box, cut, fill, line):
    x, y, r, b = box
    points = [(x+cut,y),(r-cut,y),(r,y+cut),(r,b-cut),(r-cut,b),(x+cut,b),(x,b-cut),(x,y+cut)]
    d.polygon(points, fill, line)


def frame(w, h, cut, color, edge):
    im = Image.new("RGBA", (w,h))
    d = ImageDraw.Draw(im)
    plate(d, (0,0,w-1,h-1), cut, color, edge)
    plate(d, (3,3,w-4,h-4), cut-2, None, "#20364A")
    for x, u in ((0,1), (w-1,-1)):
        for y, v in ((0,1), (h-1,-1)):
            d.line([(x+u*(cut+10),y), (x+u*cut,y), (x,y+v*cut), (x,y+v*(cut+10))], ICE)
    return im


def rails(w, gap, color):
    im = Image.new("RGBA", (w,9))
    d = ImageDraw.Draw(im)
    for start, u in ((0,1), (w-1,-1)):
        x = start+u*(w-gap)//2
        d.line((start,4,x,4), "#578298")
        d.line((start,4,start+u*2,4), "#AFE0F0")
        d.polygon([(x-2,4),(x,2),(x+2,4),(x,6)], color)
    return im


def icon(im, source, name, x, y, size):
    with Image.open(source/"sidebar"/(name+".png")) as image:
        im.alpha_composite(image.convert("RGBA").resize((size,size), NEAREST), (x,y))


def journey_button(source, base, state):
    im = base.copy()
    d = ImageDraw.Draw(im)
    d.line((11,12,47,12), "#467785")
    for i, (_, badge, _) in enumerate(CHAPTERS):
        icon(im, source, badge, 7 + 15*i, 6, 12)
    for x in (151,156):
        d.line([(x,9),(x+3,12),(x,15)], GOLD if state == "hover" else ICE)
    return im


def banner(source, theme, badge, color, compact):
    w,h = (300,52) if compact else (576,84)
    im = Image.new("RGBA", (w,h))
    d = ImageDraw.Draw(im)
    plate(d, (0,0,w-1,h-1), 6, "#050E1B", "#41617A")
    plate(d, (2,2,w-3,h-3), 5, "#0C1D32", "#233F58")
    left = 169 if compact else 190
    pw, ph = w-left-5, h-8
    with Image.open(source/"orbit"/(theme+".png")) as pic:
        center = .62 if theme == "launch" and compact else .72
        scene = ImageOps.fit(pic.convert("RGB"), (pw,ph), NEAREST, centering=(center,.5))
    # Darken only the edge beneath the text. Preserve the original pixel silhouettes.
    fade = 67 if compact else 152
    mask = Image.new("L", (pw,1))
    mask.putdata([round(255*max(0,min(1,(x-20)/fade))**1.5) for x in range(pw)])
    im.paste(scene, (left,4), mask.resize((pw,ph), NEAREST))
    d.rectangle((3,10,4,h-11), fill=color)
    icon(im, source, badge, *((53,6,12) if compact else (61,11,18)))
    count = [name for name, *_ in CHAPTERS].index(theme)+1
    for i in range(count):
        x = w-13-7*i
        d.polygon([(x,10),(x+3,10),(x,15),(x-3,15)], color)
    return im


def art(game):
    source = game/QUEST
    with Image.open(source/"orbit/canvas.png") as pic:
        yield "journey", pic.convert("RGB")
    yield "panel", frame(217,274,10,(4,15,30,181),"#52788D")
    yield "version_rule", rails(175,158,GOLD)
    yield "journey_rule", rails(306,120,GOLD)
    yield "loading_rule", rails(204,126,ICE)
    bar = Image.new("RGBA", (102,30))
    d = ImageDraw.Draw(bar)
    plate(d, (0,0,101,29), 5, (4,15,30,190), "#41627B")
    d.line((51,7,51,22), "#44657A")
    for x in (8,88):
        d.line((x,0,x+5,0), ICE)
    yield "toolbar", bar
    for theme, badge, color in CHAPTERS:
        for compact in (False, True):
            yield theme+("_small" if compact else ""), banner(source, theme, badge, color, compact)
