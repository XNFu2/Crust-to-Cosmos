"""AE 电路、存储介质、调度与返航扩建。数据取现装 AE2 19.2.20 等 JAR。

按 EXPERT_PACK_PROGRESSION §六先逆查两个订单，再从模板、硅和手头触片正推。
一台终端 + 一条存储总线要各一批成型、破坏核心，共 3 枚逻辑处理器。
旧箱仍可先用，首批 3 金、3 硅、3 红石共压印 9 次，模板留机，核心用尽。
第一枚 16k 递归 9 枚 1k、3 枚 4k，净耗 9 逻辑、4 运算。三枚手工要 27、12。
已有高速线时，三枚 16k 正好用 9 批 1k、3 批 4k、1 批 16k，消耗 27 逻辑、8 运算，
另耗 3.5 桶酚醛树脂、3 块电路板、1 块航电板等。只做一枚时 4k 走一批，16k 手工，
共 3 运算，余量为零。此处仅算裸件，已持有成品处理器，未计备料设备或额外封装。
整线先造小盘再决定扩建，整盘直做按同一外壳料表展开，拆解只退外壳和组件。
不改原生升级、部件互转、着色、组合终端、装甲重置、模板复制或旧 CTC 门槛。
AE 反应仓和装配器按原 JSON 槽数、条件、液体与输出结构处理。配方静态验收，
AE2 手册 condenser.md 确认物质球来自聚合器，ExtendedAE 的 entro_seed.md 确认种子
右击福鲁伊克斯块可起步。普通赛特斯与充能品的标签重叠，高速线双料配方显式分开。
不模拟陨石掉落、水中转化、ME 频道、拆解、配方排序和运行时组件继承。
"""
from copy import deepcopy

AE = "ae2:"
EX = "extendedae:"
MC = "megacells:"
AD = "advanced_ae:"
FL = "appflux:"
CT = "crust_to_cosmos:"
IE = "immersiveengineering:"
NEW = CT + "aether/"


def ingredient(name):
    if name.startswith("#"):
        return {"tag": name[1:]}
    return {"item": name if ":" in name else AE + name}


def build(jar, existing):
    recipes = {}
    contact, relay, sealed = (CT + n for n in (
        "pressed_contact", "electromechanical_relay", "sealed_circuit"))
    board, frame, seal, parallel, manifold, osmium, isotope = (CT + n for n in (
        "avionics_board", "orbital_frame", "pressure_seal", "parallel_processor",
        "cryogenic_manifold", "osmium_contact", "isotope_matrix"))
    iron, steel, copper = ("#c:plates/" + n for n in ("iron", "steel", "copper"))
    wire = "#c:wires/copper"
    coil, motor, gear, pump, pipe, insulator, pcb = (IE + n for n in (
        "coil_lv", "component_iron", "component_steel", "fluid_pump",
        "fluid_pipe", "insulating_glass", "circuit_board"))
    glass, bright, charged = "quartz_glass", "quartz_vibrant_glass", "charged_certus_quartz_crystal"
    fluix, dust, fiber = "fluix_crystal", "fluix_dust", "quartz_fiber"
    logic, calc, eng = "logic_processor", "calculation_processor", "engineering_processor"
    form, destroy, cable = "formation_core", "annihilation_core", "fluix_glass_cable"
    smart, trunk = "fluix_smart_cable", "fluix_smart_dense_cable"
    basic, adv = "basic_card", "advanced_card"
    small, medium, array = "cell_component_1k", "cell_component_4k", "cell_component_16k"
    buffer, machine, concurrent = (EX + n for n in ("ingredient_buffer", "machine_frame", "concurrent_processor"))
    accum, quantum = MC + "accumulation_processor", AD + "quantum_processor"
    resin, energy = FL + "harden_insulating_resin", FL + "energy_processor"
    red, glow = "#c:dusts/redstone", "#c:dusts/glowstone"
    quartz, certus = "#ae2:all_quartz_dust", "#ae2:all_certus_quartz"

    def copy(key):
        if key in existing or key in recipes:
            raise ValueError("AE 重复改写 " + key)
        recipes[key] = deepcopy(jar[key])
        return recipes[key]

    def grid(key, pattern, **keys):
        """保留小写的原符号、条件、输出数量及数据组件。"""
        v = copy(key)
        assert v["type"] == "minecraft:crafting_shaped"
        v["pattern"] = pattern.replace(".", " ").split("/")
        symbols = set("".join(v["pattern"])) - {" "}
        assert keys.keys() <= symbols, key
        v["key"] = {c: ingredient(keys[c]) if c in keys else v["key"][c] for c in sorted(symbols)}

    def add(key, *parts):
        v = copy(key)
        assert v["type"] == "minecraft:crafting_shapeless"
        v["ingredients"].extend(map(ingredient, parts))
        assert len(v["ingredients"]) <= 9

    def sized(part):
        name, n = part if isinstance(part, tuple) else (part, 1)
        return {"amount": n, "ingredient": ingredient(name)}

    def assemble(name, *parts, replace=None):
        key = name if ":" in name else EX + "assembler/" + name
        v = copy(key)
        assert v["type"] == "extendedae:crystal_assembler"
        for i, part in (replace or {}).items():
            v["input_items"][i] = sized(part)
        v["input_items"].extend(map(sized, parts))
        assert len(v["input_items"]) <= 8

    def batch(out, count, *parts, fluid=250):
        """高速装配线用元件蓝图，搭配酚醛树脂，最多六种料。"""
        def size(x):
            if isinstance(x, tuple):
                return {"basePredicate": ingredient(x[0]), "count": x[1]}
            return {"basePredicate": ingredient(x), "count": 1}
        product = {"id": ingredient(out)["item"], "count": count}
        key = NEW + "line/" + product["id"].split(":")[1]
        assert len(parts) <= 6 and key not in recipes and key not in existing
        v = {"inputs": list(map(size, parts))}
        v.update(type=CT + "precision_assembly", blueprint="components", energy=48000,
                 time=160, fluid_input={"fluid": IE + "phenolic_resin", "amount": fluid},
                 outputs=[product])
        recipes[key] = v

    # 首机只要求旧厂铜线与铁板，能手摇充能罗盘。硅料仍可从石英粉直接烧出。
    block, part = AE + "network/blocks/", AE + "network/parts/"
    item, network, tool = AE + "materials/", AE + "network/", AE + "tools/"
    grid(block + "crystal_processing_charger", "IWI/I../IWI", I=iron, W=wire)
    grid(block + "crank", "aaa/..a/..M", M=motor)
    grid(AE + "decorative/quartz_glass", "aba/bIb/aba", I=insulator)
    grid(AE + "decorative/quartz_vibrant_glass", ".a./FbF/.a.", F=fiber)
    grid(part + "quartz_fiber_part", "aGa/bbb/aGa", G=glass)
    grid(AE + "misc/fluixpearl", "aba/bcb/FbF", F=fiber)
    grid(AE + "misc/tank_sky_stone", "aPa/aba/aSa", P=pipe, S=seal)
    grid(AE + "misc/tiny_tnt", ".a./bFb/.a.", F=fiber)
    grid(block + "crystal_processing_growth_accelerator", "IbI/cdc/RbR", I=iron, R=relay)
    grid(network + "crystal_resonance_generator", "WfW/cqc/IRI", W=wire, I=iron, R=relay)
    grid(block + "energy_energy_acceptor", "IbI/bCb/IbI", I=iron, C=coil)
    grid(block + "energy_energy_cell", "aba/bcb/WaW", W=wire)
    grid(block + "energy_dense_energy_cell", "aaa/CbC/aaa", C=IE + "capacitor_lv")
    grid(block + "energy_vibration_chamber", "ded/IbI/RcR", I=iron, R=relay)
    grid(block + "io_condenser", "SbS/GcG/SPS", S=steel, G=glass, P=motor)

    # 处理器保留顶、底匹配，压印中槽决定键合材料。第一批并行处理器不依赖晶体装配器。
    for key, middle in (
        (AE + "inscriber/calculation_processor", contact),
        (AE + "inscriber/engineering_processor", sealed),
        (EX + "inscriber/concurrent_process", board),
        (MC + "inscriber/accumulation_processor", EX + "entro_ingot"),
        (FL + "inscriber/energy", relay),
        (AD + "quantum_processor", osmium),
    ):
        press = copy(key)
        assert press["mode"] == "press"
        press["ingredients"]["middle"] = ingredient(middle)
    # 四片共用两套键合件，金、钻石等印刷基片逐片投入，不复制贵金属。
    for name, bond, filler in (
        (calc, contact, "certus_quartz_dust"), (eng, sealed, dust),
        ("concurrent_processor", board, EX + "entro_dust"),
        ("accumulation_processor", EX + "entro_ingot", dust),
        ("energy_processor", relay, FL + "charged_redstone"),
        (AD + "quantum_processor_eae", osmium, AD + "quantum_infused_dust")
    ):
        assemble(name, (filler, 2), replace={2: (bond, 2)})
    assemble(logic, replace={2: (FL + "redstone_crystal", 1)})

    # 从核心到成对执行部件，接口和终端共用同一批核心。
    for name in ("formation", "annihilation"):
        grid(item + name + "core", ".W./abc/.W.", W=wire)
    grid(block + "interfaces_interface", "IGI/cRd/IGI", I=iron, G=glass, R=relay)
    grid(part + "panels_semi_dark_monitor", "Fab/IRb/Fab", I=iron, R=contact, F=fiber)
    add(part + "terminals", cable, contact)
    add(part + "storage_bus", relay, cable)
    grid(part + "import_bus", ".a./IcI/.M.", I=iron, M=motor)
    grid(part + "export_bus", ".R./IbI/.c.", I=iron, R=relay)
    grid(part + "toggle_bus", ".R./bcb/.a.", R=relay)
    add(part + "level_emitter", relay, cable)
    add(part + "energy_level_emitter", relay, coil)
    add(part + "monitors_storage", cable, basic)
    add(part + "monitors_conversion", "capacity_card")
    grid(part + "tunnels_me", ".S./FbF/ccc", S=smart, F=sealed)
    # 两种朝向共用元件，避免保留更廉价的竖排配方。
    for name, other, motor_part in (
        ("formation_plane", "formation_plane_alt", "minecraft:piston"),
        ("annihilation_plane_alt", "annihilation_plane_alt2", motor),
    ):
        grid(part + name, "aaa/IcI/.M.", I=iron, M=motor_part)
        grid(part + other, ".Ib/Mcb/.Ib", I=iron, M=motor_part)
    add(part + "terminals_crafting", "blank_pattern", "printed_silicon")
    add(part + "terminals_pattern_encoding", "blank_pattern", basic)
    add(part + "terminals_pattern_access", "memory_card", smart)
    grid(block + "pattern_providers_interface", "IbI/cPd/IRI", I=steel, P="blank_pattern", R=relay)
    craft = network + "crafting/"
    grid(craft + "patterns_blank", "aba/FcF/ICI", F=fiber, I=iron, C=contact)
    grid(craft + "molecular_assembler", "IbI/cde/MbM", I=steel, M=motor)
    grid(block + "cell_workbench", "aba/IdI/RPR", I=iron, R=relay, P="blank_pattern")
    grid(block + "storage_chest", "GbG/cHc/ICI", G=glass, H="item_cell_housing", I=iron, C=contact)
    grid(block + "storage_drive", "IbI/cHc/IbI", I=steel, H="item_cell_housing")
    grid(block + "io_port", "aTa/bcb/RLR", T=smart, R=relay, L=logic)
    grid(tool + "network_memory_card", "aII/cPc", I=iron, P="blank_pattern")
    add(tool + "network_tool", "memory_card", smart)
    grid("ae2netanalyser:analyser", "W.W/ILI/MPM", W=wire, I=iron, P="semi_dark_monitor")

    # 线缆只改无色母线。密集束仍完整投入 4 根，避免破坏频道折算。
    cables = network + "cables/"
    add(cables + "glass_fluix", wire)
    add(cables + "covered_fluix", "minecraft:paper")
    add(cables + "dense_smart_from_smart", "cable_anchor", iron, "printed_calculation_processor", relay)
    add(cables + "smart_fluix", "printed_silicon")
    add(cables + "dense_covered_fluix", "cable_anchor", iron)
    add(cables + "dense_smart_fluix", "printed_calculation_processor", relay)
    for name, base in (("basiccard", contact), ("advancedcard", sealed)):
        grid(item + name, "aI./Pdb/aI.", P=base, I=iron)
    for name, extra in (
        ("fuzzy", "printed_logic_processor"), ("inverter", relay), ("distribution", smart),
        ("capacity", "printed_silicon"), ("crafting", "blank_pattern"), ("speed", charged),
        ("void", "sky_dust"), ("redstone", contact)
    ):
        add(item + "card" + name, extra)
    grid(item + "cardenergy", ".R./WaW/.b.", R=relay, W=wire)

    # 无线终端升级保留原输入终端；所有新无线机身共用接收器、缓存与绝缘外层。
    grid(network + "wireless_part", ".a./WcW/.R.", W=wire, R=relay)
    grid(network + "wireless_access_point", ".a./FbF/.S.", F=fiber, S=smart)
    grid(network + "wireless_booster", "abc/WIW", W=wire, I=contact)
    for key, trim in (
        (network + "wireless_terminal", "printed_silicon"),
        (network + "wireless_crafting_terminal", "printed_silicon"),
        ("ae2wtlib:pattern_access/wireless_pattern_access_terminal", "memory_card"),
        ("ae2wtlib:pattern_encoding/wireless_pattern_encoding_terminal", "printed_silicon"),
        ("appex:wireless_experience_access_terminal", "ender_dust"),
        (EX + "wireless_ex_pat", concurrent),
        (AD + "wireless_quantum_crafter_terminal", quantum),
    ):
        v = jar[key]
        top, mid, bottom = [p.strip() for p in v["pattern"]]
        grid(key, f".{top}./R{mid}R/.{bottom}X", R=resin, X=trim)
    add(network + "upgrade_wireless_crafting_terminal", "blank_pattern", "printed_silicon")
    add("ae2wtlib:pattern_encoding/upgrade_wireless_pattern_encoding_terminal", "blank_pattern", basic)
    grid("ae2wtlib:magnet_card", "abc/IeI/IRI", I=steel, R=coil)
    grid("ae2wtlib:quantum_bridge_card", "aRa/.b./aca", R=parallel)
    for action, part_name in (("block_picker", destroy), ("export", form), ("import", destroy)):
        grid("ae2importexportcard:" + action + "_card", "ERE/XPA/CRC", P=part_name)

    grid(tool + "matter_cannon", "aIb/cd./.M.", I=IE + "gunpart_barrel", M=relay)
    grid(tool + "network_color_applicator", "aW./Wc./.Rd", W=wire, R=relay)
    grid(tool + "misctools_charged_staff", "a../.W./..R", W=wire, R=relay)
    grid(tool + "misctools_entropy_manipulator", "ab./cR./.WI", W=wire, R=relay, I=iron)
    add(tool + "fluix_upgrade_smithing_template", fiber, "sky_dust")

    # 空间存储保留四分支递归，链路与锚点接入返航工艺。
    grid(block + "quantum_ring", "IbI/cde/SbS", I=steel, S=osmium)
    grid(block + "quantum_link", "aba/bPb/aba", P=parallel)
    grid(block + "spatial_io_pylon", "aSa/cdc/aSa", S=smart)
    grid(block + "spatial_io_port", "aMa/bcb/SeS", M=manifold, S=steel)
    grid(block + "spatial_anchor", "aaa/bcb/PeP", P=parallel)
    cells = network + "cells/"
    grid(cells + "spatial_components", "aba/bcb/FbF", F=bright)
    grid(cells + "spatial_components_0", "aba/bcb/SbS", S="spatial_pylon")
    grid(cells + "spatial_components_1", "aba/bcb/PbM", P=parallel, M=manifold)
    for grade, left, right in (("1k", contact, "printed_silicon"),
                               ("4k", "printed_logic_processor", fiber),
                               ("16k", sealed, "printed_engineering_processor")):
        base = "aba/bcb/LbR" if grade == "1k" else "aba/cdc/LcR"
        grid(cells + "item_storage_components_cell_" + grade + "_part", base, L=left, R=right)


    # 外壳配方也是整盘直做的唯一料表。中心始终读取 JAR 指定的裸件，保留直做条件。
    # 74 个随外壳同步的出口单列核算，不按容量当作新工艺。
    k_sizes = ("1k", "4k", "16k", "64k", "256k")
    m_sizes = ("1m", "4m", "16m", "64m", "256m")

    def shell(key, pattern, full, **parts):
        assert pattern[5] == "."
        grid(key, pattern, **parts)
        for direct in full:
            v = copy(direct)
            assert v["type"] == "minecraft:crafting_shaped"
            center = v["key"][v["pattern"][1][1]]
            v["pattern"] = [line.replace(" ", "X") for line in recipes[key]["pattern"]]
            v["key"] = dict(recipes[key]["key"], X=center)

    shell(cells + "item_cell_housing", "aba/R.R/ICI",
          [cells + "item_storage_cell_" + n for n in k_sizes] +
          [cells + "spatial_storage_cell_" + n + "_cubed" for n in ("2","16","128")] +
          [cells + "view_cell"], R=wire, I=iron, C=contact)
    shell(cells + "fluid_cell_housing", "aba/S.S/CPC",
          [cells + "fluid_storage_cell_" + n for n in k_sizes], S=seal, C=copper, P=pipe)
    shell(FL + "fe_housing", "GDG/W.W/ICI",
          [FL + n + "_fe_cell" for n in k_sizes + m_sizes], W=wire, C=coil)
    shell("ae2things:disk_housing", "aba/P.P/ded",
          ["ae2things:disk_drive_" + n for n in k_sizes], P=sealed)
    for medium_name, insert in (("item", board), ("fluid", manifold),
                                ("chemical", "appmek:chemical_cell_housing"),
                                ("experience", "appex:experience_cell_housing")):
        shell(MC + "cells/mega_" + medium_name + "_cell_housing", "aba/F.F/dId",
              [MC + "cells/standard/" + medium_name + "_storage_cell_" + n for n in m_sizes],
              F=EX + "entro_ingot", I=insert)
    things = "ae2_mega_things:"
    for medium_name, sizes, insert in (
        ("fluid", k_sizes, seal), ("chemical", k_sizes, osmium), ("item", m_sizes, accum),
        ("fluid", m_sizes, manifold), ("chemical", m_sizes, "mekanism:hdpe_sheet")
    ):
        prefix = "mega_" if sizes == m_sizes else ""
        shell(things + prefix + medium_name + "_disk_housing", "qrq/P.P/nmn",
              [things + medium_name + "_disk_drive_" + n for n in sizes], P=insert)

    # 经验、能量和化学品挂接各自的介质容器，不修改带内容的存储元件。
    ap = "appex:"
    grid(ap + "experience_cell_housing", "QRQ/P.P/OOO", P=pipe)
    grid(ap + "experience_acceptor_1", "ede/dad/ePe", P=pump)
    grid(ap + "experience_acceptor_2", "ded/eae/dPd", P=seal)
    grid(ap + "experience_converter", "IPI/ede/cSc", I=iron, P=pump, S=seal)
    add(ap + "network/parts/terminals_experience_access", cable, pipe)
    add(FL + "induction_card", "energy_level_emitter")
    add(FL + "insulating_resin", "certus_quartz_dust")
    grid(FL + "1k_core", "DCD/CPC/WCW", W=wire)
    for size, left, right in (
        ("4k", contact, "printed_silicon"), ("16k", relay, "fluix_covered_cable"),
        ("64k", coil, sealed), ("256k", IE + "coil_mv", board),
        ("1m", osmium, parallel), ("4m", "mekanism:alloy_infused", manifold),
        ("16m", accum, "mekanism:alloy_reinforced"), ("64m", isotope, concurrent),
        ("256m", quantum, IE + "coil_hv")
    ):
        grid(FL + size + "_core", "DPD/LGL/ALB", A=left, B=right)

    # 主站扩建。机器框架的第二种摆法改成天钢骨架，首件仍走旧厂钢板。
    grid(EX + "machine_frame", "ECE/SBS/ECE", S=steel, B=bright)
    grid(EX + "machine_frame_mirror", "EIE/CBC/EIE", I=MC + "sky_steel_ingot", B=insulator)
    grid(EX + "ingredient_buffer", "IKI/GPG/IKI", I=steel, P=pipe)
    grid(EX + "assembler_matrix_glass", "BFB/IQI/BTB", B=bright, T=smart)
    grid(EX + "assembler_matrix_wall", "BFB/IQI/SRS", S=steel, R=relay)
    grid(EX + "cobblestone_cell", "CLC/WXW/IFI", F="formation_plane")
    grid(EX + "water_cell", "CWC/WXW/IPI", P=pump)
    grid(EX + "void_cell", "CEC/KXK/IPI", P=destroy)
    grid(EX + "config_modifier", "BPB/.E./.M.", M="memory_card")
    grid(EX + "pattern_modifier", "GPG/.L./.C.", C="crafting_card")
    grid(EX + "tape", "FG./PIP/.GF", I=resin)
    for family, card in (("mod", "fuzzy_card"), ("tag", "capacity_card")):
        for bus in ("storage", "export"):
            top = "C" if family == "mod" else "L"
            grid(EX + family + "_" + bus + "_bus", f".{top}./RBR/.X.", X=card)
    for bus in ("storage", "export"):
        grid(EX + "precise_" + bus + "_bus", ".A./PBP/.M.", A=adv, M="memory_card")
    grid(EX + "threshold_export_bus", ".R./LCE/.S.", R=relay, S=smart)
    grid(EX + "threshold_level_emitter", "RER/.C./.B.", B="redstone_card")
    for name, extra in (
        ("ex_bus", motor), ("ex_bus_upgrade_alt", relay), ("ex_drive", "capacity_card"),
        ("ex_interface", buffer), ("ex_pattern_access_terminal", "memory_card"),
        ("ex_pattern_provider", "crafting_card"), ("wireless_hub", "wireless_booster")
    ):
        add(EX + (name if name.endswith("_alt") else name + "_upgrade"), extra)
    for name, parts in (
        ("active_formation_plane", (motor, "crafting_card")),
        ("smart_annihilation_plane", (gear, "fuzzy_card")),
        ("assembler_matrix_crafter", (parallel, "crafting_accelerator")),
        ("assembler_matrix_pattern", ("pattern_encoding_terminal", buffer)),
        ("assembler_matrix_speed", (IE + "coil_mv", "energy_card")),
        ("budding", ("sky_dust",)), ("caner", (pump, (seal, 2))),
        ("concurrent_press", (osmium,)), ("crystal_fixer", ("growth_accelerator", board)),
        ("ex_charger", (IE + "coil_mv", "energy_cell")), ("ex_drive", (buffer, trunk)),
        ("ex_export_bus", ("crafting_card", board)), ("ex_import_bus", ("fuzzy_card", gear)),
        ("ex_inscriber", (gear, board)), ("ex_interface", (buffer,)),
        ("ex_io_port", (trunk, "equal_distribution_card")),
        ("ex_molecular_assembler", (parallel, "crafting_accelerator")),
        ("ex_pattern_access_terminal", ("memory_card", adv)),
        ("ex_pattern_provider", (buffer, "crafting_card")),
        ("oversize_interface", (manifold, trunk)),
        ("wireless_connector", ((osmium, 2),)), ("wireless_hub", ("wireless_access_point",)),
        ("wireless_kit", ("network_tool",)), (EX + "vacuum_interface", ("annihilation_plane", pump)),
        ("fluix_transformation", (fiber,)), ("redstone_crystal", (contact,)),
    ):
        assemble(name, *parts)
    assemble("circuit_cutter", replace={1: (eng, 6), 7: IE + "sawblade"})
    # 熔岩合金的反应仓原版每 16 份金属出 64。按露天相同 1:2 收率，另投加工料。
    for alloy, part_id in (("steel", iron), ("bronze", copper), ("osmium", "#c:ingots/osmium")):
        v = copy(AD + "sky" + alloy)
        v["input_items"][1] = sized((part_id, 32))
        v["input_items"][0] = sized(("fluix_crystal", 16))
        v["input_items"][2] = sized(("smooth_sky_stone_block", 32))
        assemble("sky_" + alloy, ("sky_dust", 2), replace={0: (charged, 3)})
    v = copy(AD + "entroingot")
    v["input_items"][1] = sized(("#c:ingots/gold", 64))
    v["input_items"][2] = sized(("minecraft:lapis_lazuli", 24))
    assemble("entro_ingot_transformation", "ender_dust", replace={2: ("minecraft:lapis_lazuli", 2)})

    # MEGA 的聚合处理器可在晶体装配器之前压出，量子设备才需同位素矩阵。
    add(MC + "network/mega_interface", buffer, smart)
    add(MC + "network/mega_pattern_provider", "crafting_card", trunk)
    grid(MC + "network/cell_dock", "ICI/.#.", I=iron, C=relay)
    grid(MC + "network/portable_cell_workbench", ".W./BSB/.C.", B="energy_cell")
    grid(MC + "crafting/decompression_module", "IAI/C#E/ILI", I=MC + "sky_steel_ingot",
         L="crafting_card")
    grid(MC + "crafting/bulk_cell_component", "aba/cdc/ReR", R="capacity_card")
    grid(MC + "crafting/radioactive_cell_component", "aba/cdc/MeM", M=manifold)
    grid(MC + "cells/standard/bulk_item_cell", "aba/bcb/dPd", P=MC + "decompression_module")
    grid(MC + "cells/standard/radioactive_chemical_cell", "aba/RcR/ded", R="appmek:chemical_cell_housing")
    grid(MC + "crafting/mega_energy_cell", "aaa/CbC/aaa", C=IE + "capacitor_hv")
    add(MC + "crafting/compression_card", MC + "printed_accumulation_processor")
    add(MC + "crafting/greater_energy_card", energy, "energy_card")
    add(MC + "crafting/greater_energy_card_upgraded", energy, contact)

    # 条件配方只改当前 ExtendedAE 分支，各类直接升级与安装件保持相同关键投入。
    grid(AD + "reactionchamber", "EME/PVS/GBG", P=pump, S=seal)
    grid(AD + "advpartenc", "QRQ/PEP/QRQ", P="blank_pattern")
    grid(AD + "smalladvpatpro", "PR/EL/BC", B="blank_pattern", C="crafting_card")
    grid(AD + "smallappupgrade", "IR/EL/BC", B="blank_pattern", C="crafting_card")
    grid(AD + "eaeadvpatpro", "PR/EL/BC", B="blank_pattern", C="crafting_card")
    assemble(AD + "eaelargeappupgrade", buffer, "crafting_card")
    grid(AD + "import_export_bus", ".R./ILE/.S.", R=relay, S=smart)
    grid(AD + "stock_export_bus", ".R./CEL/.S.", R="level_emitter", S="crafting_card")
    grid(AD + "advanced_io_bus", "AQA/IQS/ATA", T=trunk)
    add(AD + "throughput_monitor", "level_emitter", smart)
    grid(AD + "throughput_monitor_configurator", "..S/.I./M..", M="memory_card")
    grid(AD + "quantumstructure", "QSQ/SFS/QSQ", F=frame)
    grid(AD + "eaequantumaccel", "ECE/CUC/PCE", P=parallel)
    grid(AD + "quantumcore", "SES/AUT/SPS", P=quantum)
    grid(AD + "quantumcrafter", "SAS/KUK/SPS", P="molecular_assembler")
    grid(AD + "quantum_storage_component", "PSP/CQC/ICP", I=isotope)
    grid(AD + "quantumstorage128", "ECE/CUC/BCB", B=MC + "mega_item_cell_housing")
    add(AD + "quantumstorage256", manifold, parallel)
    add(AD + "quantum_crafter_terminal", "pattern_encoding_terminal", trunk)
    assemble(AD + "eaequantumdataentangler", "quantum_link", "quantum_ring")
    assemble(AD + "eaequantummultithreader", parallel, MC + "mega_crafting_accelerator")
    for name, extra in (
        ("certuscharger", ("certus_quartz_dust", 4)), ("chargedredstone", (dust, 4)),
        ("quartzcrystal", ("extendedae:quartz_blend", 8)), ("entrocrystal", ("sky_dust", 8)),
        ("fluixcrystalfromdust", (fiber, 4)), ("damagedbudding", (glass, 4)),
        ("chippedbudding", ("sky_dust", 4)), ("flawedbudding", (bright, 4)),
        ("singularity", ("fluix_pearl", 2)), ("quantum_infusion", ("ender_dust", 2)),
    ):
        v = copy(AD + name)
        assert len(v["input_items"]) < 3
        v["input_items"].append(sized(extra))
    copy(AD + "shatteredsingularity")["input_items"][2] = sized(("fluix_pearl", 2))
    copy(AD + "quantum_alloy")["input_items"][0] = sized((MC + "sky_bronze_ingot", 4))

    grid(AD + "quantum_base_card", ".Q./QPQ/.QB", B=adv)
    for key, pattern, extra in (
        ("attack_speed", "SSS/QCQ/STS", "crafting_accelerator"),
        ("auto_feed", ".W./ACM/.ET", "export_bus"),
        ("auto_stock", ".W./BCB/.MT", AD + "stock_export_bus_part"),
        ("camo", ".G./FCF/NTN", "inverter_card"),
        ("evasion", "PSP/HCH/PTP", "spatial_cell_component_2"),
        ("flight", "PEP/FCF/PTX", "energy_cell"),
        ("flight_drift", ".R./QCQ/.LT", "memory_card"),
        ("hp_buffer", ".T./ICO/XE.", "capacity_card"),
        ("jump_height", ".C./.GT/BEB", "formation_plane"),
        ("lava_immunity", ".T./.C./QLX", "fluid_cell_housing"),
        ("luck", "AFA/NCN/ATA", "fuzzy_card"),
        ("magnet", "IIA/ICX/IIA", "annihilation_plane"),
        ("night_vision", ".B./GCG/.ST", bright),
        ("pick_craft", ".W./PCP/ABT", "crafting_card"),
        ("portable_workbench", ".W./PCP/ABX", "memory_card"),
        ("reach", "E.E/OCO/STS", "wireless_booster"),
        ("recharging", "SWS/QCQ/ETE", MC + "mega_energy_cell"),
        ("regeneration", ".A./RCM/.OT", "energy_card"),
        ("sprint_speed", "ARA/RCR/ATA", "energy_card"),
        ("step_assist", ".S./SCS/.ST", "level_emitter"),
        ("strength", ".N./FCQ/.DT", "energy_card"),
        ("swim_speed", ".B./HCH/.RT", "fluid_cell_housing"),
        ("walk_speed", ".R./ACA/.RT", "printed_calculation_processor"),
        ("water_breathing", ".E./PCP/.HT", seal),
    ):
        key = AD + key + "_card"
        grid(key, pattern, **{"X" if "X" in pattern else "T": extra})

    # 首飞前。由压印器提供印片，高速线省掉逐片封装和部分压接件。
    silicon, gold = "printed_silicon", "printed_logic_processor"
    diamond, quartz_chip = "printed_engineering_processor", "printed_calculation_processor"
    batch(logic, 3, (gold, 3), (silicon, 3), red, wire, fluid=125)
    batch(calc, 4, (quartz_chip, 4), (silicon, 4), (contact, 2), fiber)
    batch(eng, 4, (diamond, 4), (silicon, 4), (sealed, 2), pcb)
    batch(energy, 4, (FL + "printed_energy_processor", 4), (silicon, 4), (relay, 2), coil)
    batch(form, 6, (logic, 3), ("certus_quartz_crystal", 2), (dust, 2), (wire, 3), charged)
    batch(destroy, 6, (logic, 3), ("minecraft:quartz", 2), (dust, 2), (wire, 3), "ender_dust")
    batch("blank_pattern", 12, (glass, 8), (fiber, 6), (certus, 4), (iron, 8), (glow, 4), (contact, 3))
    batch(basic, 6, (calc, 2), (gold, 4), (iron, 6), (contact, 3), red)
    batch(adv, 6, (calc, 2), (diamond, 4), (steel, 4), (sealed, 2), pcb)
    batch("speed_card", 4, (adv, 4), (fluix, 2), (charged, 2), "fluix_covered_cable")
    batch("capacity_card", 4, (basic, 4), (silicon, 2), "quartz_block", fiber)
    batch("crafting_card", 4, (basic, 4), ("minecraft:crafting_table", 2), ("blank_pattern", 2), gold)
    batch("semi_dark_monitor", 12, (glass, 9), (bright, 2), (iron, 3), (contact, 2), (fiber, 4))
    batch("level_emitter", 4, (calc, 4), (relay, 2), (cable, 2), "minecraft:comparator", (red, 4))
    batch("wireless_booster", 8, (charged, 3), ("ender_dust", 3), (wire, 4), (contact, 2), (dust, 3))
    batch(cable, 32, (fiber, 6), (fluix, 12), (wire, 6), "fluix_block", fluid=500)
    batch("fluix_covered_cable", 16, (cable, 16), ("#minecraft:wool", 6), "immersivepetroleum:paraffin_wax")
    batch(smart, 16, ("fluix_covered_cable", 16), (silicon, 6), (glow, 6), FL + "redstone_crystal")
    batch(trunk, 4, (smart, 16), (iron, 2), (relay, 2), (quartz_chip, 2), "cable_anchor")
    batch(fiber, 18, (glass, 8), (quartz, 12), ("#c:glass_blocks/cheap", 12), insulator)
    batch(bright, 8, (glass, 8), (fiber, 8), ("minecraft:glowstone", 2), "certus_quartz_dust")
    batch("item_cell_housing", 6, (glass, 8), (wire, 6), (iron, 8), (contact, 3), (red, 4))
    batch("fluid_cell_housing", 4, (glass, 6), (seal, 4), (copper, 6), (pipe, 3), (red, 2))
    batch(FL + "fe_cell_housing", 4, (glass, 6), (wire, 4), (resin, 6), (coil, 3), charged)
    batch(small, 3, (logic, 3), (certus, 9), (contact, 2), (silicon, 2), FL + "redstone_crystal")
    batch(medium, 3, (small, 9), (calc, 2), (glass, 3), (gold, 2), (fiber, 2), pcb)
    batch(array, 3, (medium, 9), (calc, 2), (bright, 3), (sealed, 2), (diamond, 2), board, fluid=500)
    batch("energy_cell", 4, ("certus_quartz_crystal", 10), (wire, 4), (dust, 6), (glass, 4), (charged, 2))
    batch("interface", 2, (form, 2), (destroy, 2), (iron, 6), (glass, 3), relay, pcb)
    batch("pattern_provider", 2, (form, 2), (destroy, 2), (steel, 6), ("blank_pattern", 2),
          ("minecraft:crafting_table", 2), relay)
    batch("molecular_assembler", 2, (form, 2), (destroy, 2), (steel, 3), (motor, 3),
          ("minecraft:crafting_table", 2), (bright, 2))
    batch("import_bus", 4, (destroy, 4), (iron, 6), (motor, 2), ("minecraft:piston", 4), gear)
    batch("export_bus", 4, (form, 4), (iron, 6), (relay, 2), ("minecraft:piston", 4), pcb)
    batch("storage_bus", 2, ("interface", 2), (cable, 2), ("minecraft:piston", 3), relay, motor)
    batch("me_p2p_tunnel", 4, (eng, 4), (smart, 3), (sealed, 4), ("fluix_block", 2), "wireless_receiver")
    batch("growth_accelerator", 4, (iron, 6), (cable, 6), (glass, 6), ("fluix_block", 4),
          (relay, 4), "crystal_resonance_generator")
    batch(buffer, 3, (small, 6), (steel, 8), (glass, 4), (pipe, 2), seal)
    batch(machine, 3, (EX + "entro_ingot", 9), (steel, 4), (bright, 2), (copper, 4), frame)

    # 返航后。晶体装配器为整座量子桥、空间塔和散装仓库分批生产配件。
    def crystal(out, count, *parts):
        product = ingredient(out)["item"]
        key = NEW + "crystal/" + product.split(":")[1]
        assert len(parts) <= 8 and key not in recipes and key not in existing
        recipes[key] = {"type": EX + "crystal_assembler", "input_items": list(map(sized, parts)),
                        "output": {"id": product, "count": count}}
    crystal("spatial_pylon", 8, (smart, 12), (glass, 24), (dust, 12), (fluix, 8), osmium)
    crystal("spatial_cell_component_2", 4, ("fluix_pearl", 12), (eng, 4), (bright, 6), (glow, 6), concurrent)
    crystal("quantum_ring", 8, (steel, 12), (logic, 12), (eng, 8), (trunk, 8),
            ("energy_cell", 8), (osmium, 8), parallel)
    crystal("dense_energy_cell", 2, ("energy_cell", 12), (IE + "capacitor_lv", 3), calc, energy, osmium)
    crystal(EX + "assembler_matrix_wall", 8, (steel, 6), (relay, 3), (EX + "entro_ingot", 6),
            ("quartz_block", 4), (fluix, 6), ("minecraft:iron_bars", 6), frame)
    crystal(MC + "compression_card", 4, (adv, 4), ("matter_ball", 4),
            (MC + "printed_accumulation_processor", 3), concurrent)
    return recipes
