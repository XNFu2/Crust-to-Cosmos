"""Arc • 两间车间、布线、灵魂设备与返航扩建。

以现有工业控制、触片及 IE 板线为库存边界。手绕线圈 4 个，首对装配器和离心机
共吃 4 马达，用 2 线圈，余 2。两台本体和机芯沿用旧配方。首只电容手合，
合金炉内铁铜 + 石英粉做导电合金，再用红石及石英粉成红合金。石英粉可由
SAG 的 quartz 配方提供，机壳和基本电容均不吃机磨件。Energized Power 未安装。
扩建按 4 台高级电容库（advanced_capacitor_bank 直装）所需的 16 个双层电容核算，
只比较电容生产，库体其余用料相同。
逐件装配需 32 基本电容、32 充能合金、16 煤粉、32 绝缘材料，精密线改用
4 批，共 24 基本电容、24 充能合金、8 煤粉、8 绝缘材料和 1000 mB 树脂。
用 12 根红合金线备货。手工做 4 块二极管，其中两块装进数据选择器，
余 2 块二极管、8 根线。焊台用 4 片石底座、4 根线、4 根铜线做 4 块二极管，
再用 2 片石底座、2 根线和 1 个继电器做 2 块数据选择器，余 4 块二极管、6 根线。
另备绝缘材料和单色线。16 根束线手工需 6 批，耗 18 单色线、12 绝缘材料，余 2 根。
精密线用 12 单色线、2 绝缘材料、4 铜线、2 触片和 250 mB 酚醛树脂一次交付。
不依赖任务奖励。合金、板材不加回收配方，保留原机清除数据、组件转移与装填。
导管保留原芯线组件，More Red 束线只接收单色线，排除通用标签内的束线成品。
未实测动态标签、JEI 和机器槽顺序。基线取本地 JAR 及 route_scan.generated()。
"""
from copy import deepcopy

E = "enderio:"
V = "enderio_evolution:"
O = "oritech:"
T = "oritechthings:"
R = "morered:"
C = "crust_to_cosmos:"
IE = "immersiveengineering:"
MC = "minecraft:"


def ingredient(name):
    if isinstance(name, (dict, list)):
        return deepcopy(name)
    return {"tag": name[1:]} if name.startswith("#") else {"item": name}


def build(jar, existing):
    out = {}

    def put(key, value):
        if key in out or key in existing or (key not in jar and not key.startswith(C + "arc/")):
            raise ValueError(key)
        out[key] = value
        return value

    def original(key):
        return put(key, deepcopy(jar[key]))

    def layout(key, cells, **symbols):
        # 保留原序列化器、组件、条件和结果数。未指定的字母仍代表原配方的原料。
        row = original(key)
        row["pattern"] = cells.split("/")
        letters = dict.fromkeys(cells.replace("/", "").replace(" ", ""))
        if symbols.keys() - letters.keys() or "key" not in row:
            raise ValueError(key)
        row["key"] = {s: ingredient(symbols[s]) if s in symbols else row["key"][s] for s in letters}
        return row

    def machine(key, *parts):
        row = original(key)
        if len(parts) != len(row["ingredients"]):
            raise ValueError(key)
        row["ingredients"] = [ingredient(p) for p in parts]
        return row

    def smelt(key, *parts):
        row = original(key)
        if row["type"] != E + "alloy_smelting" or len(parts) > 3:
            raise ValueError(key)
        row["inputs"] = [ingredient(p) | {"count": 1} if isinstance(p, str)
                         else ingredient(p[0]) | {"count": p[1]} for p in parts]

    def assembly(name, result, amount, fluid, *parts):
        put(C + "arc/" + name, {
            "type": C + "precision_assembly", "blueprint": "components",
            "inputs": [{"basePredicate": ingredient(p), "count": n} for p, n in parts],
            "fluid_input": {"fluid": IE + fluid, "amount": 250},
            "outputs": [{"id": result, "count": amount}], "energy": 48000, "time": 160
        })

    steel, iron, copper = "#c:plates/steel", "#c:plates/iron", "#c:plates/copper"
    nickel, electrum, wire = "#c:ingots/nickel", "#c:ingots/electrum", "#c:wires/copper"
    quartz, carbon, plastic = "#c:dusts/quartz", "#c:carbon_fibre", "#c:plates/plastic"
    contact, relay = C + "pressed_contact", C + "electromechanical_relay"
    seal, board = C + "pressure_seal", C + "avionics_board"
    manifold, parallel = C + "cryogenic_manifold", C + "parallel_processor"
    drive, chip = IE + "component_steel", IE + "component_electronic"
    motor, coil, processor = O + "motor", O + "magnetic_coil", O + "processing_unit"
    support = O + "machine_frame_block"
    battery, cell = O + "basic_battery", O + "advanced_battery"
    item_pipe, fluid_pipe, cable = O + "item_pipe", O + "fluid_pipe", O + "energy_pipe"
    conduit, insulation = E + "conduit_binder", E + "industrial_insulation"
    capacitor, double = E + "basic_capacitor", E + "double_layer_capacitor"
    conductive, red = E + "conductive_alloy_ingot", E + "redstone_alloy_ingot"
    hot, dark = E + "energetic_alloy_ingot", E + "dark_steel_ingot"
    gear = "#c:gears/iron"
    diode, latch, mux = R + "diode", R + "latch", R + "multiplexer"
    line, bundle, timer = R + "red_alloy_wire", R + "bundled_network_cable", R + "pulse_gate"
    resin, acid = "phenolic_resin", "redstone_acid"

    # 车间共用备件。首台合金炉不吃导电合金和工业绝缘材料。
    layout(O + "crafting/magnet", "WNW/SPS/WNW", W=wire, N=nickel, S=steel, P=contact)
    machine(O + "assembler/magnet", steel, nickel, wire, conductive)
    layout(E + "basic_capacitor", " NG/WIW/GN ", W=wire, I=copper)
    alloy = E + "alloy_smelting/"
    smelt(alloy + "conductive_alloy_ingot", iron, copper, quartz)
    smelt(alloy + "redstone_alloy_ingot", conductive, "#c:dusts/redstone", quartz)
    smelt(alloy + "energetic_alloy_ingot", red, conductive, "#c:ingots/gold")
    smelt(alloy + "industrial_insulation", "#c:dusts/lapis", "#minecraft:wool", conduit)
    smelt(alloy + "vibrant_alloy_ingot", hot, O + "enderic_compound", "#c:dusts/glowstone")
    smelt(alloy + "end_steel_ingot", "#c:end_stones", dark, O + "adamant_ingot")
    smelt(alloy + "dark_steel_ingot", "#c:ingots/steel", "#c:dusts/coal", "#c:obsidians")
    smelt(E + "dark_steel_ingot_with_coal", "#c:ingots/steel", (MC + "coal", 2), "#c:obsidians")
    # 铸造器仍为双槽，初级红合金的前置导体不依赖红合金。
    machine(O + "foundry/alloy/compat/enderio/conductivealloy", wire, iron)
    machine(O + "foundry/alloy/compat/enderio/energeticalloy", electrum, red)
    layout(E + "conduit_binder_composite", "GCG/SPS/GCG", P=MC + "brick")
    layout(E + "energized_gear", "NIN/IGI/NIN", N=contact)
    layout(E + "dark_bimetal_gear", "NIN/IGI/NIN", N="#c:rods/steel")
    layout(E + "vibrant_gear", "NIN/IGI/NIN", N=O + "enderic_compound")
    layout(E + "double_layer_capacitor", "XIX/CDC/ I ", X=insulation)
    layout(E + "octadic_capacitor", "XIX/CGC/ I ", X=O + "reinforced_carbon_sheet",
           G="actuallyadditions:empowered_restonia_crystal")
    layout(E + "basic_capacitor_bank", "ICI/CRC/IPI", I=steel, P=relay)
    layout(E + "advanced_capacitor_bank", "PCA/CRC/ACA", P=processor, R=battery)
    layout(E + "advanced_capacitor_bank_upgrade", "EPE/BCB/EIE", P=processor, I=insulation)
    layout(E + "vibrant_capacitor_bank", "VOV/BCB/VAV", A=board)
    layout(E + "vibrant_capacitor_bank_upgrade", "AOA/OCO/ABA", B=board, A=O + "energite_ingot")
    assembly("laminated_capacitors", double, 4, resin, (capacitor, 6), (hot, 6),
             ("#c:dusts/coal", 2), (insulation, 2))
    assembly("insulation_roll", insulation, 8, resin, ("#minecraft:wool", 4), (conduit, 4),
             ("#c:dusts/lapis", 2), (carbon, 2))
    assembly("octadic_cells", E + "octadic_capacitor", 4, resin, (double, 6),
             (E + "vibrant_alloy_ingot", 6), (O + "reinforced_carbon_sheet", 4),
             ("actuallyadditions:empowered_restonia_crystal", 3), (contact, 2))

    # 单线板能直接接入 EIO 过滤器。焊台消耗已切好的线和基板，省去逐个做火把。
    layout(R + "red_alloy_wire", " W /###/ W ", W=wire)
    for color in ("white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue "
                  "brown green red black").split():
        # 保留原来的羊毛与染色标签交集。每对线芯共用一段绝缘材料。
        layout(R + color + "_network_cable", "wIw/ # /wIw", I=insulation)
    layout(R + "soldering_table", "sss/#b#/#X#", X=relay)
    layout(R + "redwire_post", " F /XRX", X=insulation)
    layout(R + "redwire_post_plate", " F /PRP/###", P=contact)
    layout(R + "redwire_post_relay_plate", " F /rRr/#L#", L=relay)
    layout(R + "redwire_spool", "rfs/fXf/sfr", X=coil)
    layout(R + "bundled_network_cable", " # /X#X/ # ", X=insulation,
           **{"#": "#morered:colored_network_cables"})
    layout(R + "bundled_cable_relay_plate", " b /bFb/#L#", L=relay)
    layout(R + "bundled_cable_spool", "rfs/fXf/sfr", X=insulation)
    original(R + "bundled_cable_post")["ingredients"].append(ingredient(insulation))
    for gate, pattern, component in [
        ("diode", "trt/#X#", line), ("not_gate", "rtr/#X#", line),
        ("pulse_gate", "rir/#X#", contact), ("latch", "#t#/rXr/#t#", relay),
        ("multiplexer", "#r#/rir/#X#", diode), ("and_2_gate", "#t#/trt/#X#", diode),
        ("and_gate", "#t#/trt/#tX", R + "and_2_gate"),
        ("nand_2_gate", "#r#/trt/#X#", R + "not_gate"),
        ("nand_gate", "#r#/trt/#tX", R + "nand_2_gate"),
        ("nor_gate", "#r#/rtr/#X#", R + "not_gate"),
        ("or_gate", "#t#/rtr/#X#", diode),
        ("xor_gate", "#r#/ttt/#X#", mux), ("xnor_gate", "#t#/ttt/#X#", mux),
    ]:
        extra = {"i": line} if gate == "pulse_gate" else {}
        layout(R + gate, pattern, X=component, **extra)
        row = original(R + gate + "_from_soldering")
        # 原焊台按结果选择配方。按各门电路的终端数量计价，复杂门交付两块。
        complex_gate = component.startswith(R) and component != line
        contact_part = {"diode": wire, "not_gate": MC + "redstone_torch",
                        "multiplexer": relay, "nor_gate": diode}.get(gate, component)
        traces = {"and_2_gate": 3, "or_gate": 4, "xnor_gate": 3,
                  "nor_gate": 5}.get(gate, 2 if complex_gate else 1)
        row["ingredients"] = [ingredient(R + "stone_plate") | {"count": 2 if complex_gate else 1},
                              ingredient(line) | {"count": traces},
                              ingredient(contact_part) | {"count": 1}]
        row["result"]["count"] = 2 if complex_gate else 1
    for part, subassembly in [
        ("redwire_post", contact), ("redwire_post_plate", R + "redwire_post"),
        ("redwire_post_relay_plate", relay), ("bundled_cable_post", insulation),
        ("bundled_cable_relay_plate", R + "bundled_cable_post"),
        ("hexidecrubrometer", mux),
        ("bitwise_diode", diode), ("bitwise_not_gate", R + "not_gate"),
        ("bitwise_or_gate", R + "or_gate"), ("bitwise_and_gate", R + "and_gate"),
        ("bitwise_xor_gate", R + "xor_gate"), ("bitwise_xnor_gate", R + "xnor_gate"),
    ]:
        inputs = original(R + part + "_from_soldering")["ingredients"]
        if len(inputs) == 4:
            inputs.remove(next(i for i in inputs if i.get("tag") == "c:dusts/redstone"))
        inputs.append(ingredient(subassembly) | {"count": 1})

    # 导管芯和升级对象由组件区分。外层两侧装入控制件，不动中行的 conduit_type。
    for name, part in [
        ("energy_conduit", wire), ("enhanced_energy_conduit", insulation),
        ("enhanced_energy_conduit_upgrade", contact), ("ender_energy_conduit", coil),
        ("ender_energy_conduit_upgrade", insulation), ("fluid_conduit", fluid_pipe),
        ("pressurized_fluid_conduit", seal), ("pressurized_fluid_conduit_upgrade", seal),
        ("ender_fluid", O + "enderic_compound"), ("ender_fluid_conduit_upgrade", seal),
        ("item_conduit", item_pipe), ("energetic_item_conduit", diode),
        ("energetic_item_conduit_upgrade", line), ("vibrant_item_conduit", mux),
        ("vibrant_item_conduit_upgrade", diode), ("redstone_conduit", line)
    ]:
        key = E + name
        center = jar[key]["pattern"][1]
        layout(key, "BXB/" + center + "/BXB", X=part)
    layout(E + "conduit_probe", "ARA/PCP/RIR", A=R + "redwire_post_plate", C=mux)
    layout(E + "yeta_wrench", "I I/ G / P ", I=copper, P=contact)
    layout(E + "basic_item_filter", " P /PHP/ D ", H="actuallyadditions:filter", D=diode)
    layout(E + "basic_fluid_filter", " P /PBP/ X ", B="actuallyadditions:filter", X=fluid_pipe)
    layout(E + "basic_soul_filter", " P /PSP/ X ", X=E + "soul_chain")
    layout(E + "advanced_item_filter", "RPR/PZP/RBR", B=E + "basic_item_filter", R=line)
    layout(E + "big_advanced_item_filter", " S /XFX/ S ", X=bundle)
    layout(E + "big_item_filter", "DPD/PSP/DBD", B=E + "basic_item_filter")
    layout(E + "limited_item_filter", "CFC/ L ", L=latch)
    layout(E + "redstone_filter_base", "RPR/PIP/RPR", R=line, I=R + "redwire_post_plate")["result"]["count"] = 2
    for name, part in [
        ("and", R + "and_gate"), ("or", R + "or_gate"), ("xor", R + "xor_gate"),
        ("toggle", latch), ("counting", timer), ("not", R + "not_gate"),
        ("sensor", mux), ("timer", timer),
    ]:
        layout(E + "redstone_" + name + "_filter", "XBY", X=part,
               Y={"toggle": MC + "lever", "sensor": MC + "comparator", "timer": MC + "clock",
                  "counting": latch}.get(name, line))

    layout(E + "fluid_tank", "IBI/BGB/IPI", I=iron, P=fluid_pipe)
    layout(E + "pressurized_fluid_tank", "IBI/BGB/IPI", P=seal)
    layout(E + "drain", "ICI/IVI/GBG", I=fluid_pipe, G=drive)
    layout(E + "niard", "BTB/PVP/IRI", I=seal)
    layout(E + "stirling_generator", "GFG/IVI/ODO", I=coil, D=drive)
    layout(E + "crafter", "SPS/ICI/GTG", P=processor, I=motor)
    layout(E + "impulse_hopper", "IHI/GCG/IRI", I=item_pipe, R=timer)
    layout(E + "vat", "SBS/ACA/MRM", A=fluid_pipe, M=seal, R=relay)
    layout(E + "vacuum_chest", "III/ICI/IPI", I=item_pipe, C=MC + "hopper")
    layout(E + "wired_charger", "CWC/IVI/CBC", I=insulation, W="actuallyadditions:advanced_coil", B=battery)
    layout(E + "wireless_charger", "CWC/IVI/CEC", I=coil, W=board, V=E + "wired_charger")
    layout(E + "wireless_charger_antenna", " S / S /CEC", C=coil)
    layout(E + "wireless_charger_antenna_advanced", " S / S /CEC", C=O + "flux_gate",
           E=E + "wireless_charger_antenna")
    layout(E + "travel_anchor", "IBI/BCB/IPI", I=dark, P=processor)
    layout(E + "electromagnet", "EVE/E E/C C", E=coil, C=hot)
    layout(E + "coordinate_selector", "IEI/ CI/  P", P=chip)
    layout(E + "block_detector", "SSS/RGR/STS", T=timer, R=line)
    original(E + "photovoltaic_composite")["ingredients"].append(ingredient(carbon))
    smelt(alloy + "photovoltaic_plate", (E + "photovoltaic_composite", 2), conductive)
    layout(E + "energetic_photovoltaic_module", "EFE/PPP/CDC", E=hot, D=insulation)
    layout(E + "pulsating_photovoltaic_module", "IFI/PDP/CSC", D=O + "enderic_compound")
    layout(E + "vibrant_photovoltaic_module", "IFI/PGP/CSC", G=O + "flux_gate")

    # 注魂基座沿用旧机壳。用六槽切片先做 Z 逻辑，再造绑定机，首台不吃任何印记。
    layout(E + "soul_chain", " N /QIQ/ N ", N=MC + "chain")
    layout(E + "ensouled_chassis", "CIC/IVI/CQC", V=E + "void_chassis")
    layout(E + "soul_vial", " S /Q Q/ X ", X=E + "soul_chain")
    layout(E + "void_vial", " S /QVQ/GXG", X=E + "soul_vial")
    layout(E + "slice_and_splice", "IHI/MCM/GBG", M=motor, B=processor)
    layout(E + "soul_binder", "IVI/GCG/IZI", I=O + "enderic_compound")
    layout(E + "soul_engine", "IGI/BCB/IZI", B=O + "small_tank_block")
    layout(E + "powered_spawner", "IBI/ACA/VZV", A=E + "soul_chain")
    layout(E + "farming_station", "EGE/SCS/DZD", S=O + "crop_filter_addon")
    layout(E + "xp_vacuum", "III/IRI/IPI", I=fluid_pipe, R=E + "void_vial", P=E + "vacuum_chest")
    layout(E + "experience_rod", "  S/VE /SV ", S=E + "soul_chain")
    layout(E + "xp_obelisk", " R / I /ICI", I=E + "pressurized_fluid_tank")
    layout(E + "attractor_obelisk", " M /EGE/ICI", I=E + "animal_token")
    layout(E + "aversion_obelisk", " H /EIE/ICI", I=E + "monster_token")
    layout(E + "relocator_obelisk", " P /XAX", X=E + "guardian_diode")
    layout(E + "inhibitor_obelisk", " M /EGE/ICI", G=E + "skeletal_contractor")
    layout(E + "weather_obelisk", " W /ESE/SCS", S=O + "enderic_lens")
    layout(E + "mind_killer", " Z /SES", S=E + "soul_chain")
    layout(E + "infinity_rod", " NG/NSN/GN ", S="#c:rods/steel")
    layout(E + "staff_of_levity", "  C/ R /RX ", X=E + "vibrant_crystal")
    layout(E + "staff_of_travelling", "  C/ I /IX ", I=E + "infinity_rod", X=E + "coordinate_selector")
    layout(E + "glider_wing", "  D/ DL/DLL", L=carbon)
    layout(E + "glider", " D /WDW", D=O + "reinforced_carbon_sheet")
    layout(E + "enchanter", " B /DLD/III", I=E + "dark_steel_bars", D=E + "pulsating_crystal")
    for name, entries in [
        ("z_logic_controller", {3: processor, 4: mux}),
        ("zombie_electrode", {3: diode, 5: contact}),
        ("ender_resonator", {3: O + "enderic_compound", 5: coil}),
        ("skeletal_contractor", {3: relay, 5: latch}),
        ("guardian_diode", {0: diode, 2: diode}),
    ]:
        row = original(E + "slicing/" + name)
        for slot, part in entries.items():
            row["inputs"][slot] = ingredient(part)
    original(V + "slicing/undying_totem_capacitor")["inputs"][3] = ingredient(E + "zombie_electrode")
    original(E + "soulbinding/enticing_crystal")["input"] = ingredient(E + "vibrant_crystal")

    # 银系电容不依赖魂头。强制保留前机居中或位于原槽，使用原 machine_upgrade。
    silver = V + "energetic_silver_ingot"
    crystal = V + "crystalline_alloy_ingot"
    vs = V + "alloy_smelter/"
    smelt(vs + "crude_steel_ingot", iron, E + "conduit_binder_composite", "#c:cobblestones")
    smelt(vs + "construction_alloy_ingot", conductive, V + "crude_steel_ingot", conduit)
    smelt(vs + "energetic_silver_ingot_from_silver", red, "#c:ingots/silver", MC + "glowstone_dust")
    smelt(vs + "vivid_alloy_ingot", silver, MC + "ender_pearl", O + "fluxite")
    smelt(vs + "crystalline_pink_slime_ingot_synthetic", O + "raw_biopolymer", crystal, "#c:dyes/pink")
    smelt(vs + "stellar_alloy_ingot", MC + "nether_star", V + "melodic_alloy_ingot", O + "duratium_ingot")
    caps = V + "capacitor/capacitor_"
    layout(caps + "grainy", " X / Y / Z ", Z=contact)
    layout(caps + "silver_lead_silver", " AB/ACA/BX ", X=wire)
    for name, part in [
        ("energetic_silver", insulation), ("vivid", O + "fluxite"), ("melodic", O + "reinforced_carbon_sheet"),
        ("stellar", parallel),
    ]:
        layout(caps + name, "XA /CBC/ AX", X=part)
    layout(caps + "crystalline", "XJ /DHD/ JX", X=O + "enderic_lens")
    machines = V + "machine/"
    layout(machines + "simple_machine_frame", "IBI/BCB/IXI", I=iron, X=relay)
    layout(machines + "simple_stirling_generator", "SFS/SMS/GPG", S=steel, P=drive)
    layout(machines + "reinforced_drain", " I /CDC/ B ", C=seal)
    # 旋律、恒星两档的九台机器由 evolution.py 统一禁用。
    for tier, heat, mill, vat in [
        ("basic", coil, motor, fluid_pipe),
        ("vivid_alloy", O + "energite_ingot", E + "energized_gear", seal),
        ("crystalline_alloy", O + "flux_gate", E + "vibrant_gear", O + "machine_fluid_addon"),
    ]:
        prefix = machines + tier
        layout(prefix + "_smelter" if tier != "basic" else machines + "basic_alloy_smelter",
               "XCP/CHC/MIM", X=heat)
        layout(prefix + "_sag_mill", "CCC/MHM/XIE", X=mill)
        layout(prefix + "_vat", "XEX/MCM/DHD", X=vat)
    for tier, part in [("basic", coil), ("crystalline", O + "flux_gate")]:
        layout(machines + tier + "_infinity_generator", "CFC/MHM/CXC", X=part)
    layout(machines + "crystalline_capacitor_bank", "ICI/PBP/XCX", X=cell)
    for name, part in [("batch", timer), ("stack", E + "basic_item_filter")]:
        layout(V + "upgrade/basic_" + name + "_upgrade", " A /BCB/ DX", X=part)
    for tier, timing, routing in [
        ("vivid", latch, item_pipe), ("crystalline", mux, O + "item_filter_block"),
    ]:
        for kind, part in [("batch", timing), ("stack", routing)]:
            layout(V + "upgrade/" + tier + "_" + kind + "_upgrade", " U /UBU/ CX", X=part)
    layout(V + "tool/ender_memory_card", " P /SES/ C ", C=processor)
    for name, part in [
        ("crude_energy", wire), ("speedy_item", item_pipe), ("gold_crude_energy", contact),
        ("construction_alloy_energy", insulation), ("energetic_silver_energy", coil),
        ("crystalline_energy", O + "fluxite"), ("crystalline_pink_slime_energy", O + "raw_biopolymer"),
        ("melodic_energy", cable), ("melodic_fluid", seal), ("melodic_item", diode),
        ("stellar_energy", O + "superconductor"), ("stellar_fluid", manifold), ("stellar_item", mux)
    ]:
        key = V + "conduit/" + name + "_conduit"
        layout(key, "BXB/" + jar[key]["pattern"][1] + "/BBB", X=part)
    layout(V + "conduit/energetic_silver_energy_conduit_from_diamond", "BXB/ICI/BXB", X=coil)

    # Oritech 初级管网与炼油塔；装配前可用手工电池、金属框架和板。
    craft = O + "crafting/"
    layout(craft + "frame", " s /cXc/ s ", X=drive)
    layout(craft + "plating", "eae/aca/eae", e=support, a=steel)
    machine(O + "assembler/plating", support, steel, copper, plastic)
    layout(craft + "metalbeams", "ici/iXi/ici", X=support, i=steel)
    layout(craft + "metalgirder", "ici/iXi/ici", X=O + "metal_beam_block", i=steel)
    layout(craft + "industrialglass", "eae/aca/eae", a=insulation)
    layout(craft + "energy", " W /###/ W ", W=insulation)
    layout(craft + "item", "iii/cXc/iii", X=gear, i=support)
    layout(craft + "transparentitem", "ppp/scs/ppp", p=support, c=gear)
    layout(craft + "fluidpipe", "iii/cXc/iii", X=IE + "fluid_pipe", i=copper)
    layout(O + "compat/enderio/crafting/fluidpipe", "iii/cXc/iii", X=IE + "fluid_pipe", i=copper)
    layout(craft + "pump", "fPf/fcf/sbs", P=fluid_pipe)
    layout(O + "compat/enderio/crafting/pump", "fPf/fcf/sbs", P=fluid_pipe)
    layout(craft + "stank", "pIp/scs/ppp", I=E + "fluid_tank", p=copper)
    layout(craft + "itemfilter", "fff/fcf/sbs", f=item_pipe, s=E + "basic_item_filter")
    layout(craft + "booster", "ppp/scs/pXp", X=timer)
    layout(craft + "wrench", " a / ba/X  ", X=contact, a=steel)
    layout(craft + "basicgen", "fWf/fcf/sbs", W=relay, f=iron, c=conductive)
    layout(craft + "biogen", "fWf/fcf/sbs", W=O + "small_tank_block")
    layout(craft + "lavagen", "fWf/fcf/sbs", W=E + "pressurized_fluid_tank")
    layout(craft + "steamgen", "fWf/fcf/sbs", W=motor, s=fluid_pipe)
    layout(craft + "fuelgen", "fWf/fcf/sbs", W=O + "refinery_module_block")
    layout(craft + "solar", "fWf/fcf/sbs", W=E + "photovoltaic_plate")
    layout(craft + "electricfurnace", "fWf/mcm/sbs", W=relay, f=steel)
    layout(craft + "electricfurnacealt", "fWf/mcm/sbs", W=processor, f=contact)
    layout(craft + "foundry", "fWf/fcf/sbs", W=IE + "component_steel", f=copper)
    layout(craft + "pulverizer", "fWf/fcf/sbs", W=gear, f=iron)
    layout(craft + "pulverizeralt", "fWf/fcf/sbs", W=E + "dark_bimetal_gear", f=iron)
    layout(craft + "cooler", "fWf/fcf/sbs", W=O + "small_tank_block", f=fluid_pipe)
    layout(craft + "refinerymodule", "fWf/fcf/sbs", W=fluid_pipe, f=copper)
    layout(craft + "refinerymodulealt", "fWf/fcf/sbs", W=fluid_pipe, f=insulation)
    layout(craft + "refinery", " t /rrr/oio", i=E + "pressurized_fluid_tank", o=drive)
    layout(craft + "claybeads", "bb /cfX/   ", X=E + "conduit_binder_composite")
    machine(O + "assembler/claybeads", MC + "clay_ball", E + "conduit_binder_composite", quartz, line)
    layout(craft + "manualresin", "bb /bfX/   ", X=O + "clay_catalyst_beads")
    layout(craft + "alloy/rawsilicon", "aa /bbX", X="#c:dusts/coal")
    layout(craft + "alloy/adamant", "aa /bbX", X="#c:dusts/obsidian")
    layout(craft + "crusher", "fWf/fcf/sbs", W=O + "pulverizer_block")
    layout(craft + "treefeller", "fWf/fcf/sbs", W=drive, f=steel)
    layout(craft + "fertilizer", "fWf/mcm/sbs", W=O + "pump_block", f=fluid_pipe)
    layout(craft + "placer", "fWf/mcm/sbs", W=MC + "dispenser", f=item_pipe)
    layout(craft + "destroyer", "fsf/mcm/bbb", m=E + "dark_bimetal_gear")
    layout(craft + "charger", "fsf/mcm/ibi", f=coil, c=battery, i=insulation)
    layout(craft + "chargeralt", "fsf/mcm/ibi", f=conductive, s=coil, b=battery, i=insulation)
    layout(craft + "smallstorage", "fsf/mcm/bbb", f=insulation, s=cable)
    layout(craft + "bigstorage", "fsf/mcm/bbb", f=O + "small_storage_block", m=insulation)
    layout(craft + "_pole", "c c/sis/bbb", s=cable, i=O + "metal_beam_block")
    layout(O + "motor/manualbattery", " s /wcw/wcw", s=capacitor, w=plastic)
    machine(O + "assembler/battery", plastic, electrum, capacitor, steel)
    machine(O + "assembler/batterybetter", plastic, O + "fluxite", double, steel)
    # 离心机只有一个物品入口，湿法用封好极片的电容或容器。容器中仍有两锭辐镍晶。
    machine(O + "centrifuge/fluid/batteryacid", "powah:capacitor_basic_large")
    machine(O + "centrifuge/fluid/advbatteryacid", O + "dubios_container")["results"][0]["count"] = 2
    layout(O + "motor/advbattery", " s /wcw/wcw", s=battery, w=insulation)
    layout(O + "motor/dubios", "isi/wcw/ece", s=seal, i=insulation, e=O + "energite_ingot")
    machine(O + "assembler/enderlens", O + "adamant_ingot", carbon, O + "enderic_compound", E + "pulsating_crystal")
    layout(craft + "laserarm", "fsf/mcm/bbb", c=coil)
    layout(craft + "designator", " a /aea/mss", m=E + "coordinate_selector", s=steel)
    layout(craft + "extender", "eae/aca/eae", a=O + "metal_girder_block")
    layout(craft + "droneport", "fsf/mcm/bbb", b=O + "metal_girder_block", m=O + "ion_thruster")
    layout(craft + "droneportalt", "fsf/mcm/bbb", b=O + "metal_girder_block", m=O + "ion_thruster")
    layout(craft + "basicjetpack", " t /rrr/oio", r=O + "metal_beam_block", t=seal, o=motor)
    layout(craft + "basicjetpackalt", " t /rrr/oio", r=O + "metal_beam_block", i=cell, o=O + "ion_thruster")
    layout(craft + "boostedelytra", "fff/fcf/sbs", f=carbon)
    layout(craft + "chainsaw", "aa /ae /mss", s=drive)
    layout(craft + "handdrill", " a /aea/mss", s=E + "dark_bimetal_gear")
    layout(craft + "portablelaser", "aa /ae /mss", a=O + "enderic_lens")
    layout(craft + "cage", "iii/ccc/iXi", X=E + "soul_chain")
    layout(craft + "spawner", "ppp/scs/pXp", X=E + "ensouled_chassis")
    layout(craft + "catalyst", "fff/mcm/sbs", m=E + "soul_chain")
    layout(craft + "catalyst_alt", "fff/mcm/sbs", m=E + "soul_chain")
    layout(craft + "enchanter", "fXf/fcf/sbs", X=E + "enchanter")
    layout(craft + "_hunter", "fff/fcf/sbs", f=dark)
    layout(craft + "augment/basic", "fff/fcf/sbs", c=processor)
    layout(craft + "augment/advanced", "fff/fcf/sbs", s=board)
    layout(craft + "augment/arcane", "fff/fcf/sbs", b=E + "ender_crystal")
    layout(craft + "augment/applicator", "fsf/mcm/bbb", c=O + "simple_augment_station")
    original(T + "frame_placer")["ingredients"].append(ingredient(item_pipe))
    original(T + "advanced_target_designator")["ingredients"].append(ingredient(O + "enderic_lens"))

    addon = craft + "addon/"
    layout(addon + "fluid", "fff/fcf/sbs", f=insulation, b=E + "basic_fluid_filter")
    layout(addon + "redstone", "fff/fcf/sbs", f=line, s=timer)
    layout(addon + "invproxy", "fff/fcf/sbs", f=item_pipe, s=E + "basic_item_filter")
    layout(addon + "burst", "fsf/mcm/bbb", f=timer, m=coil)
    layout(addon + "speed", "fff/fcf/sbs", c=motor)
    layout(addon + "eff", "fff/fcf/sbs", c=double)
    layout(addon + "acceptor", "fff/fcf/sbs", s=cable)
    layout(addon + "capacitor", "fff/fcf/sbs", c=battery)
    layout(addon + "capextender", "abX", X=cell)
    layout(addon + "processing", "fsf/mcm/bbb", s=board)
    layout(addon + "processingalt", "fsf/mcm/bbb", c=mux)
    layout(addon + "quarry", "fff/fcf/sbs", f=O + "metal_beam_block")
    layout(addon + "silktouch", "fff/fcf/sbs", s=O + "enderic_compound")
    layout(addon + "cropfilter", "fff/fcf/sbs", f=O + "raw_biopolymer")
    layout(addon + "steamboiler", "fff/fcf/sbs", c=E + "pressurized_fluid_tank")
    layout(addon + "steamboileralt", "fff/fcf/sbs", b=O + "small_tank_block")
    layout(addon + "ultimate", "fsf/mcm/bbb", b=parallel)
    layout(addon + "yield", "fff/fcf/sbs", s=O + "clay_catalyst_beads")

    # 反应堆和高阶装置。首航的控制器、马达、导向环、传感器由 beam.py 统一定价。
    layout(craft + "fuelport", " t /rrr/oio", o=E + "basic_item_filter")
    layout(craft + "absorberport", " t /rrr/oio", o=seal)
    layout(craft + "energyport", " t /rrr/oio", o=O + "energite_ingot", r=cable)
    layout(craft + "redstoneport", " t /rrr/oio", t=mux, o=timer)
    layout(craft + "reactorheatpipe", " o /oco/ o ", c=fluid_pipe)
    layout(craft + "reactorvent", " o /oco/ o ", o=O + "reactor_heat_pipe")
    layout(craft + "condenser", " t /fcf/fcf", t=O + "reactor_heat_pipe", f=O + "industrial_glass_block")
    layout(craft + "singlerod", " c / r / r ", c=O + "reinforced_carbon_sheet")
    layout(craft + "doublerod", " X /rcr/   ", X=O + "reactor_heat_pipe")
    layout(craft + "quadrod", " X /rcr/   ", X=O + "reactor_vent")
    layout(craft + "reflector", "eae/aca/eae", e=O + "industrial_glass_block")
    layout(craft + "particlecollector", "ppp/scs/pXp", X=O + "accelerator_sensor", c=E + "photovoltaic_plate")
    layout(craft + "shrinker", "ppp/scs/pXp", X=parallel)
    layout(craft + "unstablecontainer", "fsf/mcm/bbb", b=O + "dubios_container")
    layout(T + "accelerator_magnetic_field", "mcm/cec/mcm", c=O + "superconductor")
    machine(T + "assembler/addon_block_cross_dimensional", parallel, O + "heisenberg_compensator",
            O + "advanced_computing_engine", E + "ender_crystal")
    # 精密线集中做通用中间件。返航订单只给扩产优惠，手工和装配器仍可补足零星缺口。
    assembly("sealed_spindles", motor, 12, resin, (coil, 2), (conductive, 2),
             (steel, 3), ("justdirethings:ferricore_ingot", 2), (seal, 1))
    assembly("signal_harness", bundle, 16, resin, ("#morered:colored_network_cables", 12),
             (insulation, 2), (wire, 4), (contact, 2))
    assembly("cased_filters", O + "item_filter_block", 4, acid, ("actuallyadditions:filter", 4),
             (O + "machine_plating_block", 4), (diode, 3), (item_pipe, 12), (processor, 3))
    assembly("charger_leads", cable, 24, resin, (electrum, 9), (insulation, 6),
             (conductive, 2), (wire, 4))
    assembly("sealed_cells", cell, 6, acid, (battery, 4), (O + "energite_ingot", 8),
             (insulation, 12), (seal, 2), (double, 2))
    assembly("lunar_lenses", O + "enderic_lens", 6, resin, (C + "lunar_concentrate", 1),
             (O + "adamant_ingot", 4), (carbon, 4), (O + "enderic_compound", 4),
             (E + "pulsating_crystal", 3))
    assembly("parallel_gates", O + "flux_gate", 6, acid, (parallel, 1), ("#c:ingots/platinum", 6),
             (O + "fluxite", 8), (processor, 2), (contact, 4))
    assembly("cold_bus", O + "superconductor", 16, resin, (manifold, 1), (O + "flux_gate", 3),
             (electrum, 4), (O + "dubios_container", 3), (O + "energite_ingot", 4))
    return out
