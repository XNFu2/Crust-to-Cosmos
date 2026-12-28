"""跨车间的壳体、执行件、网络接口和末段装配。见 docs/INTERLOCK.md。

python -B tools/industry_build.py interlock
保留原输出、条件、组件和各专用序列化器。单做、原位升级与多件配方一起核对。
"""
from collections import Counter
from copy import deepcopy

from ground_check import require
from route_scan import ends

IE = "immersiveengineering:"
IG = "immersivegeology:"
CT = "crust_to_cosmos:"
O = "oritech:"
E = "enderio:"
MR = "modularrouters:"
LN = "logisticsnetworks:"
EC = "extendedcrafting:"
DE = "draconicevolution:"
AE = "ae2:"


def ingredient(value):
    if not isinstance(value, str):
        return deepcopy(value)
    if value.startswith("#"):
        return {"tag": value[1:]}
    return {"item": value if ":" in value else "minecraft:" + value}


def build(jar, existing):
    rows = {}

    def edit(key, kind):
        require(key not in rows and key not in existing and jar[key]["type"] == kind,
                "Check serializer or duplicate interlock recipe " + key)
        rows[key] = deepcopy(jar[key])
        return rows[key]

    def grid(key, pattern, *, kind="minecraft:crafting_shaped", **symbols):
        row = edit(key, kind)
        row["pattern"] = pattern.split("/")
        letters = dict.fromkeys(pattern.replace("/", "").replace(" ", ""))
        require(symbols.keys() <= letters.keys(), "Unused ingredients in " + key)
        row["key"] = {s: ingredient(symbols[s]) if s in symbols else row["key"][s] for s in letters}

    def mix(key, *parts):
        edit(key, "minecraft:crafting_shapeless")["ingredients"] = list(map(ingredient, parts))

    def assemble(name, inputs, outputs, energy, time):
        key = CT + "interlock/" + name
        require(key not in existing and key not in jar and key not in rows, "Duplicate " + key)
        rows[key] = {
            "type": CT + "precision_assembly", "blueprint": "components",
            "inputs": [{"basePredicate": ingredient(part), "count": n} for part, n in inputs],
            "fluid_input": {"fluid": IE + "phenolic_resin", "amount": 250},
            "outputs": [{"id": part, "count": n} for part, n in outputs], "energy": energy, "time": time,
        }

    iron, copper, steel = "#c:plates/iron", "#c:plates/copper", "#c:plates/steel"
    gold, silver, alloy = "#c:plates/gold", "#c:plates/silver", "#c:plates/electrum"
    stainless, titanium = "#c:plates/stainless_steel", "#c:plates/titanium"
    wire, signal = "#c:wires/copper", "#c:wires/electrum"
    rod, shaft, handle = "#c:rods/iron", "#c:rods/steel", "#c:rods/treated_wood"
    gear, pinion = "#c:gears/iron", "#c:gears/steel"
    bearing, drive = IE + "component_iron", IE + "component_steel"
    winding, field, wrap = IE + "wirecoil_copper", IE + "wirecoil_electrum", IE + "wirecoil_copper_ins"
    pipe, glass = IE + "fluid_pipe", IE + "insulating_glass"
    relay, contact, circuit = CT + "electromechanical_relay", CT + "pressed_contact", IE + "component_electronic"
    seal, board = CT + "pressure_seal", CT + "avionics_board"
    osmium, processor = CT + "osmium_contact", CT + "parallel_processor"
    coil, motor, chip = O + "magnetic_coil", O + "motor", O + "processing_unit"
    capacitor, pulse = E + "basic_capacitor", E + "pulsating_alloy_ingot"
    red_wire, diode = "morered:red_alloy_wire", "morered:diode"

    # 铜、铁、银炉的两条分支按前级对应。银炉整炉的无后缀配方来自铁炉，
    # 升级件的无后缀配方却从铜炉开始。保留各自的前级材料和原有条件。
    for tier, direct, upgrade, previous, pattern, parts in (
        ("copper", "", "", None, "ICI/BXB/ICI", dict(I=copper, C=wire, B="brick")),
        ("iron", "", "", None, "ICI/BXB/IRI", dict(I=iron, C=bearing, B="brick", R=relay)),
        ("iron", "2", "2", "copper", "ICI/GXG/IRI", dict(I=iron, C=bearing, G="#c:glass_blocks/colorless", R=relay)),
        ("silver", "", "2", "iron", "SGS/WXW/SRS", dict(S=silver, G=glass, W=signal, R=relay)),
        ("silver", "2", "", "copper", "SCS/WXW/SRS", dict(S=silver, C=bearing, W=signal, R=relay)),
        ("gold", "", "", "iron", "GCG/SXS/GBG", dict(G=gold, C=contact, S=silver, B="#c:storage_blocks/gold")),
        ("gold", "2", "2", "silver", "GCG/SXS/GBG", dict(G=gold, C=contact, S=glass, B="#c:storage_blocks/gold")),
        ("diamond", "", "", "gold", "DCD/GXG/DSD", dict(D="#c:gems/diamond", C=circuit, G=glass, S=drive)),
    ):
        body = "ironfurnaces:furnaces/" + tier + "_furnace" + direct
        kit = "ironfurnaces:upgrades/upgrade_" + tier + upgrade
        if previous:
            require(jar[body]["key"]["X"] == {"tag": "c:furnaces/" + previous}
                    and jar[kit]["key"]["X"] == {"tag": "c:ingots/" + previous}, "Check furnace pair " + body)
        grid(body, pattern, **parts)
        grid(kit, pattern, **parts)

    # 便携工具。木、铜建筑棒及手动锤钳留作开荒。高阶建筑棒不消耗有耐久的旧棒。
    wand = "constructionstick:"
    for tier, head, grip in (("iron", iron, rod), ("diamond", "#c:gems/diamond", shaft),
                             ("netherite", "#c:ingots/netherite", O + "reinforced_carbon_sheet")):
        grid(wand + tier + "_stick", "  H/ S /G  ", H=head, S=grip, G=handle)
    grid(wand + "template_angel", " GX/AOA/XG ", X=alloy, G=glass, A=contact)
    grid(wand + "template_battery", " GX/AOA/XG ", X=wire, G=glass, A=contact, O=capacitor)
    grid(wand + "template_destruction", " GX/AOA/XG ", G=glass, A=gear)
    grid(wand + "template_replacement", " GX/AOA/XG ", G=glass, A=pulse)
    grid(wand + "template_unbreakable", " GX/AOA/XG ", G=O + "industrial_glass_block", A=chip)
    magnet = "simplemagnets:"
    grid(magnet + "basicmagnet", "AWB/AC /AWD", A=iron, W=wire)
    grid(magnet + "advancedmagnet", "AWB/CDE/AWF", A=alloy, W=coil, F=diode)
    grid(magnet + "basic_demagnetization_coil", " A /BCB/DCD", A=relay, B=winding, C=iron, D=wire)
    grid(magnet + "advanced_demagnetization_coil", " A /BCB/CDC", A=circuit, B=coil, C=alloy)
    for name, tip, switch, shell in (
        ("building", "#c:gems/diamond", relay, iron),
        ("exchanging", bearing, "comparator", steel),
        ("destruction", gear, IE + "rs_engineering", steel),
        ("copy_paste", IE + "electron_tube", "rftoolscontrol:ram_chip", alloy),
        ("cut_paste", "shears", drive, "#c:plates/constantan"),
    ):
        grid("buildinggadgets2:gadget_" + name, "PWP/TST/PRP", P=shell, T=tip, S=switch, W=wire, R=contact)
    grid("buildinggadgets2:template_manager", "PTP/XCX/PWP", P=iron, T=IE + "electron_tube",
         X="paper", C=circuit, W=wire)
    grid("ironjetpacks:strap", " S /LLL/ S ", S=iron)
    for name, conductor, center, bridge in (
        ("basic", wire, rod, relay), ("advanced", signal, shaft, contact),
        ("elite", red_wire, coil, capacitor), ("ultimate", field, O + "superconductor", board),
    ):
        grid("ironjetpacks:" + name + "_coil", " WR/WSW/RW ", W=conductor, S=center, R=bridge)

    # 钨机械零件保留手工四板、蓝图两板。铜改作轴套。批量走 geo 的钼杆配方。
    grid(IG + "crafting/craft_tungsten_component", "P P/ I /P P", I=copper)
    joint = edit(IG + "blueprint/component_tungsten", IE + "blueprint")
    require(joint["inputs"][1] == {"tag": "c:ingots/copper"}, "Check tungsten bushing")
    joint["inputs"][1] = ingredient(copper)

    # #oritech:plating 中三种并行入口与 arc 铜护板同用框架和钢板。
    frame = O + "machine_frame_block"
    for name, material in (("iron", iron), ("nickel", "#c:plates/nickel"),
                           ("carbon", O + "reinforced_carbon_sheet")):
        grid(O + "crafting/" + name, "FSF/SMS/FSF", F=frame, S=steel, M=material)
        plated = edit(O + "assembler/plating" + name, O + "assembler")
        require(len(plated["ingredients"]) == 4 and plated["results"][0]["count"] == 8,
                "Check plating slots " + name)
        plated["ingredients"] = list(map(ingredient, [frame, steel, material, "#c:plates/plastic"]))
    grid(E + "pulsating_crystal", "PWP/GDG/PWP", W=signal, G=glass)
    grid("entangled:item", " AB/ CA/C  ", A=pulse, B=E + "pulsating_crystal", C=shaft)

    # 四色电缆同价，路由线路的初装仍交给 logic。现场升级和直接合成用同一块升级件。
    xn = "xnet:"
    adapter = xn + "connector_upgrade"
    for color in ("red", "yellow", "blue", "green"):
        grid(xn + "netcable_" + color, "s1s/WCW/sRs", W=wire, C=wrap, R=contact)
        grid(xn + "connector_" + color, "1C1/PRP/1K1", P=iron, R=relay, K=xn + "netcable_" + color)
    grid(adapter, "Po/DR", P=circuit, D="diamond", R=diode)
    for color in ("red", "yellow", "blue", "green", "routing"):
        grid(xn + "advanced_connector_" + color, "CU", U=adapter)

    # 标签枪、程序盘和打印机共享地面接口，保持 SFM 程序复制与清空规则。
    grid("sfm:cable", "DWD/BCB/DWD", W=wrap, B=iron)
    grid("sfm:disk", "pbp/aRc/ede", R=circuit, e=contact)
    grid("sfm:network_tool", " LC/ SP/S  ", S=rod, P=relay)
    grid("sfm:printing_press", "pip/sas/gxg", p=gold, s=bearing, g=shaft)
    for device, part in (("tough_cable", steel), ("tunnelled_manager", "sfm:cable")):
        # SFM 同时用 minecraft 命名空间注册横向配方，旋转布置时仍消耗相同零件。
        grid("sfm:" + device, "A A/PBP/A A", P=part)
        grid("minecraft:" + device + "_horizontal", "APA/ B /APA", P=part)
    grid("sfm:water_tank", "gbg/tpt/gbg", g=iron, t=pipe, p=IE + "fluid_pump")

    # 四级并行升级沿用原版各档吞吐。沿用物流网络自身的箱子、漏斗或前级升级。
    for tier, plate, part in (("iron", iron, bearing), ("gold", gold, "#c:gears/gold"),
                              ("diamond", "#c:gems/diamond", chip), ("netherite", "#c:ingots/netherite", board)):
        grid(LN + tier + "_upgrade", "PHP/CSC/PHP", P=plate, S=part)
    grid(LN + "mekanism_chemical_upgrade", "GTG/CSC/GTG", C=seal)
    grid(LN + "network_upgrade_ae2", "KCK/SIS/KCK", K=AE + "quartz_glass")
    grid(LN + "server_rack", "ECE/OPO/NSN", O=O + "industrial_glass_block", N=board)
    grid(LN + "dimensional_upgrade", "CEC/BSB/CEC", C=pulse)
    grid(LN + "wrench", "T T/BGB/PPP", G=relay, P=steel)
    mix(LN + "recipe_card", "paper", contact, wire)

    # 手工每批六个空白模块或四个空白升级。装配一次出两套。升级保留原生单件和四件输出。
    blank, blank_up, core = MR + "blank_module", MR + "blank_upgrade", MR + "augment_core"
    grid(blank, " R /PPP/WIW", R=relay, W=wire, I=iron)
    grid(blank_up, " C /PPP/WIW", C=contact, W=signal, I=iron)
    assemble("router_stock", [("paper", 8), (iron, 3), (wire, 3), (signal, 3), (relay, 2), (contact, 2)],
             [(blank, 12), (blank_up, 8)], 32000, 128)
    grid(MR + "activator_module", "RLR/DMD/WQW", R=relay, W=wire, Q=bearing)
    grid(MR + "bulk_item_filter", "IGI/MDM/IGI", I=iron, G=glass, D="toms_storage:item_filter")
    grid(MR + "energy_output_module", " R /GBG/ Q ", R=capacitor, G=signal, Q=coil)
    grid(MR + "energy_upgrade", "QRQ/ B /QGQ", Q=signal, R=capacitor, G=coil)
    grid(MR + "fluid_module", " C /GMG", G=pipe)
    grid(MR + "fluid_upgrade", " U /GBG", G=pipe)
    grid(MR + "speed_upgrade", "RIR/NBN/GZG", I=motor, N=wire, R=red_wire)
    grid(MR + "security_upgrade", " Q /NBN/ R ", N=contact, R=circuit)
    grid(MR + "sync_upgrade", "RST/RBR", R=wire, S=relay)
    grid(MR + "range_up_augment", " Q /QMQ/ S ", S=shaft)
    grid(MR + "range_down_augment", " S /QMQ/ Q ", S=shaft)
    grid(MR + "redstone_augment", " T /RMR/ T ", R=red_wire)
    grid(MR + "regulator_augment", " Q /CMC/ Q ", Q=contact)
    mix(MR + "stack_upgrade", blank_up, IE + "conveyor_basic", gear)
    mix(MR + "fast_pickup_augment", core, "fishing_rod", gear)
    mix(MR + "filter_round_robin_augment", core, "clock", relay)
    mix(MR + "vacuum_module", blank, "hopper", "ender_eye", motor)
    mix(MR + "void_module", blank, "lava_bucket", pipe)
    mix(MR + "sender_module_3", MR + "sender_module_2", "end_stone", "ender_chest", E + "pulsating_crystal")
    for kind, coupler in (("sender", pulse), ("puller", pulse), ("fluid", seal)):
        first = MR + kind + "_module" + ("" if kind == "fluid" else "_1")
        for n in (1, 4):
            key = MR + kind + "_module_2" + ("_x4" if n == 4 else "")
            require(jar[key]["result"]["count"] == n, "Check module upgrade yield " + key)
            mix(key, *([first] * n), coupler, *([contact] * (1 if n == 1 else 2)))

    # 无线供电两端各用四个核心，输入点另需一个通量块。保留原储能合并逻辑和六换一比例。
    flux = "fluxnetworks:"
    grid(flux + "flux_point", " c /cbc/ c ", b=IE + "coil_lv")
    grid(flux + "flux_plug", "PcP/cbc/ c ", P=alloy)
    grid(flux + "flux_block", "fcf/cWc/fcf", W=field)
    grid(flux + "flux_controller", "bcb/fDf/bbb", D=circuit)
    grid(flux + "flux_configurator", " fe/ of/o  ", o=shaft)
    grid(flux + "basic_flux_storage", "bbb/g g/bbb", g=glass)
    for tier, layer in (("herculean", E + "double_layer_capacitor"), ("gargantuan", O + "superconductor")):
        grid(flux + tier + "_flux_storage", "bbb/g g/bbb", g=layer, kind=flux + "flux_storage_recipe")

    # 菌丝发电机沿用原机架分级。按机架选绕组，按燃料选进料件。肉金属型不再接受任意锭。
    for tier, winding_type, families in (
        ("simple", winding, [(IE + "conveyor_basic", "culinary furnace pink"), (pipe, "frosty")]),
        ("advanced", coil, [(seal, "potion magma slimey"), (gear, "crimed death explosive"),
                            (circuit, "disenchantment ender"), (pinion, "rocket")]),
        ("supreme", field, [(seal, "halitosis meatallurgic"), (chip, "netherstar")]),
    ):
        for feed, family in families:
            for name in family.split():
                key = "industrialforegoing:mycelial_" + name
                require(jar[key]["key"]["M"] == {"tag": "industrialforegoing:machine_frame/" + tier},
                        "Check mycelial frame " + key)
                parts = {"B": steel} if name == "meatallurgic" else {}
                grid(key, "BBB/BCB/WMF", W=winding_type, F=feed, **parts)

    # 只替换框架的底托。保留旧框架、互连件、晶体数和 cosmos 给的批量升级优势。
    for name, foot in (("litherite", steel), ("erodium", gold), ("kyronite", stainless), ("pladium", titanium)):
        grid("envirocore:blocks/frames/ct_" + name, " C /AFA/ B ", B=foot)
    for count in (2, 4, 6, 8):
        key = "envirocore:items/ct_litherite" + str(count)
        require(jar[key]["result"]["count"] == count, "Check litherite yield")
        grid(key, "/".join(jar[key]["pattern"]), e=osmium)

    # 首枚龙芯不用聚合件。四枚批量同样消耗十六龙锭和四钻石。
    core = DE + "draconium_core"
    grid(DE + "components/draconium_core", "AWA/GDG/ACA", W=field, G=gold, D="#c:gems/diamond", C=osmium)
    assemble("draconium_cores", [("#c:ingots/draconium", 16), ("#c:gems/diamond", 4), (gold, 6),
                                 (field, 3), (osmium, 2), (AE + "engineering_processor", 1)],
             [(core, 4)], 128000, 320)
    mix(EC + "luminessence", "#c:dusts/glowstone", "#c:dusts/glowstone", red_wire, "gunpowder")
    grid(EC + "crystaltine_ingot", "DLLLLLD/DGINIGD/DGINIGD/DLLLLLD",
         kind=EC + "shaped_table", I=stainless, G=gold)
    for tier, plate, automation in (("basic", steel, chip), ("advanced", alloy, board),
                                    ("elite", stainless, processor), ("ultimate", titanium, CT + "cryogenic_manifold")):
        grid(EC + tier + "_auto_table", "BSB/CTC/BAB", A=automation)
        grid("applied_extended_crafting:table_" + tier + "_pattern_provider", "ABA/CDE/ABA", A=plate)
    _check(jar, rows)
    return rows


def _check(jar, rows):
    """检查同产物的并行配方与批量物料守恒，外部原料另由整包核查。"""
    for key, row in rows.items():
        if key in jar:
            for field in ("type", "neoforge:conditions", "conditions", "result", "results"):
                require(row.get(field) == jar[key].get(field), "Unexpected change in " + key + " " + field)

    def parts(key):
        row = rows[key]
        if "inputs" in row:
            costs = [(p["basePredicate"], p["count"]) for p in row["inputs"]]
        else:
            costs = [(row["key"][x], 1) for x in "".join(row["pattern"]) if x != " "]
        totals = Counter()
        for part, n in costs:
            totals[part.get("item") or "#" + part["tag"]] += n
        return totals

    for name in ("tough_cable", "tunnelled_manager"):
        require(parts("sfm:" + name) == parts("minecraft:" + name + "_horizontal"), "SFM routes " + name)
    for name in ("herculean", "gargantuan"):
        key = "fluxnetworks:" + name + "_flux_storage"
        require(parts(key)[jar[key]["key"]["b"]["item"]] == 6, "Flux storage count " + key)
    batch = CT + "interlock/draconium_cores"
    single = DE + "components/draconium_core"
    for token in ("#c:ingots/draconium", "#c:gems/diamond"):
        require(parts(batch)[token] == parts(single)[token] * rows[batch]["outputs"][0]["count"],
                "Dragon core bill " + token)
    blanks = rows[CT + "interlock/router_stock"]["outputs"]
    for stack in blanks:
        require(stack["count"] == 2 * rows[stack["id"]]["result"]["count"], "Check router batches")

    # 只看本模块内部的显式物品依赖。标签成员、设备成型和物品组件要单独核对。
    routes = {k: ends(v) for k, v in rows.items()}
    pending = set().union(*(outputs for _, outputs in routes.values()))
    while pending:
        made = set().union(*(outputs for inputs, outputs in routes.values() if not inputs & pending))
        require(bool(made & pending), "Interlock cycle " + str(sorted(pending)[:5]))
        pending -= made
