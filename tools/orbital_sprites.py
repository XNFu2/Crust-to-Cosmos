"""Check the five orbital sprites by default. Use --write to regenerate their PNGs.

--preview emits a base64 PNG to stdout for visual inspection without writing a sheet.
"""
import argparse
from base64 import b64encode
from colorsys import rgb_to_hsv
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw


TARGET = Path(__file__).resolve().parents[1] / "minecraft/kubejs/assets/crust_to_cosmos/textures/item"
# CTC silver, gold, cyan, amethyst. Each material reads from shadow to highlight.
COLORS = {
    "k":"383940", "s":"63656c", "m":"9a9ea1", "l":"d0d6d4", "w":"fffdf4",
    "b":"87512d", "o":"d58a35", "y":"ffd55e",
    "d":"163750", "t":"24677a", "a":"289eaa", "c":"61e1d5", "i":"c5fff1",
    "p":"583b75", "u":"8754ba", "f":"c686fc", "h":"f5d8ff",
    "r":"843c35", "g":"cd5331", "x":"ff9451", "n":"ffcc80",
    "A":"6c245e", "B":"ae3375", "C":"e44b87", "D":"ff94b2", "E":"ffe1ec",
}
SPRITES = {
    # Two opposing facets meet along the bright beam channel.
    "beam_crystal": """
................
......BBBB......
.....BDDECA.....
....BDEEDCCA....
...BDEDDCCCBA...
..BDEDCBCBBBAA..
.BDEDCCAttaaAAp.
.BECCBaciiicABp.
.BDaciiicatBBup.
.BciiaABCCCBAup.
..AaABBCCCBAup..
...AABCDCBAup...
....AADCBAup....
.....AABAup.....
......Appp......
................
""",
    # Dense crushed oxide. Keep the individual blue-green grains in angular clusters.
    "flux_concentrate": """
................
................
.......sss......
......sllmk.....
.....simmskk....
....sccasmmsk...
...slatsslsask..
..slmsllsmaccsk.
..smsmmssmctmsk.
.siccskacskmlmsk
.scatmlcctsmmssk
kmmsssslmskkttsk
.kskammsskmtask.
..kkssktasskkk..
....kkkkkkk.....
................
""",
    # A hot diagonal billet, with cool titanium skin and an exposed cut end.
    "plasma_billet": """
................
..........sss...
.........swwls..
........swwlmsk.
.......swllmsxk.
......swllmsngk.
.....sllwmsngrk.
....sllwmsngxk..
...sllwmsngxk...
..sllwmsngxk....
.slllmssgxk.....
.slmnngxrk......
.smxnngrk.......
.ksxggrk........
..kkkkk.........
................
""",
    # Wide locking cassette with a central optical port and paired contacts.
    "orbital_cartridge": """
................
....ssssssss....
...swkkmmkkmk...
..ssmllllllmkk..
.swlllllmlmmmms.
.swmboyyyyyobmk.
.slsboksskobssk.
.sskkkdttdkkksk.
.smmsdciicdsmmk.
.slmsdttttdsmsk.
.smmssddddssmsk.
.sllmmssssmmmsk.
..ksboybbyobsk..
...kkkkkkkkkk...
................
................
""",
    # Narrow return ampoule. Transparent space separates the glass and specimen.
    "orbital_sample": """
.....ssssss.....
....sliillmk....
....soyyoook....
.....kssssk.....
....ic....ic....
...iii.....ic...
...ii...f...c...
...i...fhf..c...
...i..fhhfu.c...
...i.ufhfuc.a...
...i.fufuci.a...
...c.cuuci..a...
....ciicccca....
....slilllmk....
....ksmssmsk....
.....kkkkkk.....
""",
}


def render(name, art):
    rows = art.strip().splitlines()
    if len(rows) != 16 or any(len(row) != 16 for row in rows):
        raise ValueError((name, [(i, row) for i,row in enumerate(rows) if len(row) != 16]))
    keys = "".join(rows)
    palette = {key: bytes.fromhex(COLORS[key]) + b"\xff" for key in set(keys) - {"."}}
    if not 7 <= len(palette) <= 12:
        raise ValueError(f"{name}: {len(palette)} colors ({''.join(sorted(palette))})")
    pixels = b"".join(palette.get(key, bytes(4)) for key in keys)
    return Image.frombytes("RGBA", (16,16), pixels)


def preview(images):
    # Tenfold grid and two inventory scales on a slot grey background.
    sheet = Image.new("RGB", (840,276), "#8b8b8b")
    draw = ImageDraw.Draw(sheet, "RGBA")
    for i, sprite in enumerate(images):
        for scale, y in ((10,4), (3,176), (2,236)):
            x = 168*i + (168-16*scale)//2
            size = 16*scale
            view = sprite.resize((size,size), Image.Resampling.NEAREST)
            sheet.paste(view,(x,y),view)
            if scale == 10:
                for step in range(0,161,10):
                    draw.line((x+step,y,x+step,y+160), fill=(30,30,30,37))
                    draw.line((x,y+step,x+160,y+step), fill=(30,30,30,37))
    data = BytesIO()
    sheet.save(data, "PNG")
    print(b64encode(data.getvalue()).decode("ascii"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true", help="write the five PNG files")
    group.add_argument("--preview", action="store_true", help="print the preview PNG as base64")
    args = cli.parse_args()
    images = {key:render(key, art) for key, art in SPRITES.items()}
    if args.preview:
        preview(images.values())
        return
    for name, sprite in images.items():
        path = TARGET / (name + ".png")
        if args.write:
            sprite.save(path)
        with Image.open(path) as saved:
            if saved.size != (16,16) or saved.mode != "RGBA" or saved.tobytes() != sprite.tobytes():
                raise SystemExit(f"Outdated sprite: {path}")
        # Count metal face pixels; exclude the dark outer contour from the finish.
        metal = [rgb_to_hsv(*(v/255 for v in bytes.fromhex(COLORS[k])))
                 for k in SPRITES[name] if k in "smlw"]
        finish = ""
        if metal:
            sat = sum(c[1] for c in metal)/len(metal)
            light = sum(c[2] for c in metal)/len(metal)
            if sat > 0.10:
                raise SystemExit(f"{name}: metal too saturated")
            finish = f"  metal S={sat:.1%} V={light:.1%}"
        print(f"{name:20} {len(sprite.getcolors())-1:2} colors{finish}")


if __name__ == "__main__":
    main()
