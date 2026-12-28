"""Check generated stage-one recipes and opening tools offline. No game connection."""
import argparse
import json
import subprocess
import tomllib
from collections import Counter
from zipfile import ZipFile
from ore_balance_check import ROOT, SCRIPTS, FALSE, EVENTS, require


def opening(recipes):
    """Keep the hand-crafting route closed and the intended early alternatives available."""
    name = "flint_tools_reworked-common.toml"
    cfg = tomllib.loads((ROOT / "config" / name).read_text("utf8"))
    manifest = json.loads((ROOT.parent / "pack/sync-manifest.json").read_text("utf8"))
    require(name in manifest["configInclude"], "Missing Flint Tools config in player pack")
    require(cfg["knapping"]["enabled"] and cfg["knapping"]["maxPieces"] > 0 and
            cfg["knife"]["grassDropChance"] > 0, "Missing flint or grass drops")

    blocked = set()
    for material in ("wooden", "stone"):
        require(cfg["recipes"][f"disable{material.title()}Tools"] is True, "Tool policy: " + material)
        blocked.update(f"minecraft:{material}_{t}" for t in ("axe", "hoe", "pickaxe", "shovel", "sword"))
    enabled = {"flint_tools_reworked:" + it: "flint_tools_reworked:" + it
               for it in ("flint_knife", "grass_fiber", "flint_axe", "flint_pickaxe")}
    enabled["horsepowered:crafting/chopping_block"] = "horsepowered:chopping_block"
    for wood in "acacia bamboo birch cherry crimson dark_oak jungle mangrove oak spruce warped".split():
        kind = "block" if wood == "bamboo" else "stem" if wood in ("crimson", "warped") else "log"
        enabled[f"horsepowered:chopping/{wood}_{kind}_to_planks"] = f"minecraft:{wood}_planks"
        for prefix in ("minecraft:", "survivalistessentials:minecraft_"):
            key = prefix + wood + "_planks"
            require(recipes.get(key, {}).get("neoforge:conditions") == FALSE, "Unblocked planks: " + key)

    for namespace, pattern in (("flint_tools_reworked", "FlintToolsReworked-*.jar"),
                               ("horsepowered", "horsepowered-*.jar")):
        jars = list((ROOT / "mods").glob(pattern))
        require(len(jars) == 1, "Expected one " + pattern)
        with ZipFile(jars[0]) as jar:
            for key, result in enabled.items():
                mod, path = key.split(":")
                if mod != namespace:
                    continue
                row = json.loads(jar.read(f"data/{mod}/recipe/{path}.json"))
                require(row["result"]["id"] == result, "Unexpected opening recipe: " + key)
            if namespace == "flint_tools_reworked":
                for key in sorted(blocked):
                    row = json.loads(jar.read(f"data/minecraft/recipe/{key.split(':')[1]}.json"))
                    require(any(c.get("type") == "flint_tools_reworked:tool_recipe_enabled"
                                for c in row["neoforge:conditions"]), "Missing flint condition: " + key)
    print("Opening static", "tools blocked:", len(blocked),
          "flint and chopping recipes:", len(enabled))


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
