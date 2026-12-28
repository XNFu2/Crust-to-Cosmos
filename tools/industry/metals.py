"""首桶、手锤、板模和常用五金。订单与静态边界见 docs/METAL_ORDER.md。

python -B tools/industry_build.py metals
沿用原 ID、产物及加载条件。铁锤、剪线钳和铁杆仍可直接从锭起步。
板材配方保留两格独立的锭，工具由原生物品返还，工作台不额外发锤。
"""
from copy import deepcopy

IE = "immersiveengineering:"
IG = "immersivegeology:"
IM = "immersive_mechanical:"
IT = "immersivetechnology:"
MC = "minecraft:"
HAMMER = IE + "hammer"
BRONZE = IG + "hammer_bronze"
STAINLESS = IG + "hammer_stainless_steel"

# 同材质的铜板有两条原始配方。分开保留两种锤，不让输入集合重叠。
HAND = {
    **{IE + f"crafting/plate_{metal}_hammering": metal for metal in
       "aluminum constantan copper electrum gold iron lead nickel silver steel uranium".split()},
    **{IM + "plate_" + metal: metal for metal in ("chrome", "nichrome")},
    **{IT + f"crafting/plate_{metal}_hammering": metal for metal in ("magnox", "stainless_steel")},
    **{IG + f"crafting/craft_{metal}_plate_with_bronze_hammer": metal for metal in ("bronze", "copper")},
}


def build(jar, existing):
    rows = {}

    def edit(key):
        if key in existing or key in rows:
            raise ValueError("Duplicate metal recipe " + key)
        rows[key] = deepcopy(jar[key])
        return rows[key]

    for key, metal in HAND.items():
        row = edit(key)
        ingot = {"tag": "c:ingots/" + metal}
        original = {"item": MC + "copper_ingot"} if key.startswith(IG) and metal == "copper" else ingot
        if (row["type"] != MC + "crafting_shapeless" or len(row["ingredients"]) != 2
                or original not in row["ingredients"] or row["result"].get("count", 1) != 1
                or not row["result"]["id"].endswith(":plate_" + metal)):
            raise ValueError("Review hand forming " + key)
        # 石锤只碎矿。青铜锤可敲软金属，青铜板仍保留 IG 的专门入口。
        # IT 的 tools/hammers 也含成型工具，不能保证返还，制板只列已核对的锤。
        if key.startswith(IG):
            tool = {"item": BRONZE}
        else:
            tool = [{"item": HAMMER}, {"item": STAINLESS}]
            if metal in ("aluminum", "electrum", "gold", "lead", "silver"):
                tool.append({"item": BRONZE})
        row["ingredients"] = [ingot, ingot, tool]
    edit(IG + "crafting/craft_igtoolkit_0")["key"]["B"] = {"tag": "c:ingots/bronze"}

    # IE 固定把杆和线按半锭计，单件回收向下取整为四粒。
    # IG 铸造厂每 144 mB 原出三件，改为两件。保留空标签条件和原模具。
    for part in ("rod", "wire"):
        prefix = IG + "foundry/" + part + "_"
        for key in sorted(k for k in jar if k.startswith(prefix)):
            row = edit(key)
            if (row["type"] != IG + "foundry" or row["mold"] != IG + f"mold_{part}_graphite"
                    or row["input"] != {"tag": "c:" + key.removeprefix(prefix), "amount": 144}
                    or row["result"].get("count") != 3):
                raise ValueError("Review casting yield " + key)
            row["result"]["count"] = 2

    def craft(key, pattern, metal="iron"):
        row = edit(key)
        if row["type"] != MC + "crafting_shaped" or row["result"]["id"] != key:
            raise ValueError("Unexpected metalwork recipe " + key)
        tags = {"P": "c:plates/" + metal, "I": "c:ingots/" + metal, "R": "c:rods/" + metal,
                "N": "c:nuggets/" + metal, "S": "c:rods/wooden", "W": "minecraft:planks"}
        row["pattern"] = pattern.split("/")
        row["key"] = {s: {"tag": tags[s]} for s in pattern if s not in " /"}
        return row

    craft(MC + "bucket", "P P/ P ")
    craft(MC + "shield", "WPW/WWW/ W ")
    craft(MC + "iron_door", "PP/II/PP")
    craft(MC + "iron_trapdoor", "PP/PP")
    # 杆按半锭折算。铁栏杆每批用三锭，铁链仍用一锭和两粒。
    craft(MC + "iron_bars", "RRR/RRR")["result"]["count"] = 8
    craft(MC + "chain", "RN/NR")
    craft(MC + "heavy_weighted_pressure_plate", "PP")
    craft(MC + "light_weighted_pressure_plate", "PP", "gold")
    craft("cyclic:copper_pressure_plate", "PP", "copper")

    # 铁轨沿用普通轨的板、杆分工。动力铁轨用铜线接红石，不引入空的金杆标签。
    for name, pattern in {
        "activator_rail": "XSX/P#P/XSX",
        "detector_rail": "X X/P#P/XRX",
        "powered_rail": "X X/P#P/XRX",
        "clock": " # /PXP/ # ",
        "compass": " # /PXP/ # ",
    }.items():
        row = edit(MC + name)
        metal = "gold" if name in ("powered_rail", "clock") else "iron"
        symbol = "X" if name.endswith("_rail") else "#"
        if row["key"][symbol] != {"item": MC + metal + "_ingot"} or row["result"]["id"] != MC + name:
            raise ValueError("Review metalwork " + name)
        row["pattern"] = pattern.split("/")
        row["key"][symbol] = {"tag": "c:plates/" + metal}
        if name.endswith("_rail"):
            row["key"]["P"] = {"tag": "c:wires/copper" if metal == "gold" else "c:rods/iron"}
        else:
            row["key"]["P"] = {"tag": "c:ingots/" + metal}
    craft(MC + "lightning_rod", "P/I/P", "copper")
    craft(MC + "tripwire_hook", "P/S/W")

    # 工具保留实心部位，每件只先敲一块板。甲片与承力部位分开用料。
    armor = {"helmet": "PPP/I I", "chestplate": "I I/PPP/PPP",
             "leggings": "III/P P/P P", "boots": "I I/P P"}
    tools = {"pickaxe": "IPI/ S / S ", "axe": "PI/IS/ S", "shovel": "P/S/S",
             "sword": "P/I/S", "hoe": "PI/ S/ S"}
    for metal, prefix in (("iron", "iron"), ("gold", "golden")):
        for part, pattern in (armor | tools).items():
            name = prefix + "_" + part
            craft(MC + name, pattern, metal)
            # 神化保留旧装备、模板和原有四件最低投入。回炉按成品金属量计，
            # 胸甲等不能仅用四锭升级再按八锭回收。
            base = "iron" if metal == "gold" else ("chainmail" if part in armor else "stone")
            key = f"apotheosis:smithing/upgrade_{base}_{part}_to_{name}"
            upgrade = edit(key)
            if (upgrade["type"] != "apotheosis:sized_upgrade_recipe"
                    or upgrade["base"]["item"] != MC + base + "_" + part
                    or upgrade["result"]["id"] != MC + name
                    or upgrade["addition"] != {"tag": "c:ingots/" + metal, "count": 4}):
                raise ValueError("Review smithing costs " + key)
            upgrade["addition"] = {"tag": "c:plates/" + metal,
                                   "count": max(4, pattern.count("I") + pattern.count("P"))}

    # 保留原钻石刃和神化的金器升级。长柄工具上段用铁杆，剑只换握柄。
    for part in tools:
        key = MC + "diamond_" + part
        row = edit(key)
        if (row["type"] != MC + "crafting_shaped" or row["result"]["id"] != key
                or row["key"] != {"#": {"item": MC + "stick"}, "X": {"item": MC + "diamond"}}
                or row["pattern"][-1].strip() != "#"):
            raise ValueError("Review diamond tool " + key)
        row["pattern"][-1] = row["pattern"][-1].replace("#", "G")
        row["key"]["G"] = {"item": IE + "wooden_grip"}
        if part == "sword":
            del row["key"]["#"]
        else:
            row["key"]["#"] = {"tag": "c:rods/iron"}
    return rows
