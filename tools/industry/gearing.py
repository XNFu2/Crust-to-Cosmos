"""金属冲压与齿轮铸造。单线预检 python -B tools/industry_build.py gearing

联合复核见 docs/GEARING.md。保留 forge 的无齿轮制模、refining 的钛铱冲压、
press 的润滑油双件，以及 arc 消耗成品齿轮的三项升级。
"""
from copy import deepcopy

from ground_check import FALSE, require
from route_scan import ends

IE = "immersiveengineering:"
IG = "immersivegeology:"
AR = "adv_rocketry:"
IF = "industrialforegoing:"
PN = "pneumaticcraft:"
CT = "crust_to_cosmos:gearing/"
MOLD = IE + "mold_gear"
GRAPHITE = IG + "mold_gear_graphite"
PRESS = IE + "metal_press"
CAST = IG + "foundry/gear_"
RODS = ("copper", "iron", "steel", "iridium", "titanium", "titanium_aluminide", "titanium_iridium")


def build(jar, existing):
    rows = {}

    def edit(key):
        require(key not in existing and key not in rows, "Duplicate gearing recipe " + key)
        rows[key] = deepcopy(jar[key])
        return rows[key]

    def retire(key, output):
        row = edit(key)
        require(row["type"] == "minecraft:crafting_shaped" and row["result"]["id"] == output,
                "Review replaced crafting route " + key)
        row["neoforge:conditions"] = deepcopy(FALSE)

    # 同名物品交给消费端标签。关闭旧入口，避免同模同料有两个冲压结果。
    for name in ("iron", "gold", "diamond"):
        retire(IF + name + "_gear", IF + name + "_gear")
    retire("enderio:iron_gear", "enderio:iron_gear")
    retire(PN + "compressed_iron_gear", PN + "compressed_iron_gear")
    for name in ("steel", "titanium", "titanium_aluminide", "titanium_iridium"):
        retire(AR + "legacy/gear_" + name, AR + name + "_gear")

    # IE 已有的三条多来源标签固定为与本包统一优先级相同的 IG 实物。
    # 其余单来源或空标签的 IE 路线保持原状。
    for name in ("iron", "gold", "steel"):
        row = edit(IE + "metalpress/gear_" + name)
        require(row["type"] == PRESS and row["mold"] == MOLD
                and row["input"] == {"basePredicate": {"tag": "c:ingots/" + name}, "count": 4}
                and row["result"] == {"tag": "c:gears/" + name}, "Review IE gear " + name)
        row["result"] = {"id": IG + "gear_" + name}

    for name, tag, output, count, energy in (
        ("diamond", "gems/diamond", IF + "diamond_gear", 4, 9600),
        ("compressed_iron", "ingots/compressed_iron", PN + "compressed_iron_gear", 4, 4800),
        ("titanium", "ingots/titanium", IG + "gear_titanium", 4, 9600),
        ("titanium_aluminide", "ingots/titanium_aluminide", AR + "titanium_aluminide_gear", 5, 18000),
    ):
        key = CT + "press/" + name
        require(key not in jar and key not in existing, "Duplicate gear press " + key)
        rows[key] = {"type": PRESS, "mold": MOLD, "energy": energy,
                     "input": {"basePredicate": {"tag": "c:" + tag}, "count": count},
                     "result": {"id": output}}
        if name == "diamond":
            rows[key]["neoforge:conditions"] = deepcopy(jar[IF + "diamond_gear"]["neoforge:conditions"])

    # IG 的粗标签 c:gears 不含部分模组的铁齿轮。改用铁齿轮实物取样，
    # IGMoldShapingRecipe 会返还样件。铸造先有样件才开工，不影响 IE 制模。
    shape = edit(IG + "crafting/craft_mold_gear_graphite")
    require(shape["type"] == IG + "mold_shaping" and shape["result"]["id"] == GRAPHITE
            and shape["ingredients"] == [{"item": IG + "mold_blank_graphite"}, {"tag": "c:gears"}],
            "Review graphite gear mold")
    shape["ingredients"][1] = {"tag": "c:gears/iron"}

    # IE 回收按齿轮四锭折算，包括装入其他装备后再回炉的材料。
    # pig_iron 同样浇出铁齿轮。钼、钍、铀三项的非空标签条件原样保留。
    for key in sorted(k for k in jar if k.startswith(CAST)):
        row = edit(key)
        name = key.removeprefix(CAST)
        ingot = jar[IG + "foundry/ingot_" + name]
        require(row["type"] == IG + "foundry" and row["mold"] == GRAPHITE
                and row["input"] == ingot["input"] == {"amount": 144, "tag": "c:" + name}
                and row["result"].get("count", 1) == 1, "Review gear casting " + key)
        if "tag" in row["result"]:
            condition = {"type": "neoforge:tag_empty", "tag": row["result"]["tag"]}
            require(row.get("neoforge:conditions") == [{"type": "neoforge:not", "value": condition}],
                    "Unguarded gear tag " + key)
        row["input"]["amount"] *= 4

    # 高级火箭车床仍按一锭两杆。铁、钢保留 IE 手工起步，用钢杆建冲压机。
    for name in RODS:
        key = AR + "processing/rods_" + name
        lathe = jar[key]
        require(lathe["machine"] == "lathe" and lathe["inputs"] == [{"tag": "c:ingots/" + name, "count": 1}]
                and lathe["outputs"] == [{"id": AR + name + "_rod", "count": 2}], "Review lathe " + key)
        retire(AR + "legacy/rods_" + name, AR + name + "_rod")
    retire(AR + "legacy/stickiron", AR + "iron_rod")

    # 铜已有 cargo 的绕线和薄片两条路。其余线圈沿用八锭金属量，压板后绕在 IE 线圈上。
    for name, core in (("gold", "copper"), ("aluminum", "electrum"), ("titanium", "steel"), ("iridium", "steel")):
        row = edit(AR + "legacy/coil_" + name)
        require(row["key"] == {"x": {"tag": "c:ingots/" + name}}
                and row["result"]["id"] == AR + name + "_coil", "Review AR coil " + name)
        row["pattern"] = ["PPP", "PWP", "PPP"]
        row["key"] = {"P": {"tag": "c:plates/" + name}, "W": {"item": IE + "wirecoil_" + core}}

    _check_gears(jar | existing | rows)
    return rows


def _check_gears(recipes):
    """Catch new hand recipes, missing molds and duplicate press inputs before generation."""
    inputs = {}
    for key, row in recipes.items():
        if row.get("neoforge:conditions") == FALSE:
            continue
        if row["type"] == PRESS and row.get("mold") == MOLD:
            item = row["input"].get("basePredicate", row["input"])
            material = item.get("tag") or item.get("item")
            require(material and material not in inputs, f"Ambiguous gear press {key} / {inputs.get(material)}")
            require(row["input"].get("count", 1) >= 4, "Cheap gear press " + key)
            inputs[material] = key
        if row["type"] == IG + "foundry" and row.get("mold") == GRAPHITE:
            require(row["input"]["amount"] >= 576 * row["result"].get("count", 1), "Cheap casting " + key)
        if not row["type"].startswith("minecraft:crafting_"):
            continue
        inp, out = ends(row)
        if any(x.startswith(("#c:gears/", IG + "gear_")) or x.endswith("_gear") for x in out):
            require(any(x.startswith("#c:gears/") for x in inp), "Direct gear crafting " + key)


def check_routes(recipes):
    """Run against merged generated scripts, so forge, press and refining are included."""
    active = {k: r for k, r in recipes.items() if r.get("neoforge:conditions") != FALSE}
    _check_gears(active)
    mold = active[IE + "blueprint/mold_gear"]
    require(mold["category"] == "molds" and mold["result"]["id"] == MOLD and mold["inputs"] == [
        {"basePredicate": {"tag": "c:plates/steel"}, "count": 3},
        {"basePredicate": {"item": IE + "wirecutter"}, "count": 1},
        {"basePredicate": {"item": IE + "component_iron"}, "count": 1},
    ], "The first gear mold must not require a gear")
    for name, output in (("iron", IG + "gear_iron"), ("gold", IG + "gear_gold"), ("steel", IG + "gear_steel"),
                         ("titanium", IG + "gear_titanium"), ("diamond", IF + "diamond_gear"),
                         ("compressed_iron", PN + "compressed_iron_gear"),
                         ("titanium_aluminide", AR + "titanium_aluminide_gear"),
                         ("titanium_iridium", AR + "titanium_iridium_gear")):
        material = {"tag": ("c:gems/" if name == "diamond" else "c:ingots/") + name}
        if name == "titanium_iridium":
            material = {"item": AR + name + "_ingot"}
        count = 5 if name.startswith("titanium_") else 4
        matches = [row for row in active.values() if row.get("mold") == MOLD and row["type"] == PRESS
                   and row["input"] == {"basePredicate": material, "count": count}]
        require(len(matches) == 1 and matches[0]["result"].get("id") == output
                and matches[0]["result"].get("count", 1) == 1, "Missing gear press " + name)
    pair = active["crust_to_cosmos:press/drive_pair"]
    require(pair["input"] == [{"item": PN + "ingot_iron_compressed"}] * 8
            and pair["output"] == {"id": PN + "compressed_iron_gear", "count": 2}
            and pair["inputFluid"] == {"fluid": PN + "lubricant", "amount": 150}, "Review paired gears")
    cast = [r for k, r in active.items() if k.startswith(CAST)]
    recycle = [r for k, r in active.items() if k.startswith(IG + "arc_smelting/recycle_gear_")]
    require(len(cast) == 30 and sum("neoforge:conditions" in r for r in cast) == 3
            and len(recycle) == 27 and all(len(r["results"]) == 1 and r["results"][0].get("count", 1) == 1
                                          for r in recycle), "Review casting and arc recycling")
