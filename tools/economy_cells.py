"""Compare the store's cell PNGs. --write updates only these ten, --preview emits a base64 PNG.

Requires Pillow. The preview reads vanilla reference items from the local 1.21.1 client.
"""
import argparse
from local_mc import client_jar
from base64 import b64encode
from colorsys import rgb_to_hsv
from io import BytesIO
from zipfile import ZipFile

from PIL import Image, ImageDraw

from orbital_sprites import COLORS, TARGET


# Silver cartridge, turquoise infinity glyph and an eight-pixel material window.
CASE = """
...ssssssssss...
..swwwwwwwwllk..
.swlkkkkkkkklmk.
.slkiickkccckls.
.slckkkcckkkcls.
.slckkkackkkals.
.slkccakkacckms.
.smlssssssssmmk.
.slk00000000kmk.
.slk00000000kmk.
.slk00000000kmk.
.slk00000000kmk.
.slk00000000kmk.
.smmkkkkkkkkmsk.
..kslslslslsmk..
...kkkkkkkkkk...
""".strip().splitlines()

BRICK = '22212222 11101111 33333333 12222221 01111110'
CONCRETE = '22222222 22222222 22222221 22222111 22211111'
WINDOWS = {
    'dirt': ('70412b 965e3e c49058 dfb184', '21221131 10321211 21112210 33212021 10101110'),
    'snow_block': ('72a7cc a4d4ee e2f7fd fffdf4', '33333333 23332333 22222232 12221222 11011121'),
    'stone_bricks': ('53555d 898989 babcb8 686970', BRICK),
    'bricks': ('783829 a9533e d97e5a edcaaa', BRICK),
    'deepslate_bricks': ('242332 424355 636676 333442', BRICK),
    'gravel': ('645a61 8a777b b3a49f d5c3bb', '23112322 11223011 32011232 10122310 21211001'),
    'sand': ('ad7d4e dab369 edd991 fff3c4', '33222332 22213222 12322211 22112122 11022110'),
    'glass': ('29667a 66adc1 afdce5 fffdf4', '32222232 23000302 20003002 20030032 22222221'),
    'white_concrete': ('a5acbd c9ccd3 ebece8', CONCRETE),
    'black_concrete': ('171720 20202b 30313b', CONCRETE),
}


def cartridge(material):
    tones, sample = WINDOWS[material]
    rows = CASE.copy()
    for y, line in enumerate(sample.split(), 8):
        rows[y] = rows[y].replace('00000000', line)
    if len(rows) != 16 or any(len(row) != 16 for row in rows):
        raise ValueError(material)
    palette = COLORS | {str(i): rgb for i, rgb in enumerate(tones.split())}
    pixels = [bytes.fromhex(palette[key]) + b'\xff' if key != '.' else bytes(4)
              for key in ''.join(rows)]
    image = Image.frombytes('RGBA', (16, 16), b''.join(pixels))
    if not 7 <= len(image.getcolors()) - 1 <= 12:
        raise ValueError(f'Palette too large or small: {material}')
    return image


def preview(images):
    sheet = Image.new('RGB', (840, 544), '#8b8b8b')
    grid = ImageDraw.Draw(sheet, 'RGBA')
    for i, icon in enumerate(images):
        for scale, top in ((10, 4), (2, 352), (3, 436)):
            size = 16 * scale
            x = (i % 5) * 168 + (168 - size) // 2
            y = top + (i // 5) * (168 if scale == 10 else size + 4)
            view = icon.resize((size, size), Image.Resampling.NEAREST)
            sheet.paste(view, (x, y), view)
            if scale == 10:
                for step in range(0, 161, 10):
                    grid.line((x + step, y, x + step, y + 160), fill=(25, 25, 25, 36))
                    grid.line((x, y + step, x + 160, y + step), fill=(25, 25, 25, 36))
    client = client_jar()
    with ZipFile(client) as jar:
        for i, name in enumerate(('iron_ingot', 'diamond', 'amethyst_shard', 'glass_bottle', 'nether_star')):
            asset = jar.read('assets/minecraft/textures/item/' + name + '.png')
            icon = Image.open(BytesIO(asset)).convert('RGBA').resize((32, 32), Image.Resampling.NEAREST)
            sheet.paste(icon, (i * 168 + 30, 352), icon)
    buf = BytesIO()
    sheet.save(buf, 'PNG')
    print(b64encode(buf.getvalue()).decode())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--preview', action='store_true')
    args = cli.parse_args()
    images = {key: cartridge(key) for key in WINDOWS}
    if args.preview:
        preview(images.values())
        return
    metal = [rgb_to_hsv(*(v / 255 for v in bytes.fromhex(COLORS[key])))
             for key in ''.join(CASE) if key in 'smlw']
    saturation = sum(color[1] for color in metal) / len(metal)
    light = sum(color[2] for color in metal) / len(metal)
    if saturation > .10:
        raise ValueError('Case too saturated')
    print(f'Case S={saturation:.1%} V={light:.1%}')
    for key, icon in images.items():
        path = TARGET / f'infinity_{key}_cell.png'
        if args.write:
            icon.save(path)
        with Image.open(path) as saved:
            if saved.mode != 'RGBA' or saved.size != (16, 16) or saved.tobytes() != icon.tobytes():
                raise SystemExit(f'Stale cell art: {path}')
        print(f'{key:20} {len(icon.getcolors()) - 1} colors')


if __name__ == '__main__':
    main()
