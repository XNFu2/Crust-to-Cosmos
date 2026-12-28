"""地面作坊。木料、绑绳和铁杆从开局一直用到元件蓝图。

工作台、劈木、手磨、砧板、草纤维和燧石刀保留原入口。第一批耐火黏土球
一半砌熔炉，另一半烧砖。剪树叶前就能用燧石碎片做剪刀，草纤维可用普通线
替代。压榨机、畜力和蜂场均不挡第一件工具。
手工铁漏斗吃一个木漏斗，循环和马力的都行。四个共用 8 铁板、8 铁杆和 4 铜粒。
工程师装配台用 4 个木漏斗、8 铁板、4 铁杆、2 铜粒，省 4 杆和 2 粒。
32 根铁轨够做 8 组循环输送带。手工 12 杆、2 板和 4 木板，蓝图 10 杆、2 板
和 4 防腐木板。铁杆按 IE 两锭四杆算，冲压省料另计。蓝图不需要精密装配机。

核过原版、Horse Powered、Cyclic、农夫乐事、Aquaculture、IE、Mekanism 的
相关数据配方。保留拆矿车、锯木和背包升级的组件语义。动态回收和掉落需另核。
"""
from copy import deepcopy


def build(jar, existing):
    out = {}
    root = "crust_to_cosmos:workshop/"
    hp, fd, cy = "horsepowered:", "farmersdelight:", "cyclic:"
    ie, aq, sup = "immersiveengineering:", "aquaculture:", "supplementaries:"
    wood, slab, logs = "#minecraft:planks", "#minecraft:wooden_slabs", "#minecraft:logs"
    rod, plate, rivet = "#c:rods/iron", "#c:plates/iron", "#c:nuggets/copper"
    treated, grip = "#immersiveengineering:treated_wood", ie + "wooden_grip"
    straw, cord, canvas = fd + "straw", fd + "rope", fd + "canvas"
    fiber, flake = "flint_tools_reworked:grass_fiber", "flint_tools_reworked:flint_pieces"
    tie, leather = (fiber, "string"), "#c:leathers"
    hopper = (cy + "hopper", hp + "wooden_hopper")
    firebrick = "immersivegeology:refractory_brick"
    stone, clay = "#minecraft:stone_crafting_materials", "immersivegeology:raw_fire_clay"

    def name(item):
        return item if ":" in item else "minecraft:" + item

    def ingredient(item):
        if isinstance(item, tuple):
            return [ingredient(x) for x in item]
        return {"tag": item[1:]} if item.startswith("#") else {"item": name(item)}

    def add(key, row):
        if key in out or key in existing:
            raise ValueError("Duplicate workshop recipe " + key)
        out[key] = row
        return row

    def edit(key):
        key = name(key)
        return add(key, deepcopy(jar[key]))

    def grid(key, pattern, **parts):
        row = edit(key)
        if row["type"] != "minecraft:crafting_shaped":
            raise ValueError("Unexpected serializer " + key)
        row.update(pattern=pattern.split("/"), key={k: ingredient(v) for k, v in parts.items()})

    def mix(key, *items):
        row = edit(key)
        if row["type"] != "minecraft:crafting_shapeless":
            raise ValueError("Unexpected serializer " + key)
        row["ingredients"] = [ingredient(v) for v in items]

    def batch(key, count, *parts):
        inputs = [{"basePredicate": ingredient(x), "count": n} for x, n in parts]
        add(root + "blueprint/" + key.removeprefix(ie), {"type": ie + "blueprint", "category": "components",
            "inputs": inputs, "result": {"id": name(key), "count": count}})

    # 木作。保留 8 板一箱、7 板一桶，避免锯回更多板材。两种木漏斗均不耗金属。
    grid("chest", "PPP/PFP/PPP", P=wood, F=tie)
    grid("barrel", "PSP/PRP/PSP", P=wood, S=slab, R=cord)
    grid(hp + "crafting/wooden_hopper", "S S/SCS/ F ", S="stick", C="chest", F=tie)
    grid(cy + "hopper", "S S/SCS/ R ", S=slab, C="#c:chests/wooden", R=cord)
    grid("hopper", "P P/RHR/ N ", P=plate, R=rod, H=hopper, N=rivet)
    grid("cauldron", "R R/P P/PPP", P=plate, R=rod)
    grid("composter", "S S/STS/SSS", S=slab, T=straw)
    grid(fd + "stove", "IPI/BCB/BRB", I=rod, P=plate, B="bricks", C="campfire", R=firebrick)
    grid(fd + "skillet", " PP/ IP/R  ", P=plate, I="iron_ingot", R=rod)
    grid("campfire", " S /SCS/LTL", S="stick", C="#minecraft:coals", L=logs, T=tie)
    grid("soul_campfire", " S /SCS/LTL", S="stick", C="#minecraft:soul_fire_base_blocks", L=logs, T=tie)
    grid("furnace", "SCS/S S/SCS", S=stone, C=clay)
    batch("furnace", 4, (stone, 24), (clay, 4))
    grid("smoker", "LCL/BFB/LRL", L=logs, C="campfire", B="brick", F="furnace", R=rod)
    grid("blast_furnace", "PRP/IFI/BBB", P=plate, R=rod, I="iron_ingot", F="furnace", B=firebrick)
    grid(hp + "crafting/drying_rack", "SSS/PFP/SSS", S="stick", P=wood, F=tie)
    grid(hp + "crafting/chopper", "IAI/LOL/LRL", I=plate, A="iron_axe", L=logs,
         O=hp + "chopping_block", R=cord)
    grid(hp + "crafting/grindstone", " R /SHS/LLL", R=cord, S="stone",
         H=hp + "hand_grindstone", L=logs)
    grid("grindstone", "SRS/PHP", S="stick", R=rod, P=wood, H=hp + "hand_grindstone")
    grid("stonecutter", " F /RPR/SSS", F="flint", R=rod, P=plate, S="stone")
    grid("smithing_table", "PRP/SCS/W W", P=plate, R=rod, S=slab, C="crafting_table", W=wood)
    grid("anvil", "BBB/RAR/PIP", B="iron_block", R=rod, A=hp + "granite_anvil", P=plate, I="iron_ingot")
    grid("loom", "RSR/S S/PPP", R=cord, S="string", P=wood)
    grid("cartography_table", "PPP/BCB/W W", P="paper", B="black_dye", C=fd + "cutting_board", W=wood)
    grid("fletching_table", "FTF/PCP/W W", F="flint", T="feather", P=slab, C=fd + "cutting_board", W=wood)

    # 木架与容器。补充模组的功能开关仍在原配方。收纳格保留材质、名称和原产量。
    grid(sup + "jar", "GSG/G G/GRG", G="glass", S=slab, R=cord)
    grid(sup + "faucet", " S /RPR/  N", S="stick", R=rod, P=plate, N=rivet)
    grid(sup + "sack", "FRF/F F/FCF", F="#c:crops/flax", R=cord, C=canvas)
    grid(sup + "sack_3", "CRC/C C/CSC", C=canvas, R=cord, S=straw)
    grid(sup + "lunch_basket", " R /BCB/ S ", R=cord, B="bamboo", C=fd + "bamboo_basket", S=canvas)
    grid(sup + "bellows", "SSS/LCL/SRS", S=slab, L=leather, C=canvas, R=rod)
    grid(sup + "pulley", "WSW/RIR/WSW", W=wood, S=slab, R=cord, I=rod)
    grid(sup + "item_shelf", "S S/PLP", S="stick", P=slab, L=cord)
    grid(cy + "shelf", "S S/PRP", S="stick", P="#minecraft:wooden_pressure_plates", R=cord)
    grid(cy + "crafting_stick", " PP/ RP/S  ", P=wood, S="stick", R=cord)
    grid(cy + "scaffold_fragile", "S S/ R /S S", S="stick", R=tie)
    grid(cy + "scaffold_replace", "S S/RDR/S S", S="stick", R=cord, D="dirt")
    grid(cy + "scaffold_responsive", "S S/RDR/S S", S="stick", R=cord, D="#c:dyes/red")
    grid("scaffolding", "BRB/B B/BSB", B="bamboo", R=cord, S="string")
    grid(fd + "scaffolding_from_canvas", "BRB/B B/BCB", B="bamboo", R=cord, C=canvas)
    grid("ladder", "SFS/SSS/SFS", S="stick", F=tie)
    # 每三架梯子用了七根木棍，砧板逐架拆，锯木机仍三架一批。
    edit(hp + "chopping/ladder_to_sticks")["result"]["count"] = 2
    grid("armor_stand", "SSS/RTR/SBS", S="stick", R=cord, T=wood, B="smooth_stone_slab")
    grid("flower_pot", "B B/ C / B ", B="brick", C="clay_ball")
    grid("item_frame", "SRS/SLS/SRS", S="stick", R=cord, L=leather)
    edit("mekanism:sawing/item_frame")["main_output"]["count"] = 6
    mix("glow_item_frame", "item_frame", "glow_ink_sac", "glow_berries")
    grid("painting", "SRS/SWS/SSS", S="stick", R=cord, W="#minecraft:wool")
    grid(fd + "painting_from_canvas", "SRS/SCS/SSS", S="stick", R=cord, C=canvas)
    edit(cy + "crusher/painting")["bonus"]["bonus"]["count"] = 7
    mix("book", "paper", "paper", "paper", leather, tie)
    mix(fd + "book_from_canvas", "paper", "paper", "paper", canvas, cord)
    grid("bookshelf", "PPP/BBB/PRP", P=wood, B="book", R=cord)
    grid("chiseled_bookshelf", "PPP/SSS/PRP", P=wood, S=slab, R=cord)
    grid("lectern", "SSS/RBR/ S ", S=slab, R=cord, B="bookshelf")
    for item, n in (("bookshelf", 5), ("chiseled_bookshelf", 5), ("lectern", 7)):
        edit("mekanism:sawing/" + item)["main_output"]["count"] = n

    # 铁杆兼作轮轴和导轨。拆车仍能拿回原装矿车与载荷，不返还紧固件。
    grid("rail", "RWR/RPR/RWR", R=rod, W=wood, P=plate)
    grid("mekanism:rails", "OWO/ORO/OWO", O="#c:ingots/osmium", W=treated, R=rod)
    grid("minecart", "PNP/RPR/RNR", P=plate, R=rod, N=rivet)
    mix("chest_minecart", "minecart", "#c:chests/allowed_in_vehicles", cord)
    mix("hopper_minecart", "minecart", "hopper", rod)
    mix("furnace_minecart", "minecart", "furnace", firebrick)
    batch("chest", 4, (wood, 32), (cord, 1))
    batch("barrel", 4, (wood, 24), (slab, 8), (cord, 2))
    batch("hopper", 4, (hopper, 4), (plate, 8), (rod, 4), (rivet, 2))
    batch("cauldron", 2, (plate, 9), (rod, 4))
    batch("rail", 32, (rod, 10), (plate, 2), (treated, 4))
    batch("ladder", 12, ("stick", 28), (cord, 2))

    # 生存工具。无铁时仍能做燧石剪刀、鱼竿和弓，鞍不依赖搜箱、村民或已经驯好的坐骑。
    grid(cy + "shears_flint", " F/FT", F=flake, T=tie)
    grid("shears", "I I/ N /F F", I="iron_ingot", N=rivet, F=tie)
    grid(cy + "shears_obsidian", " O/OS", O="obsidian", S="shears")
    mix("flint_and_steel", "flint", "iron_ingot", tie)
    grid("brush", " F /TRT/ S ", F="feather", R="copper_ingot", S="stick", T=tie)
    grid("spyglass", " A /NCN/ C ", A="amethyst_shard", C="copper_ingot", N=rivet)
    grid("bow", " SR/S T/ SR", S="stick", R=cord, T="string")
    grid("crossbow", "SIS/RHR/ T ", S="stick", I=rod, R=cord, H="tripwire_hook", T=grip)
    batch(grip, 4, ("#c:rods/treated_wood", 12), (leather, 3), (rivet, 4))
    grid("lead", "RR /RS /  R", R=cord, S="#c:slime_balls")
    # 粗布路线无需黏液。回收只留下一截绳子，不能把田里的草秆拆成黏液球。
    edit(cy + "solidifier/lead")["ingredients"] = [ingredient(cord), ingredient("string")]
    salvage = edit(cy + "crusher/lead")
    salvage["result"] = {"id": cord, "count": 1}
    del salvage["bonus"]
    grid("fishing_rod", "  S/ SR/S F", S="stick", R=cord, F=flake)
    line, hook = aq + "fishing_line", aq + "iron_hook"
    grid(line, " S /SRS/ S ", S="string", R=cord)
    grid(aq + "iron_fishing_rod", "  R/ RL/TH ", R=rod, L=line, T="fishing_rod", H=hook)
    for tier, material in (("golden", "gold_ingot"), ("diamond", "diamond"),
                           ("neptunium", aq + "neptunium_ingot")):
        grid(aq + tier + "_fishing_rod", "  M/ ML/GH ", M=material, L=line, G=grip, H=hook)
    grid(aq + "worm_farm", "DTD/BCB/DTD", D="dirt", T=straw, B=cy + "biomass", C="composter")
    grid(aq + "tackle_box", "GNG/PBP/HLH", G="#aquaculture:tackle_box_green", N=rivet, P=plate,
         B="#c:chests/wooden", H=hook, L=line)
    add(root + "saddle", {"type": "minecraft:crafting_shaped", "category": "equipment",
         "pattern": ["LLL", "RCR", "I I"],
         "key": {k: ingredient(v) for k, v in dict(L=leather, R=cord, C=canvas, I=rod).items()},
         "result": {"id": "minecraft:saddle", "count": 1}})

    # 蜂场。普通蜜脾和生产蜜蜂的混合蜜脾共用木框。蜂蜜与蜡路线仍需先取得相应流体。
    grid("beehive", "PRP/HHH/PPP", P=wood, R=cord, H="honeycomb")
    grid("productivebees:nests/beehive", "PCP/HHH/PPP", P=wood, C=canvas, H="#c:honeycombs")
    for key, parts in (("solidifier_honeyhive", ("chest", "honeycomb", cord)),
                       ("wax_hive", ("chest", canvas))):
        edit(cy + "solidifier/" + key)["ingredients"] = [ingredient(x) for x in parts]
    return out
