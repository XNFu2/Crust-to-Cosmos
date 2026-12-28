"""Audit the Unusual End / Blueprint trim fix, read-only.
python -B tools/trim_check.py [--game minecraft] [--log path/to/latest.log]
Set CTC_MINECRAFT_CLIENT_JAR if the local Prism library isn't available.
"""
import argparse
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import BadZipFile, ZipFile

from PIL import Image
from local_mc import client_jar

ROOT = Path(__file__).resolve().parents[1]
TAG = "data/blueprint/tags/trim_material/generates_overrides.json"
ATLAS = "assets/minecraft/atlases/blocks.json"
BASE = "trims/color_palettes/trim_palette"
LAYER = {"trims/items/" + part + "_trim" for part in ("helmet", "chestplate", "leggings", "boots")}


def require(ok, note):
    if not ok:
        raise ValueError(note)


def pixels(jar, path):
    with Image.open(BytesIO(jar.read("assets/minecraft/textures/" + path + ".png"))) as im:
        rgba = im.convert("RGBA")
        return im.size, {rgba.getpixel((x, y)) for y in range(im.height) for x in range(im.width)}


def check(game, vanilla):
    contributors = []
    mods = sorted((game / "mods").glob("*.jar"))
    for path in mods:
        with ZipFile(path) as archive:
            if TAG in archive.namelist():
                contributors.append(path)
    require(len(contributors) == 1 and contributors[0].name.startswith("unusualend-"),
            "Recheck replace:true against current providers: " + str([p.name for p in contributors]))
    layer = game / "kubejs"
    tag = json.loads((layer / TAG).read_bytes())
    source, = json.loads((layer / ATLAS).read_bytes())["sources"]
    trim = lambda name: name.removeprefix("minecraft:")
    require(tag.get("replace") is True and len(set(tag["values"])) == len(tag["values"]) == 4,
            "Expected exactly four replacement trim materials")
    require(trim(source["type"]) == "paletted_permutations" and trim(source["palette_key"]) == BASE
            and {trim(n) for n in source["textures"]} == LAYER and len(source["textures"]) == 4,
            "Unexpected item atlas source")
    with ZipFile(contributors[0]) as ue, ZipFile(vanilla) as mc:
        old = json.loads(ue.read(TAG))["values"]
        require(len(old) == 4, "Upstream changed the original tag")
        palette_size, keys = pixels(mc, BASE)
        for texture in LAYER:
            _, colors = pixels(mc, texture)
            require(any(c[3] and c in keys for c in colors), "Palette mismatch for " + texture)
        expected = {}
        for item, material in zip(old, tag["values"], strict=True):
            ns, name = material.split(":")
            data = json.loads(ue.read(f"data/{ns}/trim_material/{name}.json"))
            require(data["ingredient"] == item, "Unexpected ingredient for " + material)
            asset = data["asset_name"]
            palette = "trims/color_palettes/" + asset
            size, colors = pixels(ue, palette)
            require(size == palette_size and any(c[3] for c in colors), "Invalid palette " + palette)
            expected[asset] = palette
        require(len(expected) == 4 and expected == {k: trim(v) for k, v in source["permutations"].items()},
                "Atlas permutations do not cover all four materials")
    print(f"{len(mods)} JARs, 1 provider ({contributors[0].name}), 4 trim IDs, 16 item layers")


def check_log(path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    require(any("Done (" in s and "For help" in s for s in lines), "No completed server start in log")
    require(any("LMFTCommon" in s for s in lines), "No LMFT evidence in log")
    errors = [s for s in lines if re.search(r"Couldn't load (?:certain entries within the )?tag |a bit cooked", s)]
    require(not errors, f"{len(errors)} tag warnings, first: " + (errors[0][:300] if errors else ""))
    print("Completed dedicated server startup, no tag warnings in supplied log")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--game", type=Path, default=ROOT / "minecraft")
    ap.add_argument("--log", type=Path)
    args = ap.parse_args()
    try:
        check(args.game, client_jar())
        if args.log:
            check_log(args.log)
    except (BadZipFile, OSError, ValueError, KeyError, TypeError) as err:
        sys.exit(f"Trim check failed: {err}")
