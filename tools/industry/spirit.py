"""二阶段选修。精魂材料接入刷怪、模拟、工厂、装备维护与远征。

精魂收集、祭坛、坩埚和两炉金属见地面精魂线 ritual。铁、金等普通原料以
地面工业已有供应计。没开工厂也能做首批矩阵，没做模型也能造工厂。
JAR 的 hostilenetworks:living_matter 和 woot_revived:fluid_infuser 是复产入口。
新增工艺只消耗通用预测。已编入的碎片仍按原法进伪刷怪笼，不用任务奖励。

按 16 个一批，首批矩阵用铁、金、黏土球、炼金矿尘、触片各 1 和玻璃板 4。
另补 48 个，三批原法用铁金各 3、炼金矿尘 3、触片 3、黏土球 3、玻璃板 12。
若留下主世界预测产物和经验软糖，蓝图一批改用铁金各 3、炼金矿尘 2、玻璃板 8
及上述副产各 1。主世界预测产物来自 data/hostilenetworks/data_models/zombie.json
的 base_drop。手工有保底，若副产已用完，可再模拟。金铁回收吃掉整件装备。

幽冥砧 28 锭、锤 11 锭，合计 39。首炉 20 批得 40 粉，余 1 锭可做指导书。
再做 3 种模具各 1 及 3 个工厂基座（各 4 锭 3 板，板按一锭一板）需
24 锭。手工补 12 批，或用模拟副产走 3 批蓝图，后者仍需 12 铁、12 紫水晶，
灵魂土从 12 降到 9，鲜活血肉与主世界预测产物各 3 取代 12 份奥术木炭。
物品灌注器和流体灌注器投产后可另用 12 粉、12 铁和 12 桶生命燃料补 24 锭。

扩建按 Woot guidebook/assets/factory/copper.snbt 的 31 件结构核算，不含外围机器。
17 铜塔柱、6 铜柱基和 1 铜生命单元合计用 68 + 12 + 4 = 84 铜碎片。
全手工 84 锤。先锤 7 次，再用 11 棱镜跑 11 批蓝图，每批回投 1 片净增 7 片，
正好 84 个，仍耗 7 × 4 + 11 × 28 = 336 铜。模具可复用，棱镜另需染料和矿尘。

仅静态核对。Reliquary 的 dropCraftingRecipesEnabled=false，不以合成掉落物为前提，
也不为掉落物开复制配方。IF Woot 的下界激光钻仍可供幽冥粉。工厂结构、战利品、
精魂类型产地和经验流体兼容依赖游戏运行。保留原组件、模具、条件和升级前件。
"""
from copy import deepcopy


def build(jar, existing):
    out = {}
    ie, ctc, vanilla = "immersiveengineering:", "crust_to_cosmos:", "minecraft:"
    m, w, h = "malum:", "woot_revived:", "hostilenetworks:"
    g, relic = "mob_grinding_utils:", "reliquary:"
    ap, ench = "apotheosis:", "apothic_enchanting:"
    contact, relay = ctc + "pressed_contact", ctc + "electromechanical_relay"
    sealed, control = ctc + "sealed_circuit", ctc + "industrial_control_unit"
    motor, core = "oritech:motor", "oritech:machine_core_1"
    red, cap = "enderio:redstone_alloy_ingot", "enderio:basic_capacitor"
    steel, iron, copper = "#c:plates/steel", "#c:plates/iron", "#c:plates/copper"
    pipe, belt, gear = ie + "fluid_pipe", ie + "conveyor_basic", ie + "component_steel"
    fabric, glass = ie + "hemp_fabric", ie + "insulating_glass"
    rod, wire, coil = "#c:rods/steel", "#c:wires/copper", ie + "wirecoil_electrum"
    calx, silk, spool = m + "alchemical_calx", m + "soulwoven_silk", m + "esoteric_spool"
    ash, flesh, coal = m + "hex_ash", m + "living_flesh", m + "arcane_charcoal"
    gold, plate = m + "hallowed_gold_nugget", m + "soul_stained_steel_plating"
    xp, model = g + "solid_xp_baby", h + "overworld_prediction"
    prism, stygian = w + "prism", w + "stygian_plate"

    def edit(key):
        if key in existing or key in out:
            raise ValueError(key)
        out[key] = deepcopy(jar[key])
        return out[key]

    def material(name):
        return {"tag": name[1:]} if name.startswith("#") else {"item": name}

    # 字母沿用 JAR 原键，尤其保留液体、药水和特殊谓词。数字为新工件。
    def shape(name, pattern, *parts):
        recipe = edit(name)
        keys = recipe["key"]
        assert recipe["type"] == "minecraft:crafting_shaped"
        recipe["pattern"] = pattern.split("/")
        assert all(len(s) == len(recipe["pattern"][0]) <= 3 for s in recipe["pattern"])
        keys.update({str(i): material(v) for i, v in enumerate(parts, 1)})
        assert set(pattern) - set("/ ") == set(keys), (name, pattern, keys)

    def mix(name, *parts):
        recipe = edit(name)
        recipe["ingredients"].extend(map(material, parts))
        assert len(recipe["ingredients"]) <= 9, name
        return recipe

    def add(name, recipe):
        key = ctc + "spirit/" + name
        assert key not in jar and key not in existing and key not in out
        out[key] = recipe

    def batch(name, result, count, *items):
        assert len(items) <= 6
        add(name, {"type": ie + "blueprint", "category": "components",
                   "inputs": [{"basePredicate": material(item), "count": n}
                              if n > 1 else material(item) for item, n in items],
                   "result": {"id": result, "count": count}})

    # 先能收魂，再做布匹和骨架。灌注只动台座辅料，原精魂组合和主物品不变。
    def infuse(name, *items):
        recipe = edit(m + "spirit_infusion/" + name)
        extra = recipe.setdefault("extraInputs", [])
        for item in items:
            value, n = item if isinstance(item, tuple) else (item, 1)
            extra.append(dict(material(value), count=n))
        assert len(extra) <= 4, name

    infuse("alchemical_calx", vanilla + "bone_meal", vanilla + "quartz")
    infuse("soulwoven_silk", fabric)
    infuse("esoteric_spool", (wire, 2), silk)
    infuse("living_flesh", vanilla + "honey_bottle")
    infuse("ether", calx)
    infuse("iridescent_ether", contact)
    infuse("imitation_flesh", silk)
    infuse("imitation_heart", spool)
    infuse("concentrated_gluttony", flesh)
    infuse("splash_of_gluttony", flesh, vanilla + "glass_bottle")
    infuse("splash_of_gluttony_from_concentrated_gluttony", vanilla + "glass_bottle")
    shape(m + "soulwoven_pouch", "1X1/ Y ", gold)
    shape(m + "gilded_ring", " #1/X X/ X ", silk)
    shape(m + "ornate_ring", "1# /X X/ X ", spool)
    shape(m + "gilded_belt", "XXX/#Y#/1#1", silk)
    shape(m + "ornate_necklace", "1X1/X X/ # ", gold)
    shape(m + "runic_brooch", "1Z1/ZXZ/2Y2", contact, silk)
    shape(m + "elaborate_brooch", "1Z1/ZXZ/2Y2", plate, spool)
    shape(m + "convoluted_lens", "1X1/XYX/ X ", glass)
    mix(m + "mimicry_relay", relay, spool)
    shape(m + "soulbinding_brazier", "YZY/X1X/W2W", coal, "immersivegeology:refractory_brick")
    infuse("runic_workbench", gear)
    infuse("tuning_fork", contact, rod)
    infuse("arcana_pylon", coil)
    infuse("repair_pylon", m + "mending_diffuser", gear)
    infuse("spirit_catalyzer", m + "blazing_diode")
    infuse("rite_unweaver", spool)
    infuse("artificers_claw", ie + "component_iron", wire)
    infuse("lamplighters_tongs", rod)
    infuse("catalyst_lobber", ie + "gunpart_barrel")
    # 坩埚附件成为各类工具的可复购部件。初级附件只走精魂祭坛。
    for name, part, mount in (
        ("accelerating_inlay", red, contact),
        ("blazing_diode", relay, copper),
        ("mending_diffuser", silk, pipe),
        ("impurity_stabilizer", ie + "component_iron", glass),
        ("prismatic_focus_lens", glass, gold),
        ("intricate_assembly", gear, sealed),
        ("shielding_apparatus", steel, coil),
        ("warping_engine", motor, cap),
        ("resonance_tuner", spool, relay),
        ("caustic_catalyst", coal, pipe),
        ("sympathy_drive", coil, sealed),
        ("stellar_mechanism", control, core),
        ("suspicious_device", sealed, relay),
    ):
        infuse(name, part, mount)
    for name, part in {
        "belt_of_the_magebane": "shielding_apparatus",
        "ring_of_arcane_prowess": "intricate_assembly",
        "ring_of_curative_talent": "mending_diffuser",
        "ring_of_manaweaving": "esoteric_spool",
        "ring_of_esoteric_spoils": "alchemical_calx",
        "ring_of_the_demolitionist": "blazing_diode",
        "ring_of_the_hoarder": "warping_engine",
        "ring_of_the_howling_maelstrom": "gust_igniter",
        "ring_of_the_rising_edge": "wind_tunnel",
        "necklace_of_the_narrow_edge": "soul_stained_steel_plating",
        "necklace_of_the_mystic_mirror": "prismatic_focus_lens",
        "ravenous_pouch": "imitation_flesh",
        "gluttonous_brooch": "imitation_heart",
        "glass_brooch": "prismatic_focus_lens",
        "tyrving": "caustic_catalyst",
        "edge_of_deliverance": "sympathy_drive",
        "weight_of_worlds": "shielding_apparatus",
        "erosion_scepter": "caustic_catalyst",
        "unwinding_chaos": "stellar_mechanism",
    }.items():
        infuse(name, m + part)
    infuse("gust_igniter", relay)
    infuse("wind_tunnel", motor)
    for name, part in (("wavebanker", cap), ("wavebreaker", relay),
                       ("wavecharger", coil), ("wavemaker", sealed)):
        infuse(name, part)

    # 实体捕获与经验固化。风扇、传送、吸收、固化均不消耗经验或模型。
    grind = g + "recipe_"
    shape(grind + "fan", "S1S/IRI/S2S", motor, relay)
    shape(grind + "fan_upgrade_height", "IFI/212/IFI", rod, wire)
    shape(grind + "fan_upgrade_width", "I1I/FFF/I2I", fabric, copper)
    shape(grind + "fan_upgrade_speed", "F1F/IRI/F2F", relay, red)
    shape(grind + "entity_conveyor", "1S1/IRI/2S2", belt, copper)
    shape(grind + "absorption_hopper", "1E1/2O2/OHO", glass, pipe)
    shape(grind + "absorbtion_upgrade", "1E1/ERE/OHO", contact)
    shape(grind + "tank", "IGI/1G1/IGI", pipe)
    shape(grind + "jumbotank", "ITI/T1T/ITI", gear)
    shape(grind + "tank_sink", "1I1/EHE/2T2", steel, pipe)
    shape(grind + "xp_tap", "O1/II/2 ", pipe, contact)
    shape(grind + "solidifier", "1P1/CHC/2T2", gear, sealed)
    shape(grind + "mould_blank", "1X1/XBX/2X2", gold, iron)
    shape(grind + "xpsolidifier_upgrade", "1R1/BXB/SRS", cap)
    shape(grind + "spikes", "1S1/SIS/222", rod, steel)
    shape(grind + "saw", "1DS/VRV/DID", motor)
    shape(grind + "saw_upgrade_beheading", "1H1/IRI/GHG", plate)
    shape(grind + "saw_upgrade_sharpness", "1S1/SRS/GSG", steel)
    shape(grind + "saw_upgrade_looting", "1L1/LRL/G2G", gold, xp)
    shape(grind + "saw_upgrade_arthropod", "1S1/SRS/G2G", calx, vanilla + "fermented_spider_eye")
    shape(grind + "saw_upgrade_fire", "1F1/FRF/G2G", coal, vanilla + "fire_charge")
    shape(grind + "saw_upgrade_smite", "1F1/FRF/G2G", gold, flesh)
    shape(grind + "ender_inhibitor", "1R1/IEI/2G2", coil, glass)
    shape(grind + "wither_muffler", "W1W/WSW/2W2", silk, plate)
    shape(grind + "dragon_muffler", "W1W/WEW/2W2", spool, silk)
    shape(grind + "mob_swab", "  W/ S1/W1 ", fabric)
    shape(grind + "spawner_upgrade_height", "1B1/EXE/EBE", rod)
    shape(grind + "spawner_upgrade_width", "E1E/BXB/E1E", coil)
    shape(grind + "cursed_feed", "BEB/RSX/BG1", ash)
    shape(grind + "nutritious_feed", "BCB/PSX/BW1", vanilla + "golden_carrot")

    # 数据模型的身份和熟练度仍由模组管理。工作台保留首批介质。
    shape(h + "deep_learner", "ORO/1G2/ODO", sealed, cap)
    shape(h + "framework", "1R1/DSD/CIC", calx)
    shape(h + "prediction_matrix", "IG1/GCG/2GN", calx, contact)
    shape(h + "fab_directive", "1G1/PRP/ P ", silk)
    shape(h + "data_center", "ENE/S1L/O2O", ctc + "avionics_board", core)
    shape(h + "data_center_io_port", "1B1/BRB/I2I", red, relay)
    batch("prediction_media", h + "prediction_matrix", 48, ("#c:ingots/iron", 3),
          ("#c:ingots/gold", 3), ("#c:glass_panes", 8), (calx, 2), (xp, 1), (model, 1))
    matter = h + "living_matter/"
    shape(matter + "overworld_to_nether", "1O1/ONO/ O ", vanilla + "soul_sand")
    shape(matter + "nether_to_ender", "1N1/NEN/ N ", vanilla + "ender_pearl")
    # 模拟副产要有实体基质。回收破损装备，避免四份预测换八铁、一铁换六金。
    for name, part, binder in (
        ("overworldian/arrow", vanilla + "feather", vanilla + "string"),
        ("overworldian/bone", vanilla + "calcite", calx),
        ("overworldian/cobweb", vanilla + "honeycomb", fabric),
        ("overworldian/gunpowder", "#c:dusts/sulfur", ash),
        ("overworldian/prismarine", vanilla + "kelp", vanilla + "flint"),
        ("overworldian/rotten_flesh", vanilla + "brown_mushroom", vanilla + "bone_meal"),
        ("overworldian/spider_eye", vanilla + "string", vanilla + "sugar"),
        ("hellish/blaze_powder", coal, vanilla + "magma_cream"),
        ("hellish/blaze_rod", vanilla + "blaze_powder", vanilla + "magma_cream"),
        ("hellish/ghast_tear", vanilla + "glass_bottle", flesh),
        ("hellish/nether_wart", vanilla + "soul_sand", vanilla + "bone_meal"),
        ("hellish/soul_sand", vanilla + "brown_mushroom", ash),
        ("extraterrestrial/ender_pearl", vanilla + "lapis_lazuli", calx),
        ("extraterrestrial/chorus_fruit", vanilla + "end_stone", vanilla + "honeycomb"),
        ("extraterrestrial/end_stone", vanilla + "calcite", vanilla + "chorus_fruit"),
    ):
        mix(matter + name, part, binder)
    mix(matter + "overworldian/iron_ingot", vanilla + "iron_chestplate", coal)["result"]["count"] = 4
    mix(matter + "hellish/gold_ingot", vanilla + "golden_helmet", calx)["result"]["count"] = 3

    # 幽冥工厂首件用手工粉。首批模具的材料不能用本厂产出的板与棱镜。
    mix(w + "stygian_dust", coal)
    batch("stygian_charge", w + "stygian_dust", 8, ("#c:ingots/iron", 4),
          ("#c:gems/amethyst", 4), (vanilla + "fire_charge", 4),
          (vanilla + "soul_soil", 3), (flesh, 1), (model, 1))
    shape(w + "stygian_anvil", "aaa/1b1/ccc", gear)
    shape(w + "stygian_hammer", " ba/ cb/c1 ", plate)
    for mold, part in (("plate_mold", steel), ("shard_mold", glass),
                       ("dye_casing_mold", copper), ("mob_shard", calx),
                       ("fake_spawner", control)):
        recipe = edit(w + "stygian_anvil/" + mold)
        assert "third_complementary" not in recipe
        recipe["third_complementary"] = material(part)
    shape(w + "enchanted_liquifier", "1p1/tct/2b2", spool, pipe)
    shape(w + "fluid_infuser", "1a1/cdc/2b2", pipe, sealed)
    shape(w + "item_infuser", "1a1/cdc/2b2", motor, belt)
    edit(w + "item_infuser/prism")["augment"] = material(calx)
    batch("copper_shards", w + "copper_shard", 8, (w + "copper_shard", 1),
          (vanilla + "copper_ingot", 28), (prism, 1))
    add("stygian_infusion", {"type": w + "item_infuser", "energy": 5000,
        "ingredient": material(w + "stygian_dust"), "augment": material("#c:ingots/iron"),
        "fluid": {"amount": 1000, "id": w + "vitality_fuel_fluid"},
        "output": {"count": 2, "id": w + "stygian_ingot"}})
    shape(w + "import", "1a1/bcb/2a2", belt, relay)
    shape(w + "export", "1a1/bcb/2a2", belt, pipe)
    shape(w + "factory_connect", "1a1/bcb/2a2", red, coil)
    shape(w + "factory_ctr_base_pri", "cdc/aba/1d2", control, cap)
    shape(w + "factory_ctr_base_sec", "cdc/aba/1d2", relay, sealed)
    shape(w + "factory_upgrade", "1a1/aba/2a2", steel, relay)
    shape(w + "layout", "1b1/bcb/2a2", glass, contact)
    shape(w + "upgrade_base", "1a1/aba/2a2", contact, steel)
    shape(w + "filter_upgrade", "1a1/aca/b2b", relay, belt)
    shape(w + "burn_upgrade", "1a1/aca/b2b", coal, m + "blazing_diode")
    shape(w + "end_dimension_upgrade", "bab/1c2/bab", m + "warping_engine", vanilla + "end_rod")
    shape(w + "nether_dimension_upgrade", "1a1/bcb/b2b", coal, vanilla + "magma_block")
    # 五级结构仍各自使用本级碎片、附魔板和原升级前件。功能件按用途消耗。
    tiers = (
        ("copper", copper, relay, vanilla + "honeycomb"),
        ("iron", iron, sealed, calx),
        ("gold", "#c:plates/electrum", cap, spool),
        ("diamond", steel, control, m + "intricate_assembly"),
        ("netherite", plate, ctc + "avionics_board", m + "shielding_apparatus"),
    )
    for level, frame, logic, lining in tiers:
        start = w + level + "_"
        shape(start + "plinth", "1a1/bcb/2a2", frame, stygian)
        shape(start + "pylon", "aba/bcb/1b1", coil)
        shape(start + "cell", "1b1/bcb/ab2", lining, logic)
        shape(start + "magmator", "cbc/1a1/cbc", pipe)
        shape(start + "looting_upgrade", "1a1/aca/b2b", lining, xp)
        shape(start + "efficiency_upgrade", "1a1/aca/b2b", frame, logic)
        shape(start + "rate_upgrade", "aba/1c1/a2a", motor, logic)
        shape(start + "mass_upgrade", "1a1/aba/a2a", frame, gear)
        shape(start + "decapitate_upgrade", "cac/aba/1a1", plate)
        shape(start + "xp_upgrade", "1a1/aca/b2b", lining, g + "solid_xp_block")
        if level != "copper":
            shape(start + "shard_drop_upgrade", "1a1/aca/b2b", prism, logic)

    # mob_tears 只由可重复取得的物资补给，高热值的附魔板仍有产能优势。
    for name, feed, amount in (("tissue", flesh, 1500), ("imitation", m + "imitation_flesh", 3500),
                               ("simulated", model, 500), ("experience", xp, 1000)):
        add("tears_" + name, {"type": w + "fluid_infuser", "energy": 2500,
            "ingredient": material(feed), "input_fluid": {"amount": 1000, "id": vanilla + "water"},
            "output_fluid": {"amount": amount, "id": w + "mob_tears_fluid"}})
    for name, feed, amount in (("ash", ash, 1500), ("heart", m + "imitation_heart", 3000),
                               ("hellish", h + "nether_prediction", 2000)):
        add("vitality_" + name, {"type": w + "fluid_infuser", "energy": 3000,
            "ingredient": material(feed), "input_fluid": {"amount": 1000, "id": w + "mob_tears_fluid"},
            "output_fluid": {"amount": amount, "id": w + "vitality_fuel_fluid"}})
    # 装备维护采用 gem_fused_slate 作底板。保留旧分解、切割、重铸和刷怪笼拆链入口。
    shape(ap + "gem_fused_slate", "D1D/DGD/D2D", calx, ash)
    shape(ap + "gem_case", "G1G/BEB/BNB", silk)
    shape(ap + "reforging_table", "1I1/ASA/NNN", plate)
    shape(ap + "augmenting_table", "1N1/GEG/PPP", m + "intricate_assembly")
    shape(ap + "sigil_of_enhancement", "GEG/1O1/GEG", m + "prismatic_focus_lens")
    shape(ap + "sigil_of_rebirth", "GGG/1E2/GGG", flesh, xp)
    shape(ap + "sigil_of_socketing", "1UG/EEE/GA1", gold)
    shape(ap + "sigil_of_withdrawal", "GBG/ELE/1M1", m + "convoluted_lens")
    shape(ap + "sigil_of_unnaming", "GGG/1F1/GGG", ash)
    shape(ap + "spawner_rune", "GEG/SES/1S1", plate)
    shape(ap + "burning_spawner_rune", "1C1/CSC/2C2", coal, vanilla + "magma_cream")
    shape(ap + "silent_spawner_rune", "1W1/WSW/ W ", fabric)
    shape(ap + "ignore_light_spawner_rune", "1S1/SPS/ S ", g + "tinted_glass")
    shape(ap + "initial_health_spawner_rune", "1P1/PSP/ P ", flesh)
    shape(ap + "redstone_control_spawner_rune", "1C1/CSC/2C2", relay, red)
    shape(ap + "spawn_range_spawner_rune", "1P1/PSP/2P2", motor, coil)
    shape(ap + "youthful_spawner_rune", "1T1/TST/ T ", xp)
    shape(ap + "echoing_spawner_rune", "E1E/EIE/E1E", spool)
    shape(ap + "ignore_conditions_spawner_rune", "1C1/EIE/ E ", m + "imitation_heart")
    shape(ap + "ignore_players_spawner_rune", "1N1/PIP/ E ", m + "imitation_flesh")
    shape(ap + "no_ai_spawner_rune", "1C1/CIC/ P ", sealed)
    # 书架升级不碰灌注等级、附魔数据及药水谓词。不同研究方向各有物料去向。
    shape(ench + "apothic_enchanting_table", "1T1/DOD/OOO", gold)
    shape(ench + "basic_bookshelf", "P1P/TTT/PPP", fabric)
    shape(ench + "scrap_tome", "B1B/BAB/BBB", silk)
    shape(ench + "beeshelf", "HBH/OKO/1B1", fabric)
    shape(ench + "dormant_deepshelf", "E1E/BBB/E2E", ash, calx)
    shape(ench + "echoing_deepshelf", "1E1/ B /CCC", m + "esoteric_spool")
    shape(ench + "soul_touched_deepshelf", "1E1/ B /CCC", m + "refined_soulstone")
    shape(ench + "echoing_sculkshelf", "1T1/SBS/SCS", m + "resonance_tuner")
    shape(ench + "soul_touched_sculkshelf", "1T1/SBS/SCS", m + "imitation_heart")
    shape(ench + "hellshelf", "N1N/BOP/NNN", coal)
    shape(ench + "blazing_hellshelf", "1F1/FIF/BBB", m + "blazing_quartz")
    shape(ench + "glowing_hellshelf", "1G1/ I /G G", m + "ether")
    shape(ench + "seashelf", "P1P/OBU/PPP", m + "aqueous_spirited_glass")
    shape(ench + "crystal_seashelf", "1P1/ I /P P", glass)
    shape(ench + "heart_seashelf", "1H1/PIP/PPP", gold)
    shape(ench + "endshelf", "E1E/IBN/EEE", m + "eldritch_spirited_glass")
    shape(ench + "pearl_endshelf", "E1E/NDN/E1E", m + "convoluted_lens")
    shape(ench + "draconic_endshelf", "1D1/ENE/EEE", plate)
    shape(ench + "filtering_shelf", "PSP/L1L/PSP", sealed)
    shape(ench + "sightshelf", "1IS/PEY/SI1", m + "prismatic_focus_lens")
    shape(ench + "sightshelf_t2", "EIE/PSP/EI1", m + "warping_engine")
    shape(ench + "library", "CSC/S1S/CTC", control)
    shape(ench + "prismatic_web", "1P1/PCP/ P ", silk)
    shape(ench + "inert_trident", "NNN/1H1/ I ", rod)

    # 狩猎补给。保留原掉落物总类、药水状态与启用条件，拆弹壳返金仍为 4:1。
    shape(relic + "magazines/empty_magazine", "I1I/IGI/S2S", contact, iron)
    shape(relic + "barrel_assembly", "I1I/EME/I2I", ie + "gunpart_barrel", steel)
    shape(relic + "grip_assembly", "I1I/IMI/2C2", ie + "gunpart_drum", silk)
    shape(relic + "hammer_assembly", "1IB/RMI/I2I", ie + "gunpart_hammer", contact)
    shape(relic + "handgun", "B1M/ISI/2G2", relay, plate)
    for kind, part in (("blaze", coal), ("storm", red), ("seeker", gold),
                       ("sand", calx), ("neutral", iron), ("concussive", ash)):
        mix(relic + "bullets/" + kind + "_bullet", part)
    shape(relic + "apothecary_mortar", "GNG/NGN/N1N", gear)
    shape(relic + "apothecary_cauldron", "GNG/ICI/1M1", pipe)
    shape(relic + "empty_potion_vial", "G1G/G G/ G ", gold)
    shape(relic + "glowing_water", "GBG/GDG/N1P", gold)
    mix(relic + "glowing_water_from_potion_vial", calx)
    mix(relic + "glowing_bread", vanilla + "honey_bottle")
    mix(relic + "holy_hand_grenade", ie + "empty_shell", ash)
    mix(relic + "infernal_claw", plate)
    mix(relic + "infernal_claws", silk, spool)
    mix(relic + "infernal_tear", coal)
    mix(relic + "fertile_essence", calx, vanilla + "bone_meal")
    mix(relic + "fertile_lily_pad", flesh)
    shape(relic + "fertile_potion", "GBG/GFG/C1Y", flesh)
    shape(relic + "aphrodite_potion", "GBG/GFG/R1C", vanilla + "honeycomb")
    shape(relic + "angelheart_vial", "GBG/GCG/F1F", m + "imitation_heart")
    shape(relic + "witherless_rose", "FNF/NRN/1N1", m + "imitation_flesh")
    shape(relic + "harvest_rod", "1RF/VTR/SV ", m + "mending_diffuser")
    shape(relic + "ender_staff", "1BE/NVB/SN ", m + "warping_engine")
    shape(relic + "serpent_staff", "1CE/ KC/S2 ", ash, spool)
    shape(relic + "rending_gale", "1BE/GVB/SG ", m + "wind_tunnel")
    shape(relic + "ice_magus_rod", "1DF/ VD/I2 ", m + "aqueous_spirited_glass", rod)
    shape(relic + "lantern_of_paranoia", "ISI/GMG/1I1", m + "ether")
    shape(relic + "magicbane", " NG/ IN/1  ", plate)
    shape(relic + "mercy_cross", "W1R/GLG/SGZ", m + "hallowed_gold_ingot")
    shape(relic + "twilight_cloak", "ICI/BCB/1C1", silk)
    for artifact, supply, lining in (
        ("crimson_cloth", fabric, silk),
        ("salamander_eye", m + "ether", glass),
        ("shears_of_winter", plate, m + "aqueous_spirited_glass"),
        ("sojourner_staff", m + "blazing_diode", rod),
        ("rod_of_lyssa", spool, wire),
        ("destruction_catalyst", m + "caustic_catalyst", steel),
        ("fortune_coin", contact, gold),
        ("hero_medallion", spool, xp),
        ("angelic_feather", silk, m + "aerial_spirited_glass"),
        ("interdiction_torch", coal, m + "refined_soulstone"),
        ("void_tear", m + "convoluted_lens", glass),
        ("wraith_node", coil, sealed),
        ("kraken_shell_fragment", calx, silk),
        ("kraken_shell", m + "prismatic_focus_lens", plate),
        ("emperor_chalice", pipe, gold),
        ("infernal_chalice", m + "blazing_diode", steel),
        ("alkahestry_altar", m + "intricate_assembly", control),
    ):
        mix(relic + artifact, supply, lining)
    return out
