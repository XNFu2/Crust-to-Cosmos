"""Python 3.11+. Check the 0.5.0 excavator overlay, or --stage only its JS.

Run from the pack root: python -B tools/ig_excavator.py [--stage]
Checks data files and the installed JARs, without starting Minecraft or reading saves.
"""
import argparse
import json
import re
import tomllib
from collections import defaultdict
from pathlib import Path
from ctc_paths import outputs
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
MC = ROOT / "minecraft"
SCRIPT = Path("kubejs/server_scripts/recipe/veins/excavator.js")
TARGET = outputs(ROOT) / "0.5.0/overlay/minecraft" / SCRIPT
IE = "immersiveengineering"
IG = "immersivegeology"
MIX = IE + ":mineral_mix"

# Percent of successful draws. Plain mineral names are IG normal ore.
# Put host rock in the ore pool itself. IE normalizes spoils separately.
POOLS = {
    "banded_iron": dict(hematite=60, magnetite=20, mc_dripstone_block=20),
    "auricupride": dict(cuprite=35, copper=35, gold=20, hematite=10),
    "rich_auricupride": dict(gold=60, copper=40),
    "lazulitic_intrusion": {"#c:ores/lapis": 75, "gold": 15, "#c:dusts/sulfur": 10},
    "chalcopyrite": {"cuprite": 40, "magnetite": 20, "copper": 15, "hematite": 10, "#c:dusts/sulfur": 15},
    "galena": {"galena": 30, "sphalerite": 15, "lead": 10, "smithsonite": 10,
               "silver": 10, "gold": 5, "#c:dusts/sulfur": 20},
    "laterite": dict(bauxite=55, hematite=20, ilmenite=15, millerite=10),
    "uraninite": dict(poor_uraninite=3, poor_monazite=5, lead=10, mc_cobbled_deepslate=52, mc_gravel=30),
    "wolframite": dict(cassiterite=20, wolframite=55, magnetite=15, pyrolusite=10),
    "mephitic_quarzite": {"gold": 20, "mc_nether_quartz_ore": 60, "#c:dusts/sulfur": 20},
    "pentlandite": {"millerite": 35, "magnetite": 10, "mc_basalt": 5, "#c:dusts/sulfur": 10,
                    "molybdenite": 15, "vanadinite": 15, "zircon": 10},
    "immersive_mechanical:chromite": dict(chromite=50, magnetite=30, bauxite=20),
    "immersivetechnology:dolomite": {"mc_calcite": 60, "mc_dripstone_block": 20,
                                     "#c:ores/magnesium": 10, "chromite": 10},
    # IG supplies cooperite in the IE namespace. Keep the original names for old saves.
    "cooperite": dict(poor_platinum=1, poor_millerite=25, mc_cobbled_deepslate=44, mc_gravel=30),
    "immersivegeology:coal_seam": dict(lignite=63, bituminous=27, mc_gravel=10),
    "immersivegeology:contact_metamorphic_deposit": dict(poor_bauxite=25, poor_hematite=25, mc_calcite=50),
    "immersivegeology:sandstone_deposit": dict(poor_uraninite=1, mc_quartz_block=25, mc_sandstone=74),
}

# Other conflicting IE/IG definitions. Prefer IG yields, with IE's narrower
# biome requirements so the override cannot open up new biomes for rare drops.
PIN = {"ancient_seabed", "beryl", "bituminous_coal", "cinnabar", "hardened_clay_pan", "silt"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def recipes():
    sources = defaultdict(dict)
    models = set()
    tags = set()
    for path in sorted((MC / "mods").glob("*.jar")):
        with ZipFile(path) as jar:
            for name in jar.namelist():
                if name.startswith(f"assets/{IG}/models/item/") and name.endswith(".json"):
                    models.add(Path(name).stem)
                if not name.startswith("data/") or not name.endswith(".json"):
                    continue
                if "/tags/item/" in name:
                    tags.add(name[5:-5].replace("/tags/item/", ":"))
                if "/recipe/" not in name:
                    continue
                raw = jar.read(name)
                if MIX.encode() not in raw:
                    continue
                row = json.loads(raw)
                if row.get("type") != MIX:
                    continue
                rid = name[5:-5].replace("/recipe/", ":")
                # IE TagOutput accepts single-item ingredients and direct item stacks.
                for entry in row["ores"] + row["spoils"]:
                    out = entry["output"]
                    if "item" in out:
                        out["id"] = out.pop("item")
                sources[rid][path.name] = row
    return sources, models, tags


def output(key):
    if key.startswith("#"):
        return {"tag": key[1:]}
    if key.startswith("mc_"):
        return {"id": "minecraft:" + key[3:]}
    return {"id": IG + ":" + ("poor_ore_" + key[5:] if key.startswith("poor_") else "normal_ore_" + key)}


def recipe_id(name):
    mod, _, path = name.rpartition(":")
    return (mod or IE) + ":mineral/" + path


def build():
    sources, models, tags = recipes()
    pools = {recipe_id(k): v for k, v in POOLS.items()}
    pinned = {recipe_id(k) for k in PIN}
    selected = set(pools) | pinned
    current = (MC / SCRIPT).read_text("utf8")
    previous = {recipe_id(k) for k in re.findall(r"mix\('([^']+)'", current)}
    previous.update(k.replace(":recipe/", ":") for k in re.findall(r"event\.json\('([^']+)'", current))
    require(previous and previous <= selected, f"Check existing script IDs: {previous - selected}")
    require(selected <= sources.keys(), f"Missing JAR recipes: {selected - sources.keys()}")
    config = tomllib.loads((MC / "config/immersivegeology-server.toml").read_text("utf8"))
    allowed = {k.lower(): v["dimension_whitelist"] for k, v in config["ores"].items()}
    rows = {}
    conflicts = 0
    rare_sources = set()
    for rid, variants in sorted(sources.items()):
        native = next(iter(variants.values()))
        if any(row != native for row in variants.values()):
            conflicts += 1
            require(rid in selected, f"Unresolved JAR conflict: {rid}")
        if rid in selected:
            require(len(variants) <= 2, f"Unexpected additional supplier: {rid}")
            native = next((v for p, v in variants.items() if p.startswith("ImmersiveGeology-")), native)
            row = dict(native)
            if rid in pinned:
                ie = next((v for p, v in variants.items() if p.startswith("ImmersiveEngineering-")), None)
                require(ie is not None, f"Missing IE definition: {rid}")
                row["biome_predicates"] = ie["biome_predicates"]
            else:
                pool = pools[rid]
                require(sum(pool.values()) == 100 and min(pool.values()) > 0, f"Bad percentages: {rid}")
                row["ores"] = [{"chance": v / 100, "output": output(k)} for k, v in pool.items()]
                for entry in row["ores"]:
                    out = entry["output"]
                    if "tag" in out:
                        require(out["tag"] in tags, f"Missing tag definition: {out}")
                    elif out["id"].startswith(IG + ":"):
                        require(out["id"].split(":")[1] in models, f"Missing IG item model: {out}")
            require(row.get("neoforge:conditions", []) in ([], [{"type": "neoforge:mod_loaded", "modid": IE}]),
                    f"Check load conditions: {rid}")
            rows[rid] = row
        else:
            row = native
        check_policy(rid, row, allowed)
        for entry in row["ores"]:
            key = next(iter(entry["output"].values()))
            if key.endswith(("poor_ore_uraninite", "poor_ore_platinum", "poor_ore/cobaltite")):
                rare_sources.add((rid, key))
    require(rare_sources == {
        (recipe_id("uraninite"), IG + ":poor_ore_uraninite"),
        (recipe_id("immersivegeology:sandstone_deposit"), IG + ":poor_ore_uraninite"),
        (recipe_id("cooperite"), IG + ":poor_ore_platinum"),
        (recipe_id("immersivegeology:magmatic_sulfide_complex"), "c:poor_ore/cobaltite"),
    }, f"Check uranium, platinum and cobalt supply: {sorted(rare_sources)}")
    print(f"{len(sources)} mineral mixes, {conflicts} conflicting IDs, {len(rows)} overrides")
    return rows


def check_policy(rid, row, allowed):
    require(row["weight"] > 0 and 0 <= row["fail_chance"] < 1 and row["ores"] and row["spoils"], rid)
    overworld = ["minecraft:is_overworld"] in row["biome_predicates"]
    nether = ["minecraft:is_nether"] in row["biome_predicates"]
    require(overworld != nether, f"Check biome predicates: {rid}")
    for entry in row["ores"] + row["spoils"]:
        key = next(iter(entry["output"].values()))
        require(not re.search("draconium|dragon_breccia|thori|iridium|osmium", key), f"{rid}: {key}")
        m = re.fullmatch(r"(?:immersivegeology:|c:)(?:poor|normal|rich)_ore[_/](.+)", key)
        if m and overworld:
            require("minecraft:overworld" in allowed[m[1]], f"Out-of-dimension ore: {rid} -> {key}")
        if "platinum" in key or "uran" in key:
            total = sum(e["chance"] for e in row["ores"] if not e.get("conditions"))
            require(overworld and ":poor_ore_" in key and entry in row["ores"]
                    and 0 < entry["chance"] <= .03 * total, f"Rare ore: {rid} -> {key}")
        if "cobalt" in key:
            require(nether and key == "c:poor_ore/cobaltite", f"Check cobalt: {rid} -> {key}")


def render(rows):
    lines = ["// Generated by tools/ig_excavator.py --stage. One override per original recipe ID.",
             "ServerEvents.generateData('after_mods', event => {"]
    for rid, row in rows.items():
        key = rid.replace(":", ":recipe/")
        lines.append(f"    event.json('{key}', " + json.dumps(row, separators=(",", ":")) + ")")
    return "\n".join([*lines, "})", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", action="store_true", help="Write only the candidate excavator.js")
    args = parser.parse_args()
    try:
        expected = render(build())
        require(TARGET.resolve() == TARGET, "Refusing a redirected overlay path")
        if args.stage:
            TARGET.parent.mkdir(parents=True, exist_ok=True)
            TARGET.write_text(expected, encoding="utf8", newline="\n")
        require(TARGET.is_file() and TARGET.read_text("utf8") == expected, "Missing or stale overlay, use --stage")
        print("OK", TARGET)
    except (ValueError, OSError, KeyError, BadZipFile) as exc:
        parser.exit(1, f"Excavator check failed: {exc}\n")


if __name__ == "__main__":
    main()
