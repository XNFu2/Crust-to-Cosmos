"""python -B tools/compat_recipes_check.py — read-only checks for 22 legacy recipes.
Compares data to installed JAR examples, without simulating runtime registration.
"""
import json
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile

MC = Path(__file__).resolve().parents[1] / "minecraft"
DATA = MC / "kubejs/data"
COND = "neoforge:conditions"
FD = "farmersdelight"
UE = "unusualend"
ED = "endersdelight"
JDT = "justdynathings"
FB = "factory_blocks"


def check(value, label):
    if not value:
        raise ValueError(label)


def read_mod(name):
    jar, = (MC / "mods").glob(name + "-*.jar")
    with ZipFile(jar) as z:
        prefix = f"data/{name.lower()}/recipe/"
        recipes = {n[len(prefix):-5]: json.loads(z.read(n)) for n in z.namelist()
                   if n.startswith(prefix) and n.endswith(".json")}
    return recipes, jar


def loaded(mod):
    return {"type": "neoforge:mod_loaded", "modid": mod}


def targets():
    fd, fd_jar = read_mod("FarmersDelight")
    axe = fd["cutting/oak_log"]
    knife = fd["cutting/apple_pie"]
    check(axe["sound"] == {"sound_id": "minecraft:item.axe.strip"} and
          {"type": "farmersdelight:item_ability", "action": "axe_strip"} in axe["tool"], "axe schema")
    check({"tag": "c:tools/knife"} in knife["tool"] and
          knife["result"] == [{"item": {"count": 4, "id": "farmersdelight:apple_pie_slice"}}], "knife schema")
    check(fd["cutting/gravel"]["result"][1]["chance"] == 0.1, "chance schema")
    check(fd["cooking/beetroot_soup"]["container"] == {"count": 1, "id": "minecraft:bowl"}, "container schema")
    with ZipFile(fd_jar) as z:
        check(json.loads(z.read("data/c/tags/item/tools/knife.json"))["values"], "knife tag")

    ue, _ = read_mod(UE)
    counts = [0, 0, 0]
    for name, original in ue.items():
        r = deepcopy(original)
        if r["type"] == "farmersdelight:cooking":
            r["container"] = {"id": r["container"]["item"], "count": 1}
            counts[0] += 1
        elif r["type"] == "farmersdelight:cutting":
            for row in r["result"]:
                check(isinstance(row["item"], str), name)
                row["item"] = {"id": row["item"], "count": row.pop("count", 1)}
            if r["tool"] == {"type": "farmersdelight:tool_action", "action": "axe_strip"}:
                check(r["sound"] == axe["sound"]["sound_id"], name)
                r["sound"] = axe["sound"]
                r["tool"] = axe["tool"]
                counts[1] += 1
            else:
                check(r["tool"]["tag"] in ("neoforge:tools/knives", "c:tools/knives"), name)
                r["tool"] = knife["tool"]
                counts[2] += 1
        else:
            continue
        check(r[COND] == [loaded(FD)], name)
        yield UE, name, original, r
    check(counts == [5, 4, 4], counts)

    ed, _ = read_mod(ED)
    old = ed["chorus_pie_slice"]
    kept = ed["cutting/chorus_pie"]
    check(kept == {"type": old["type"], "ingredients": old["ingredients"],
                   "tool": {"tag": "c:tools/knife"}, "result": [{"item": old["result"][0]}]}
          and old["result"] == [{"id": "endersdelight:chorus_pie_slice", "count": 4}]
          and not (DATA / ED / "recipe/cutting/chorus_pie.json").exists(), "pie replacement")
    yield ED, "chorus_pie_slice", old, {COND: [{"type": "neoforge:false"}]}

    chisel, chisel_jar = read_mod("chisel")
    jdt, jdt_jar = read_mod(JDT)
    legacy = "com/leclowndu93150/chisel/item/ItemChisel"
    with ZipFile(chisel_jar) as z, ZipFile(jdt_jar) as j:
        check(legacy.encode() in j.read("com/devdyna/justdynathings/compat/chisel/builder/base/BaseAbilityChisel.class")
              and legacy + ".class" not in z.namelist()
              and "com/periut/chisel/item/ChiselItem.class" in z.namelist(), "review Chisel compatibility")
    check(chisel["chisel"]["result"]["id"] == "chisel:chisel", "current chisel")
    for tier, material in (("ferricore", "iron"), ("celestigem", "diamond"), ("eclipse_alloy", "hitech")):
        base = f"chisel:{material}_chisel"
        check(all(r.get("result", {}) != {"count": 1, "id": base} for r in chisel.values()), base)
        for kind in ("upgrade", "smithing"):
            name = f"{tier}_chisel_from_{material}_chisel_{kind}"
            old = jdt[name]
            ingredient = old["key"]["O"] if kind == "upgrade" else old["base"]
            check(ingredient == {"item": base} and old[COND] == [loaded("chisel")], name)
            yield JDT, name, old, {**old, COND: [*old[COND], {"type": "neoforge:item_exists", "item": base}]}

    factory, _ = read_mod(FB)
    for name, typ in (("mason_table", "chipped:workbench"), ("mason_table_old", "chipped:mason_table")):
        check(factory[name][COND] == [loaded("chipped")] and factory[name]["type"] == typ
              and not (DATA / FB / "recipe" / (name + ".json")).exists(), name)


def main():
    for mod, name, before, expected in targets():
        path = DATA / mod / "recipe" / (name + ".json")
        check(before != expected, f"upstream already matches {path}")
        check(json.loads(path.read_text(encoding="utf-8")) == expected, path)
    print("Static OK: 13 FD migrations, 1 duplicate suppressed, 6 item guards, 2 original Chipped guards (runtime unresolved)")


if __name__ == "__main__":
    main()
