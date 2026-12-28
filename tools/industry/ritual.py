"""地面精魂工艺。用 python -B tools/industry_build.py ritual spirit 做只读校验。

两炉金属必须保留祭坛与精魂配比。镰刀与配料是并行来源，装配台只放大精魂
供应，冲压机只改变衬板用料。祭坛、神圣金和魂染钢均不要求电力。
"""
from copy import deepcopy


def build(jar, existing):
    m, ie, aa = "malum:", "immersiveengineering:", "actuallyadditions:"
    out = {}
    stone, fragment = m + "refined_soulstone", m + "arcane_charcoal_fragment"
    gold, steel = m + "hallowed_gold_nugget", m + "soul_stained_steel_ingot"
    plate, silk = m + "soul_stained_steel_plating", m + "soulwoven_silk"
    spool, calx = m + "esoteric_spool", m + "alchemical_calx"

    def ingredient(value):
        return {"tag": value[1:]} if value.startswith("#") else {"item": value}

    def edit(key, kind):
        if key in out or key in existing or jar[key]["type"] != kind:
            raise ValueError(key)
        out[key] = deepcopy(jar[key])
        return out[key]

    def add(name, recipe):
        key = "crust_to_cosmos:ritual/" + name
        if key in out or key in existing or key in jar:
            raise ValueError(key)
        out[key] = recipe

    def shape(key, pattern, **parts):
        recipe = edit(key, "minecraft:crafting_shaped")
        recipe["pattern"] = pattern.split("/")
        recipe["key"].update({symbol: ingredient(value) for symbol, value in parts.items()})

    # 只为首件用到的四种精魂和地面工坊提供配料。邪术精魂不在这条线。
    # 一块木炭拆八份，首批用四份。蓝图另加两份矿渣，换取更多同种精魂。
    for aspect, amount, a, b in (
        ("sacred", 2, "minecraft:wheat", "#minecraft:small_flowers"),
        ("arcane", 2, "#c:gems/quartz", "minecraft:redstone"),
        ("wicked", 3, "minecraft:coal", "minecraft:flint"),
        ("earthen", 2, "minecraft:clay_ball", "minecraft:gravel"),
        ("aqueous", 2, "minecraft:kelp", "minecraft:clay_ball"),
        ("aerial", 2, "minecraft:sugar_cane", "minecraft:paper"),
        ("infernal", 2, "minecraft:magma_block", "minecraft:nether_brick"),
    ):
        spirit = m + aspect + "_spirit"
        inputs = [ingredient(item) for item in (stone, fragment, a, b)]
        add("crafting/" + aspect, {
            "type": "minecraft:crafting_shapeless", "category": "misc",
            "ingredients": inputs, "result": {"id": spirit, "count": amount}
        })
        add("blueprint/" + aspect, {
            "type": ie + "blueprint", "category": "components",
            "inputs": inputs + [{"basePredicate": ingredient("#c:slag"), "count": 2}],
            "result": {"id": spirit, "count": amount * 3}
        })

    shape(m + "spirit_altar", "BYB/ZXZ/XXX", B="immersivegeology:refractory_brick")
    for name, metal, n, part in (
        ("hallowed_gold_ingot", "gold", 1, "#c:wires/copper"),
        ("soul_stained_steel_ingot", "iron", 2, "#c:slag"),
    ):
        recipe = edit(m + "spirit_infusion/" + name, m + "spirit_infusion")
        if recipe["input"]["item"] != "minecraft:" + metal + "_ingot":
            raise ValueError(name)
        recipe["input"]["count"] = recipe["result"]["count"] = n
        recipe["extraInputs"].append(dict(ingredient(part), count=1))
        if len(recipe["extraInputs"]) != 2:
            raise ValueError("Review altar support count for " + name)

    # 手作衬板耗一个整锭和四粒，冲压免去四粒和两块铁板。
    shape(m + "soul_stained_steel_plating", "IY /YXY/ YI", I="#c:plates/iron")
    add("metalpress/plating", {
        "type": ie + "metal_press", "energy": 3200, "input": ingredient(steel),
        "mold": ie + "mold_plate", "result": {"id": plate, "count": 2}
    })

    # 工具与防具保留原金属用量，分别用硬衬板和绸缎作内衬。
    for name, pattern in (
        ("helmet", "xxx/xLx"), ("chestplate", "xLx/xxx/xxx"),
        ("leggings", "xxx/xLx/x x"), ("boots", "xLx/x x"),
    ):
        for metal, lining in (("steel", plate), ("faraday", silk)):
            shape(ie + "crafting/armor_" + metal + "_" + name, pattern, L=lining)
    shape(ie + "crafting/voltmeter", "HpH/scs", H=gold)
    shape(aa + "travelers_sack", "SLS/FCF/LVL", F=silk)
    edit(aa + "void_sack", "minecraft:crafting_shapeless")["ingredients"].append(ingredient(spool))
    shape(aa + "handheld_filler", "IPI/DCD/HBH", H=gold)
    # 保留原透镜、附魔台与五枚强化钻石水晶，另两格使用炼金矿尘与魂织绸缎。
    lens = edit(aa + "lens_of_disenchanting", "minecraft:crafting_shapeless")
    if lens["ingredients"][-2:] != [ingredient(aa + "empowered_diamatine_crystal")] * 2:
        raise ValueError("Review disenchanting lens ingredients")
    lens["ingredients"][-2:] = [ingredient(calx), ingredient(silk)]
    return out
