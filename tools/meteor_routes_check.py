"""Run python -X utf8 -B tools/meteor_routes_check.py with Node.js installed.

Compare after_mods output with the installed Neo Vitae recipes, without loading a world.
"""
import json
import subprocess
from zipfile import ZipFile

from ore_balance_check import EVENTS, ROOT, SCRIPTS, require

PREFIX = "neovitae:recipe/meteor/"
ORES = "#neovitae:generative_ores"
DEBRIS = "minecraft:ancient_debris"
TARGETS = {"diamond", "iron", "nether", "nether_star", "stone"}


def expected_routes():
    jars = list((ROOT / "mods").glob("neovitae-*.jar"))
    require([p.name for p in jars] == ["neovitae-1.21.1-1.1.62.jar"], f"Review version: {jars}")
    with ZipFile(jars[0]) as jar:
        recipes = {key.removeprefix("data/neovitae/recipe/meteor/")[:-5]: json.loads(jar.read(key))
                   for key in jar.namelist()
                   if key.startswith("data/neovitae/recipe/meteor/") and key.endswith(".json")}
    require(recipes.keys() == TARGETS | {"ae2"}, recipes.keys())
    for name, recipe in recipes.items():
        require(recipe["type"] == "neovitae:meteor" and recipe["layers"], name)
        replaced = []
        for layer in recipe["layers"]:
            require(layer["fill"] and layer["radius"] > 0, layer)
            for row in layer.get("weighted", []):
                if row["entry"] in (ORES, DEBRIS):
                    replaced.append(row["entry"])
                    row["entry"] = layer["fill"]
        wanted = [] if name == "ae2" else [ORES]
        if name in {"nether", "nether_star"}:
            wanted.append(DEBRIS)
        require(sorted(replaced) == sorted(wanted), (name, replaced))
    return {PREFIX + name: recipes[name] for name in TARGETS}


def main():
    expected = expected_routes()
    script = SCRIPTS / "meteor_routes.js"
    actual = json.loads(subprocess.check_output(["node", "-e", EVENTS, str(script)]))
    require(actual.keys() == expected.keys(), f"Unexpected override set: {actual.keys()}")
    for key, recipe in expected.items():
        require(actual[key] == recipe, f"Unexpected meteor fields or weights: {key}")
    print("PASS: 5 meteor overrides, 5 ore tags + 2 debris entries replaced at equal weight, AE2 untouched")


if __name__ == "__main__":
    main()
