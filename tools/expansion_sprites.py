"""Hand-pixelled expedition and dragon items. Requires Pillow.

python -B tools/expansion_sprites.py           # compare pixels on disk (read only)
python -B tools/expansion_sprites.py --preview # write review sheets only
python -B tools/expansion_sprites.py --write   # update the listed item PNGs

Preview uses the compact pre-redesign sheet in notes/tasks/expansion/textures.
The existing orbital sprites provide the shared palette and grid reader.
"""
import argparse
from colorsys import rgb_to_hsv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from orbital_sprites import COLORS, SPRITES, TARGET, render


OUT = Path(__file__).resolve().parents[1] / "notes/tasks/expansion/textures"
ART = {
    # Iron reef. Gold travels from an irregular fissure to an even bonding layer.
    "meteoric_blank": """
................
........ssss....
......sswwlls...
....sswlllmmms..
...slwlmmssssmk.
..slmmmssoylmsk.
..smmssbolllmsk.
.slssbyolmmssmk.
.swlyolmmssmmmk.
.sllllmssmmsskk.
.kmmmmmssssskk..
..kssmssmskk....
...ksssskk......
....kkkk........
................
................
""",
    "meteoric_laminate": """
................
................
.......ss.......
.....sswwss.....
...sswwllwwss...
.sswwllwwlllmss.
swlllwwllllmmmms
ksllwlllllmmmssk
kossllllmmmssyok
kmoobsmllssyobmk
.kkmboossyobmkk.
...kkmboobmkk...
.....kkmmkk.....
.......kk.......
................
................
""",
    # Prism belt. The same mint light is first visible inside the split stone.
    "spectral_geode": """
................
......ssss......
....ssllwlss....
...smmuhhfumk...
..slufhuffupmk..
..sufupddpupmk..
.smpfhpdddpfumk.
.slpupddddphfmk.
.smupddddiufppk.
.smufpddhifupsk.
..sphuuficupmk..
..ksfuhhfuumsk..
...ksmpupmmsk...
.....kkkkkk.....
................
................
""",
    "spectral_prism": """
................
.........uuuuu..
.......uuhhhfup.
......uhhhfficp.
.....uhhffiicup.
....uhffiiccfup.
...uhffiiccfuup.
..uhhfiiccufup..
..uhfiicuffup...
.ufhficuffup....
.uficcufupp.....
.uicaufupp......
.ufufuupp.......
.puuupp.........
..ppp...........
................
""",
    # Opposed copper coils suspend iron between two steel pole shoes.
    "ferrous_probe": """
.....ssssss.....
....swwlllmk....
...slmksmskmk...
..rrssssssssrr..
.rnnxxnnxxxxggr.
.gxxggggggggggr.
.gxgrrrrrrrrggr.
rnxxr......rnxgr
rgggr......rgggr
rnxxr..ss..rnxgr
rgggr.swls.rgggr
.slmk.slmk.slmk.
.swlk..kk..sllk.
.slmk......smmk.
.kssk......kssk.
................
""",
    # A dispersive prism sits above a slotted cyan sensor array.
    "spectral_probe": """
.......uu.......
......uhhu......
......uhfp......
.....uhifup.....
.....uicffp.....
....uhccffup....
....uicuffup....
.ssuhccuuffupss.
.swpicuuuffupmk.
.slmuhffpuupmlk.
.slmsppppppsmsk.
.swwllllllllmmk.
.slmtctcctctmsk.
.ksmtctcctctmsk.
..kkksssssskkk..
.....kkkkkk.....
""",
    # Three tuned resonators sit inside the arms of a receiving dish.
    "resonance_probe": """
................
.......BB.......
.......ED.......
....BB.DC.BB....
.ss.ED.DC.ED.ss.
swk.DC.DC.DC.smk
slk.CB.CB.CB.smk
smk.BB.CB.BB.smk
.slk...BB...smk.
.slmss....ssmmk.
..slwlsllslmmk..
...sllllllmmk...
....sssssskk....
....swllllmk....
....smksskmk....
.....kkkkkk.....
""",
    # Clipped chart with a rising track, a bright destination and edge contacts.
    "warp_trace": """
................
...ssssssssss...
..swwlllllllms..
..slddddddddmk..
..sldttttitdmk..
..sldtttciidmk..
..sldttcaitdmk..
..sldtaatttdmk..
..sldattttadmk..
..sldccttttdmk..
..sldicdddddmk..
..slmlllllmmmk..
..smyoyoyoyomk..
..ksoooooooosk..
...kkkkkkkkkk...
................
""",
    # Amber and violet share the four points of a navigation dial.
    "binary_telescope": """
.......ss.......
......swls......
....sswllmss....
...sllskksmlk...
..swkkkyfkkklk..
..slkkkyfkkkmk..
.slkkkyyffkkkmk.
swmkyyywhfffksmk
slmkbooyffuuksmk
.kmkkkoyfukkksk.
..kmkkkyfkkksk..
..kmkkkofkkksk..
...kmsskkssmk...
....kkmllmkk....
......kmmk......
.......kk.......
""",
    # The twin cargo grows two violet points directly from a gold-bearing seam.
    "paired_sample": """
................
.........uu.....
...ss...uhfu....
..slms.uhhfu..u.
.swlmspfhfup.ufp
.slmsupffuupuhfp
.smmspfuuupuhfup
.ssmbyouppufufp.
slmoyywobuffup..
slmbyollmbuupkk.
.smboollmmppmsk.
..ksmmsmmssmsk..
...kssmsssskk...
....kkkkkkk.....
................
................
""",
    # Angular breccia breaks down into a silver nodule and loose amethyst fines.
    "dragon_breccia": """
................
.....sssss......
....slllmlss....
..ssmuppmufms...
.sllufupmufpsk..
.smuhfupslupsk..
.smufBmmsmmllmk.
.smpusmllspfumk.
.smlmsufupshfuk.
..smufhfBmpfupk.
..kspfufBpmmsk..
...kppBppsmk....
....kmmsssk.....
.....kkkkk......
................
................
""",
    "iridium_nodule": """
................
................
.......sss......
.....sswlls.....
....swllmlms....
...swicmslmls...
..slwwlmsmmlmk..
..slmlssllmsmk..
..smmmswwlmmsk..
..ksmsliclsssk..
...ksmmlmsmmk...
....ksmsssmk....
.....kkkkkk.....
................
................
................
""",
    "dragon_concentrate": """
................
................
................
........uu......
.......uhfp.....
......uffuBp....
.....ufhfuup.u..
...uupffBpfhfpp.
..uhfuBuChfufup.
.uffuChfufpuuBup
ufhupfhfuupDfuBp
puffuuBBpfCfupup
.ppuBAfufupuppp.
...pppupAppp....
................
................
""",
    # Opposed copper windings seat either side of a bright rotor hub.
    "foundry_rotor": """
.....ssssss.....
...sswllllmss...
..slmgxgxgxmsk..
.slmxnnxnxnxmsk.
.slggddlmddggmk.
slgxwldlmdllxgmk
slgdllsccsmmdgmk
slgddscwicsddgmk
smgddsciicsddgmk
smgdmmsccsmmdgmk
kmgxmmdmsdmmsgsk
.kmggddmsddggsk.
.kmsgrgxgxggssk.
..kmmrrrrrrssk..
...kkmssssmkk...
.....kkkkkk.....
""",
    # A cut insert with a keyed gold tongue and an open violet socket.
    "phase_insert": """
................
......ssss......
.....swwllk.....
....slshhsms....
...slsuhhupms...
..slshuffuupms..
.swshuf..fuupmk.
.slshfp..pfupsk.
..slpfuppufpsk..
...smpuffupsk...
....smyyyymk....
....soyyoyok....
.....boyyob.....
.....byooyb.....
......bbbb......
................
""",
}

PREVIOUS = ("meteoric_blank", "meteoric_laminate", "paired_sample",
            "spectral_geode", "spectral_prism", "warp_trace",
            "ferrous_probe", "spectral_probe", "binary_telescope")
NEW = ("resonance_probe", "dragon_breccia", "iridium_nodule",
       "dragon_concentrate", "foundry_rotor", "phase_insert")
LABELS = dict(zip(PREVIOUS + NEW, (
    "陨铁坯", "陨铁复合板", "双相星岩", "辉光晶洞", "星辉棱镜", "跃迁观测记录",
    "磁选探头", "分光探头", "双谱导航仪", "共振探头", "含龙角砾岩", "铱结核",
    "龙精矿", "星海铸造转子", "双相嵌片",
), strict=True))


def audit(name, sprite):
    # s/m/l/w carry the neutral steel finish. k is the silhouette.
    face = [rgb_to_hsv(*(v / 255 for v in bytes.fromhex(COLORS[key])))
            for key in ART[name] if key in "smlw"]
    stats = ""
    if face:
        saturation = sum(hsv[1] for hsv in face) / len(face)
        brightness = sum(hsv[2] for hsv in face) / len(face)
        if saturation > .1:
            raise SystemExit(f"{name}: excessive metal saturation")
        stats = f"  metal S={saturation:.1%} V={brightness:.1%}"
    alpha = sprite.getchannel("A")
    if name in {"ferrous_probe", "spectral_probe", "resonance_probe",
                "meteoric_laminate", "warp_trace", "binary_telescope",
                "foundry_rotor", "phase_insert"}:
        if alpha.tobytes() != alpha.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes():
            raise SystemExit(f"{name}: silhouette off horizontal center")
    print(f"{name:20} {len(sprite.getcolors()) - 1:2} colors{stats}")


def slot(sheet, image, cx, cy, scale, grid=False):
    size = scale * 16
    x, y = cx - size // 2, cy - size // 2
    draw = ImageDraw.Draw(sheet, "RGBA")
    draw.rectangle((x - scale, y - scale, x + size + scale - 1, y + size + scale - 1),
                   fill="#8b8b8b")
    scaled = image.resize((size, size), Image.Resampling.NEAREST)
    sheet.paste(scaled, (x, y), scaled)
    if grid:
        for i in range(0, size + 1, scale):
            draw.line((x + i, y, x + i, y + size), fill=(0, 0, 0, 42))
            draw.line((x, y + i, x + size, y + i), fill=(0, 0, 0, 42))


def preview(images, font_path):
    font = ImageFont.truetype(font_path, 17)
    small = ImageFont.truetype(font_path, 13)
    sheet = Image.new("RGB", (1020, 870), "#20242d")
    draw = ImageDraw.Draw(sheet)
    draw.text((18, 18), "物品重绘    /    左为原图，右为新版", fill="#81e4d6", font=font)
    with Image.open(OUT / "before.png") as before:
        for i, name in enumerate(PREVIOUS):
            x, y = 170 + 340 * (i % 3), 65 + 192 * (i // 3)
            draw.text((x, y), LABELS[name], anchor="mm", font=font)
            old = before.crop((16 * i, 0, 16 * (i + 1), 16))
            for dx, icon in ((-1, old), (1, images[name])):
                slot(sheet, icon, x + dx * 58, y + 76, 6)
                slot(sheet, icon, x + dx * 137, y + 76, 2)
            draw.text((x, y + 146), name, anchor="mm", font=small, fill="#a9bdce")
    draw.text((18, 635), "新增物品    /    6× 与 2×", fill="#81e4d6", font=font)
    for i, name in enumerate(NEW):
        x = 85 + 170 * i
        draw.text((x, 684), LABELS[name], anchor="mm", font=font)
        slot(sheet, images[name], x - 20, 760, 6)
        slot(sheet, images[name], x + 56, 760, 2)
        draw.text((x, 834), name, anchor="mm", font=small, fill="#a9bdce")
    sheet.save(OUT / "comparison.png")
    grid = Image.new("RGB", (1000, 810), "#20242d")
    draw = ImageDraw.Draw(grid)
    for i, name in enumerate(PREVIOUS + NEW):
        x, y = 100 + 200 * (i % 5), 100 + 270 * (i // 5)
        slot(grid, images[name], x, y, 10, grid=True)
        slot(grid, images[name], x - 28, y + 127, 3)
        slot(grid, images[name], x + 28, y + 127, 2)
        draw.text((x + 57, y + 127), str(len(images[name].getcolors()) - 1),
                  anchor="lm", font=small, fill="#a9bdce")
    grid.save(OUT / "pixel-grid.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write expedition item PNGs")
    parser.add_argument("--preview", action="store_true", help="write two review sheets")
    parser.add_argument("--font", default="msyh.ttc", help="CJK font for review sheets")
    args = parser.parse_args()
    if ART.keys() != LABELS.keys() or ART.keys() & SPRITES.keys():
        raise SystemExit("Missing label or conflicting orbital sprite")
    images = {name: render(name, art) for name, art in ART.items()}
    for name, sprite in images.items():
        audit(name, sprite)
    if args.preview:
        preview(images, args.font)
        if not args.write:
            return
    for name, sprite in images.items():
        path = TARGET / f"{name}.png"
        if args.write:
            sprite.save(path)
        with Image.open(path) as saved:
            if saved.mode != "RGBA" or saved.size != (16, 16) or saved.tobytes() != sprite.tobytes():
                raise SystemExit(f"Outdated sprite: {path}")
    print(f"Verified {len(images)} item PNGs.")


if __name__ == "__main__":
    main()
