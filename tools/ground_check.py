"""Check generated stage-one recipes and opening tools offline. No game connection."""
import argparse
import json
import subprocess
from collections import Counter
from zipfile import ZipFile
from ore_balance_check import ROOT, SCRIPTS, FALSE, EVENTS, require


def opening(recipes):
    """Keep the hand-crafting route closed and the intended early alternatives available."""
    patterns = {"axe": ["FF", " S"], "pickaxe": ["FF", "SS"], "sword": ["F", "F", "S"],
                "shovel": ["F", "S", "S"], "hoe": ["FF", " S", " S"]}
    shard = "crust_to_cosmos:flint_shard"
    keys = {"F": {"item": shard}, "S": {"item": "minecraft:stick"}}
    for tool, pattern in patterns.items():
        for tier in ("wooden", "stone"):
            key = f"minecraft:{tier}_{tool}"
            require(recipes[key].get("neoforge:conditions") == FALSE, "Unblocked tool: " + key)
        key = "crust_to_cosmos:flint_" + tool
        row = recipes[key]
        require(row["type"] == "minecraft:crafting_shaped" and row["pattern"] == pattern and
                row["key"] == keys and row["result"] == {"id": key} and not row.get("neoforge:conditions"),
                "Changed flint tool: " + key)

    sword = {"item": "crust_to_cosmos:flint_sword"}
    nests = [row for key, row in recipes.items() if key.startswith("productivebees:nests/")
             and sword in row.get("ingredients", [])]
    require(len(nests) == 16, "Expected 16 nests using the flint sword")
    for key in ("minecraft:fishing_rod", "cyclic:shears_flint"):
        require(recipes[key]["key"]["F"] == {"item": shard}, "Missing shard: " + key)
    require(recipes["cyclic:shears_flint"]["key"]["T"] ==
            [{"item": "farmersdelight:straw"}, {"item": "minecraft:string"}], "Missing shear ties")
    for key, row in recipes.items():
        require(not any(mod in key or mod in str(row) for mod in ("survivalistessentials:", "flint_tools_reworked:")),
                "Obsolete opening item or recipe: " + key)

    require(recipes["crust_to_cosmos:flint_from_shards"] == {
        "type": "minecraft:crafting_shapeless", "category": "misc",
        "ingredients": [{"item": shard}, {"item": shard}, {"item": shard}],
        "result": {"id": "minecraft:flint", "count": 1}}, "Changed shard-to-flint recipe")
    require(recipes["crust_to_cosmos:flint_to_shards"] == {
        "type": "minecraft:crafting_shapeless", "category": "misc",
        "ingredients": [{"item": "minecraft:flint"}],
        "result": {"id": shard, "count": 3}}, "Changed flint-to-shard recipe")

    enabled = {"horsepowered:crafting/chopping_block": "horsepowered:chopping_block",
               "farmersdelight:flint_knife": "farmersdelight:flint_knife",
               "farmersdelight:rope": "farmersdelight:rope"}
    for wood in "acacia bamboo birch cherry crimson dark_oak jungle mangrove oak spruce warped".split():
        kind = "block" if wood == "bamboo" else "stem" if wood in ("crimson", "warped") else "log"
        enabled[f"horsepowered:chopping/{wood}_{kind}_to_planks"] = f"minecraft:{wood}_planks"
        key = "minecraft:" + wood + "_planks"
        require(recipes.get(key, {}).get("neoforge:conditions") == FALSE, "Unblocked planks: " + key)

    # Wood slabs follow the same rule: one plank on the chopping block yields two
    # slabs, and the crafting-table recipe is disabled. Decorative derivatives
    # (tiles, rustic and vertical Malum variants) keep their own recipes.
    slab_chops = {}
    for wood in "acacia bamboo birch cherry crimson dark_oak jungle mangrove oak spruce warped".split():
        slab_chops[f"crust_to_cosmos:chopping/{wood}_slab"] = (
            f"minecraft:{wood}_planks", f"minecraft:{wood}_slab", f"minecraft:{wood}_slab")
    for wood in "pine plum willow wisteria".split():
        slab_chops[f"crust_to_cosmos:chopping/{wood}_slab"] = (
            f"environmental:{wood}_planks", f"environmental:{wood}_slab", f"environmental:{wood}_slab")
    for wood in "runewood soulwood".split():
        for kind in ("planks", "boards"):
            slab = f"malum:{wood}_{kind}"
            slab_chops[f"crust_to_cosmos:chopping/{wood}_{kind}_slab"] = (slab, slab + "_slab", slab + "_slab")
    slab_chops["crust_to_cosmos:chopping/menril_slab"] = (
        "integrateddynamics:menril_planks", "integrateddynamics:menril_slab", "integrateddynamics:crafting/menril_slab")
    for wood in "echo bloom".split():
        slab_chops[f"crust_to_cosmos:chopping/{wood}_slab"] = (
            f"deeperdarker:{wood}_planks", f"deeperdarker:{wood}_slab", f"deeperdarker:{wood}_slab")
    for item, recipe in (("chorus_nest_slab", "chorusnestslabrecipe"),
                         ("stripped_chorus_nest_slab", "strippedchorusnestslabrecipe")):
        slab_chops[f"crust_to_cosmos:chopping/{item}"] = (
            f"unusualend:{item[:item.rindex('_slab')]}_planks", f"unusualend:{item}", f"unusualend:{recipe}")
    for key, (planks, slab, recipe) in slab_chops.items():
        require(recipes.get(key) == {
            "type": "horsepowered:chopping", "ingredient": {"item": planks},
            "result": {"id": slab, "count": 2}, "time": 1}, "Changed slab chopping: " + key)
        require(recipes.get(recipe, {}).get("neoforge:conditions") == FALSE, "Unblocked slab recipe: " + recipe)

    for namespace, pattern in (("farmersdelight", "FarmersDelight-*.jar"),
                               ("horsepowered", "horsepowered-*.jar")):
        jars = list((ROOT / "mods").glob(pattern))
        require(len(jars) == 1, "Expected one " + pattern)
        with ZipFile(jars[0]) as jar:
            for key, result in enabled.items():
                mod, path = key.split(":")
                if mod != namespace:
                    continue
                row = json.loads(jar.read(f"data/{mod}/recipe/{path}.json"))
                row = recipes.get(key, row)
                require(row["result"]["id"] == result, "Unexpected opening recipe: " + key)
            if namespace == "farmersdelight":
                def data(path):
                    return json.loads(jar.read("data/farmersdelight/" + path + ".json"))

                knife = recipes.get("farmersdelight:flint_knife", data("recipe/flint_knife"))
                require(knife["pattern"] == ["m", "s"] and knife["key"] ==
                        {"m": {"item": "minecraft:flint"}, "s": {"item": "minecraft:stick"}}, "Knife inputs")
                require("farmersdelight:flint_knife" in data("tags/item/tools/knives")["values"] and
                        "#farmersdelight:tools/knives" in data("tags/item/straw_harvesters")["values"], "Knife tags")
                drop = data("loot_modifiers/straw_from_grass")
                require(drop["item"] == "farmersdelight:straw" and
                        any(c.get("chance") == 0.2 for c in drop["conditions"]) and
                        any(c.get("predicate", {}).get("items") == "#farmersdelight:straw_harvesters"
                            for c in drop["conditions"]), "Straw drop")

    jars = list((ROOT / "mods").glob("crust_to_cosmos-*.jar"))
    require(len(jars) == 1, "Expected one companion JAR")
    with ZipFile(jars[0]) as jar:
        feature = "com/xnfu/crust_to_cosmos/feature/flint/FlintTools.class"
        require(feature in jar.namelist(), "Installed companion missing flint tools and gravel drops")
        for tool in patterns:
            tag = json.loads(jar.read(f"data/minecraft/tags/item/{tool}s.json"))
            require("crust_to_cosmos:flint_" + tool in tag["values"], "Missing tool tag: " + tool)
    print("Opening static", "tools blocked:", 2 * len(patterns), "flint tools:", len(patterns),
          "knife, rope and chopping recipes:", len(enabled), "slab chopping recipes:", len(slab_chops))


def generated(include_industry=True):
    recipes, groups = {}, {}
    for name in ("ground", "veins", "ore_balance", "orbit", "launch", "stellar", "cosmos", "deep"):
        files = sorted((SCRIPTS.parent / name).glob("*.js"))
        require(files, "Missing scripts: " + name)
        raw = subprocess.check_output(["node", "-e", EVENTS, *map(str, files)])
        for path, obj in json.loads(raw).items():
            key = path.replace(":recipe/", ":", 1)
            require(path != key and key not in recipes, "Bad/duplicate ID: " + key)
            recipes[key], groups[key] = obj, name
    if include_industry:
        for path in sorted((SCRIPTS.parent / "industry").glob("*.js")):
            raw = subprocess.check_output(["node", "-e", EVENTS, str(path)])
            for rid, row in json.loads(raw).items():
                key = rid.replace(":recipe/", ":", 1)
                require(rid != key and key not in recipes, "Bad/duplicate ID: " + key)
                recipes[key], groups[key] = row, "industry/" + path.stem
    return recipes, groups


def static(recipes, groups):
    items, tags, fluid_tags, fluids = set(), set(), set(), set()
    for key, raw in recipes.items():
        if groups[key] != "ground":
            continue
        if raw.get("neoforge:conditions") == FALSE:
            continue
        row = raw.get("recipe", raw)
        if "pattern" in row:
            rows = row["pattern"]
            require(1 <= len(rows) <= 3 and len(set(map(len, rows))) == 1 and
                    1 <= len(rows[0]) <= 3, "Bad size: " + key)
            require(set("".join(rows)) - {" "} == set(row["key"]), "Bad symbols: " + key)
        if row["type"] == "immersiveengineering:blueprint":
            require(1 <= len(row["inputs"]) <= 6, "Too many inputs: " + key)
        if isinstance(row.get("result"), dict):
            require(1 <= row["result"].get("count", 1) <= 64, "Bad amount: " + key)

        def collect(node):
            if isinstance(node, list):
                for entry in node:
                    collect(entry)
            if not isinstance(node, dict):
                return
            if "amount" in node:
                if "tag" in node:
                    fluid_tags.add(node["tag"])
                if "id" in node:
                    fluids.add(node["id"])
                return
            for name, value in node.items():
                if isinstance(value, str):
                    if name in ("id", "item", "mold"):
                        items.add(value)
                    elif name == "tag":
                        tags.add(value)
                    elif name in ("fluidTag", "inputTag"):
                        fluid_tags.add(value)
                elif name not in ("neoforge:conditions", "components"):
                    collect(value)
        collect(row)
    for name in ("crafting/relay", "blueprint/industrial_control_unit"):
        require("crust_to_cosmos:" + name in recipes, "Missing " + name)
    print("Generated:", dict(Counter(groups.values())), "ground items:", len(items), "tags:", len(tags))
    print("Fluid IDs:", len(fluids), "fluid tags:", len(fluid_tags))
    return items, tags, fluids, fluid_tags


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    recipes, groups = generated()
    static(recipes, groups)
    opening(recipes)
