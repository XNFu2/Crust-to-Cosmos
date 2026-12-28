"""乳胶、低压管网与曝光制板。以交给航天界面的首板和装配车间的整套订单核算。

IF 3.6.40 的 LatexProcessingUnitTile 每 750 mB 乳胶、500 mB 水直接出干橡胶，
不用旧版微型干橡胶。先用普通原木，做出压力室后可用树苗、黏液和干胶培植橡胶树。
工作台一板消耗 1 块已蚀刻基板、2 电容、2 晶体管、2 触片、2 铜线。一次压出三块
空板，电容/晶体管各一次出两件。控制器、平台、进出臂和激光头共要 7 块板。
单做七次需各 14 个电容和晶体管，改用溶解成型机三次加手工一次只需各 11 个，
蚀刻基板仍须 7 块，原料短缺可回用库存。激光头投产后可以直接切空板，省曝光。
首板没有石油、气动商店、AE 或航天件依赖。乳胶供给速度、曝光和实体抽取仅做
静态核对。IFEU 的龙蛋还可用反物质核合成，成本很高，不把需吃蛋的注入器或终极框架接入航天主线。
首批龙息靠幽匿透镜抽监守者、液态幽匿物质与瓶装龙息合成，先于龙之星和龙透镜。
热气动加工机合成表、压力室和溶解成型机均沿用本地 JAR 编码。本实例 ProbeJS 只有
source_jars，未读取 @special。按行业生成器离线校验，未测试客户端、实体抽取或界面。
"""
from copy import deepcopy

PN = "pneumaticcraft:"
IF = "industrialforegoing:"
EU = "ifeu:"
IE = "immersiveengineering:"
CT = "crust_to_cosmos:"
NEW = CT + "press/"


def ingredient(name):
    return {"tag": name[1:]} if name.startswith("#") else {"item": name}


def stack(name, count=1):
    return {"id": name, "count": count}


def build(jar, existing):
    recipes = {}

    def add(key, data):
        if key in recipes or key in existing or (key.startswith(NEW) and key in jar):
            raise ValueError("Duplicate recipe " + key)
        recipes[key] = data

    def edit(key):
        data = deepcopy(jar[key])
        add(key, data)
        return data

    def shape(key, pattern, **changes):
        """Retain result components, serializer, conditional enablement and untouched predicates."""
        row = edit(key)
        if pattern:
            row["pattern"] = pattern.split("/")
        old = row["key"]
        chars = set("".join(row["pattern"])) - {" "}
        if not changes.keys() <= chars:
            raise ValueError(key + " unused replacements " + str(changes.keys() - chars))
        row["key"] = {x: ingredient(changes[x]) if x in changes else old[x] for x in sorted(chars)}

    def loose(key, *extra):
        row = edit(key)
        row["ingredients"].extend(map(ingredient, extra))

    def pneumatic(name, pattern=None, **changes):
        shape(PN + name, pattern, **changes)

    def factory(name, pattern=None, **changes):
        shape(IF + name, pattern, **changes)

    def dissolve(name, *inputs):
        row = edit(IF + "dissolution_chamber/" + name)
        if len(inputs) > 8:
            raise ValueError(name)
        row["input"] = list(map(ingredient, inputs))

    def batch(name, fluid, mb, product, count, ticks, *inputs):
        if len(inputs) > 8:
            raise ValueError(name)
        add(NEW + name, {"type": IF + "dissolution_chamber",
                        "input": list(map(ingredient, inputs)),
                        "inputFluid": {"amount": mb, "fluid": fluid},
                        "output": stack(product, count), "processingTime": ticks})

    def press(name, bar, product, count, *inputs):
        data = {"type": PN + "pressure_chamber", "pressure": bar,
                "inputs": [dict(ingredient(item), count=n) for item, n in inputs],
                "results": [stack(product, count)]}
        original = PN + "pressure_chamber/" + name
        if original in jar:
            edit(original).update(data)
        else:
            add(NEW + name, data)

    def plant(name, item, fluid, mb, pressure, kelvin, **outputs):
        add(NEW + name, {"type": PN + "thermo_plant", "pressure": pressure,
                         "inputs": {"fluid": {"fluid": fluid, "amount": mb}, "item": ingredient(item)},
                         "temperature": {"min": kelvin}, "outputs": outputs})

    rubber, plastic = IF + "dryrubber", IF + "plastic"
    latex, pink = IF + "latex", IF + "pink_slime"
    seal = IF + "pink_slime_ingot"
    tube, reinforced, high = (PN + s for s in ("pressure_tube", "reinforced_pressure_tube", "advanced_pressure_tube"))
    iron, steel, copper, wire = "#c:plates/iron", "#c:plates/steel", "#c:plates/copper", "#c:wires/copper"
    relay, control, pad, sealed = (CT + s for s in ("electromechanical_relay", "industrial_control_unit",
                                                  "pressed_contact", "sealed_circuit"))
    motor, shaft, pipe, glass = (IE + s for s in ("component_iron", "component_steel", "fluid_pipe", "insulating_glass"))
    glass_pane, redstone = "minecraft:glass_pane", "minecraft:redstone"
    gear, cylinder, rotor = (PN + s for s in ("compressed_iron_gear", "pneumatic_cylinder", "turbine_rotor"))
    gauge, safety, valve = (PN + s for s in ("pressure_gauge", "safety_tube_module", "pressure_chamber_valve"))
    cap, transistor, pcb = (PN + s for s in ("capacitor", "transistor", "printed_circuit_board"))
    blank, etched = PN + "empty_pcb", PN + "unassembled_pcb"
    film, matrix, node = PN + "plastic", PN + "upgrade_matrix", PN + "network_node"
    lagging, sink, heatpipe = (PN + s for s in ("thermal_lagging", "heat_sink", "heat_pipe"))
    core, sensor, trigger = (PN + s for s in ("logistics_core", "universal_sensor", "redstone_module"))
    gear_gold, gear_diamond = "#c:gears/gold", "#c:gears/diamond"

    # First extraction cannot depend on a rubber seal or a compressed-iron component.
    factory("fluid_extractor", "IGI/TMT/APA", I=iron, T=pipe, A=motor)
    factory("latex_processing_unit", "IGI/BMB/TFT", I=iron, G=relay, T=pipe)
    factory("pitiful_generator", "pdp/gmg/CfC", C=wire, d=IE + "coil_lv")
    factory("water_condensator", "PBP/TMT/GHG", T=pipe, H=sink)
    factory("fluid_collector", "PTP/BMB/SVS", T=pipe, V=valve)
    factory("fluid_placer", "PBP/LML/STS", T=trigger, L=cylinder)
    factory("dissolution_chamber", "PCP/BMB/VDV", P=plastic, V=valve)
    factory("resourceful_furnace", "PBP/HMH/RXR", H=heatpipe, X=PN + "heat_frame")
    factory("machine_settings_copier", "PLP/MRM/PCP", M=PN + "memory_stick", C=pad)
    factory("meat_feeder", "pip/gtg/ v ", t=tube, v=valve)
    factory("straw", "PP / R / P ", R=rubber)
    # The pressure chamber gives fresh saplings; harvesting wood remains necessary.
    press("rubber_sapling", 1.5, EU + "rubber_sapling", 2,
          ("minecraft:oak_sapling", 2), (rubber, 1), ("minecraft:slime_ball", 2))
    batch("vulcanize", latex, 500, IF + "plastic", 3, 180, rubber, rubber, "minecraft:charcoal", "minecraft:clay_ball")

    # Low-pressure network. The first tube seals a full run with a single plastic sheet.
    pneumatic("pressure_tube", " T /IGI/ S ", T=pipe, S=plastic)
    pneumatic("pressure_gauge", " W /GIG/ P ", W=wire, P=glass_pane, G=copper)
    pneumatic("air_compressor", "IGI/M T/IFI", G=gauge, M=gear)
    pneumatic("manual_compressor", "RIR/ATA/GBG", A=iron, B=control)
    pneumatic("pressure_chamber_wall", "III/ISI/III", S=steel)
    pneumatic("pressure_chamber_glass", "ISI/IGI/ISI", S=iron, G=glass)
    pneumatic("pressure_chamber_valve", "III/GTG/III", G=gauge)
    loose(PN + "pressure_chamber_interface", relay, pipe)
    loose(PN + "pressure_chamber_valve_x1", copper)
    loose(PN + "pressure_chamber_valve_x4", gauge)
    loose(PN + "pressure_chamber_glass_x1", "minecraft:iron_bars")
    loose(PN + "pressure_chamber_glass_x4", iron)
    pneumatic("air_canister", " T /IRI/IGI", G=gauge)
    pneumatic("air_canister_array", "CTC/V V/CTC", T=tube, V=safety)
    pneumatic("manometer", " G /RCR", R=pad)
    pneumatic("pneumatic_wrench", "IDI/C G/ILI", G=gear)
    pneumatic("charging_station", " GT/PRP/SSS", G=gauge, R=relay)
    pneumatic("safety_tube_module", " G /LTL/ P ", P="minecraft:piston")
    pneumatic("regulator_tube_module", " G /STS/ R ", G=gauge, R=relay)
    pneumatic("pressure_gauge_module", " G /RTR/ C ", C=pad)
    pneumatic("air_grate_module", " B /BTB/ R ", R=PN + "turbine_blade")
    pneumatic("flow_detector_module", "B B/GTG/B B", G=pad)
    pneumatic("redstone_module", " R /TDT/ C ", C=relay)
    pneumatic("tube_junction", "IPI/PVP/IPI", V=valve)
    pneumatic("charging_module", " C /CPC/ V ", V=PN + "regulator_tube_module")
    pneumatic("thermostat_module", " M / H /RTR", R=trigger)
    pneumatic("vacuum_module", " G /TVT/ S ", G=gauge, S=safety)
    pneumatic("small_tank", "BIB/TGT/BIB", T=pipe)
    pneumatic("medium_tank", "PSP/ITI/VSV", V=valve)
    pneumatic("large_tank", "PMP/DTD/VMV", V=PN + "regulator_tube_module")
    pneumatic("huge_tank", "NTN/TRT/VTV", V=PN + "reinforced_pressure_chamber_valve")
    pneumatic("gas_lift", " V /TGT/SMS", V=valve, M=motor)
    pneumatic("drill_pipe", " T /ITI/ T ", I=steel)
    pneumatic("liquid_hopper", " T /VHV", V=valve)
    pneumatic("omnidirectional_hopper", "I I/ICI/ V ", V=PN + "tube_junction")
    pneumatic("thermal_lagging", "WGW/GIG/WGW", I=glass)
    pneumatic("heat_pipe", "WWW/BCB/WWW", C=copper)
    pneumatic("heat_sink", "BBB/IGI/ C ", C=copper)
    pneumatic("heat_frame", "IHI/IFI/IHI", H=heatpipe)
    pneumatic("vortex_tube", "ITI/GTG/HSH", H=heatpipe, S=sink)
    pneumatic("thermal_compressor", "IHI/PAP/ISI", H=heatpipe, S=sink)
    pneumatic("liquid_compressor", "PBP/LCL/HVH", H=heatpipe, V=valve)
    pneumatic("thermopneumatic_processing_plant", "SHS/TPT/SVS", H=heatpipe, V=valve)
    pneumatic("fluid_mixer", " T /WRW/TVT", V=valve)
    pneumatic("refinery", "SHS/RTR/SVS", H=heatpipe, V=valve)
    pneumatic("refinery_output", "SVS/GDG/SHS", V=valve, H=heatpipe)
    pneumatic("vacuum_pump", "GRG/TRT/SHS", H=heatpipe)
    pneumatic("vacuum_trap", "ITI/WEP/SVS", V=PN + "vacuum_module")
    pneumatic("stone_base", "S S/STS/ I ", I=iron)
    pneumatic("cannon_barrel", "I I/T T/IPI", T=pipe)
    pneumatic("pneumatic_cylinder", "PIP/TIT/PBP", T=tube, P=film)
    press("turbine_blade", 2, PN + "turbine_blade", 3, ("#c:ingots/gold", 1), (steel, 2), (copper, 1))
    pneumatic("turbine_rotor", " B /GIG/B B", G=gear)
    pneumatic("air_cannon", " B / ST/HCH", C=cylinder)
    pneumatic("pneumatic_door_base", " CI/IIT/IRI", R=trigger)
    pneumatic("pneumatic_door", "II/CC/II", C=steel)
    pneumatic("elevator_frame", "I I/G G/I I", G=iron)
    # The two stock diagonal patterns are mirror-equivalent. Give the larger one a distinct job.
    pneumatic("elevator_base_1", " C /PGP/ C ", G=gear)
    pneumatic("elevator_base_2", "CPC/GRG/CPC", G=gear, R=rotor)
    recipes[PN + "elevator_base_2"]["result"]["count"] = 2
    pneumatic("elevator_caller", "BPB/PRP/BCB", C=trigger)

    # A small plant can start with rubber and water. Biomass and LPG feed later runs.
    plant("rubber_melt", rubber, "minecraft:water", 250, 1.5, 373,
          fluid_output={"amount": 1000, "id": PN + "plastic"})
    plant("bio_resin", "minecraft:charcoal", IF + "biofuel", 150, 2.5, 423,
          fluid_output={"amount": 1000, "id": PN + "plastic"})
    plant("sludge_filter", "minecraft:charcoal", IF + "sludge", 500, 2, 373,
          fluid_output={"amount": 250, "id": "minecraft:water"}, item_output=stack("minecraft:clay_ball", 2))
    plant("sterilize", "minecraft:bone_meal", IF + "sewage", 500, 2, 373, item_output=stack(IF + "fertilizer", 2))
    batch("reclaim_board", PN + "plastic", 400, blank, 2, 180,
          PN + "failed_pcb", copper, wire, plastic, "minecraft:redstone_torch")
    plant("slime_binder", "minecraft:slime_ball", pink, 200, 2.5, 323, item_output=stack(pink))
    plant("paper_laminate", "minecraft:paper", PN + "plastic", 500, 2.5, 373, item_output=stack(film))
    plant("glue", rubber, PN + "vegetable_oil", 100, 2, 373, item_output=stack("minecraft:slime_ball", 3))
    plant("grease", PN + "glycerol", IF + "biofuel", 250, 3, 393,
          fluid_output={"amount": 250, "id": PN + "lubricant"})
    plant("malt", PN + "wheat_flour", PN + "yeast_culture", 100, 1, 303,
          fluid_output={"amount": 100, "id": PN + "ethanol"})
    plant("waste_to_carbon", "#c:dusts/wood", IF + "sludge", 250, 3, 573,
          item_output=stack("minecraft:charcoal"))
    pneumatic("kerosene_lamp", " I /GTG/IBI", T=tube)
    # A local mask/laser-program route does not assume a delivery drone can reach the base.
    press("pcb_mask", 2, PN + "pcb_blueprint", 1, ("minecraft:paper", 2), ("minecraft:blue_dye", 1),
          (wire, 2), (sealed, 1))
    press("empty_pcb", 2, blank, 3, (film, 1), (copper, 2), (plastic, 1), ("minecraft:redstone_torch", 2))
    press("transistor", 1.5, transistor, 2, (wire, 3), (redstone, 2), (film, 1), ("minecraft:quartz", 1))
    press("capacitor", 1.5, cap, 2, (wire, 2), (glass_pane, 2), (film, 1), (copper, 1))
    press("etching_acid", 2, PN + "etching_acid_bucket", 1,
          (PN + "plastic_bucket", 1), ("minecraft:fermented_spider_eye", 1), ("#c:gunpowders", 2), (redstone, 1))
    pneumatic("uv_light_box", "LLL/IBT/CGC", G=glass, C=pad)
    pneumatic("etching_tank", "OGO/WTW/SVS", V=valve)
    pneumatic("printed_circuit_board", "PTP/CUC/WTW", P=pad, W=wire)
    batch("board_pair", latex, 250, pcb, 2, 400, etched, etched, transistor, transistor, transistor, cap, cap, cap)
    batch("transistor_array", PN + "plastic", 1500, transistor, 6, 350,
          wire, wire, wire, wire, "minecraft:quartz", "minecraft:quartz", "minecraft:redstone_block", matrix)
    batch("foil_capacitors", PN + "plastic", 1500, cap, 6, 300,
          copper, copper, glass, glass, wire, wire, wire, matrix)
    batch("laminate", PN + "plastic", 1500, blank, 6, 320, copper, copper, copper, plastic, plastic,
          "minecraft:redstone_torch", "minecraft:redstone_torch", matrix)
    batch("blade_cast", PN + "lubricant", 250, PN + "turbine_blade", 6, 280,
          copper, shaft, steel, steel, "minecraft:gold_ingot", "minecraft:gold_ingot")
    batch("gaskets", latex, 1500, rubber, 3, 200, "minecraft:clay_ball", "minecraft:clay_ball", PN + "glycerol")
    batch("tube_cast", latex, 250, tube, 16, 200, PN + "ingot_iron_compressed", PN + "ingot_iron_compressed",
          PN + "ingot_iron_compressed", pipe, pipe, glass, plastic)
    batch("pressure_cast", PN + "plastic", 200, reinforced, 6, 180, tube, tube, tube, tube, tube, tube, rubber)
    # IE 回收按每只齿轮四锭计算。双件占满八槽，润滑油换取压机空闲。
    batch("drive_pair", PN + "lubricant", 150, gear, 2, 220, *([PN + "ingot_iron_compressed"] * 8))
    batch("gauges", latex, 100, gauge, 4, 160, copper, copper, wire, wire, glass, iron, pad, PN + "ingot_iron_compressed")
    batch("cylinder_cast", PN + "lubricant", 200, cylinder, 4, 260, PN + "cannon_barrel", PN + "cannon_barrel",
          reinforced, reinforced, film, film, shaft, PN + "ingot_iron_compressed")
    batch("matrix", latex, 250, matrix, 8, 200, "minecraft:lapis_lazuli", film, redstone, wire)
    press("solar_wafer", 3, PN + "solar_wafer", 2, (matrix, 2), (glass, 1), (transistor, 2),
          ("minecraft:amethyst_shard", 1))
    press("laser_program", 3, PN + "assembly_program_laser", 1, (pcb, 1), (matrix, 2),
          ("minecraft:red_stained_glass", 1), (transistor, 1))
    press("drill_program", 3, PN + "assembly_program_drill", 1, (pcb, 1), (matrix, 2),
          (PN + "drill_bit_iron", 1), (cap, 1))
    pneumatic("assembly_controller", " B /TBB/GRG", G=gear, R=control)
    pneumatic("assembly_platform", "C C/PVP/IBI", V=valve)
    pneumatic("assembly_laser", "DCC/ HC/IBI", H=sink)
    pneumatic("assembly_drill", "DCC/ GC/IBI", G=gear)
    pneumatic("assembly_io_unit_export", "HCC/ TC/IBI", T=trigger)
    pneumatic("assembly_io_unit_import", "HCC/ TC/IBI", T=trigger)
    pneumatic("reinforced_air_canister", "ITI/ICI/VSV", V=valve, S=safety)
    pneumatic("reinforced_air_canister_array", "CTC/G G/CTC", T=high, G=PN + "regulator_tube_module")
    loose(PN + "unassembled_reinforced_pressure_chamber_valve", shaft, gauge)
    loose(PN + "unassembled_netherite_drill_bit", seal, gear)
    pneumatic("advanced_air_compressor", "ISI/G T/ICI", S=sink, G=gear)
    pneumatic("advanced_liquid_compressor", "IHI/RTT/ICI", H=heatpipe, R=rotor)
    pneumatic("electrostatic_compressor", "BPB/WRW/BCB", W=IE + "coil_hv")
    pneumatic("solar_compressor", "WWW/PGP/TBT", G=rotor, B=PN + "advanced_air_compressor")
    pneumatic("flux_compressor", "GCP/FRT/HQP", H=IE + "coil_mv")
    pneumatic("pneumatic_dynamo", " T /GIG/WPW", I=rotor, W=IE + "coil_lv")
    pneumatic("jackhammer", "PBP/GTG/DCD", G=gear, T=reinforced)

    # Independent acquisition, handling, sorting and logic hardware.
    pneumatic("logistics_core", "BBB/PRP/BWB", P=pad, W=wire)
    pneumatic("logistics_module", " R /RCR/TGT", G=trigger)
    pneumatic("logistics_configurator", "IDI/C L/IGI", G=core)
    loose(PN + "classify_filter", "minecraft:comparator")
    loose(PN + "transfer_gadget", core, relay)
    pneumatic("tag_workbench", " B /RDR", R=core)
    pneumatic("reinforced_chest", "IGI/WCW/LOL", L=iron)
    pneumatic("smart_chest", "DPD/CHC/ L ", L=core)
    pneumatic("seismic_sensor", " T /GRG/PCP", P=pad)
    pneumatic("universal_sensor", " S /PRP/CTC", C=transistor, T=tube)
    pneumatic("gps_tool", " R /PGP/CDC", C=pad)
    pneumatic("amadron_tablet", "PMP/PGP/PCP", M=core)
    pneumatic("memory_stick", "DED/PSP/GCG", C=cap)
    pneumatic("network_node", "CEC/EXE/WPW", P=pcb, W=wire)
    pneumatic("network_io_port", "CEC/NXN/WRW", N=node, W=wire, R=trigger)
    pneumatic("network_data_storage", "CEC/NXN/EME", N=node, M=PN + "memory_stick")
    pneumatic("network_registry", "CEC/NXN/PLP", N=node, P=pad, L=core)
    pneumatic("network_api", "CEC/NXN/IBI", N=node, I=PN + "network_io_port", B=pcb)
    pneumatic("diagnostic_subroutine", "CEC/NXN/RGR", N=node, R=relay, G=gauge)
    pneumatic("remote", " I /TGT/NDT", N=node)
    pneumatic("module_expansion_card", "RPR/PCP/NTN", N=node, T=transistor, P=matrix)
    pneumatic("security_station", "DBD/TPT/GRG", R=PN + "network_registry")
    pneumatic("programmer", "RGR/TBT/PNP", N=node)
    pneumatic("programming_puzzle", "PPP/PCP/NMN", N=node, M=matrix)
    pneumatic("programmable_controller", "IRI/CDP/ANA", A=PN + "network_api")
    pneumatic("drone", " B /BPB/MBM", M=matrix)
    pneumatic("harvesting_drone", " R /RSR/HRH", H="minecraft:iron_hoe")
    pneumatic("collector_drone", " R /RSR/ L ", L=core)
    pneumatic("guard_drone", " R /RSR/ A ", A=sensor)
    pneumatic("logistics_drone", " B /BCB/ M ", M=PN + "logistics_module")
    pneumatic("aerial_interface", "WHW/ESE/ATA", A=PN + "network_api")
    pneumatic("spawner_core_shell", "EGE/GIG/EME", M=matrix)
    pneumatic("spawner_agitator", "III/IGI/IRI", R=trigger)
    pneumatic("spawner_extractor", "ITI/WAW/OPC", C=cylinder)
    pneumatic("pressurized_spawner", "ITI/TET/IRI", R=PN + "regulator_tube_module")
    shape("nep:pressure_chamber_controller", "TGT/EAE/BVB", B=pcb)
    shape("nep:amadron_controller", "LTL/EAE/NDN", N=PN + "network_registry")
    # Keep the nine-slot chamber layout. Platform + API consume the original two cylinders and PCBs.
    row = edit("nep:pressure_matrix")
    row["inputs"][3:5] = [{"count": 1, "item": PN + "assembly_platform"},
                          {"count": 1, "item": PN + "network_api"}]



    # Shared control parts are not tier ladders. Each upgrade takes parts of the mechanism it actuates.
    pneumatic("armor_upgrade", "LXL/SCS/LXL", S=steel)
    pneumatic("air_conditioning_upgrade", "LML/HPH/VIV", V=PN + "vortex_tube")
    pneumatic("block_tracker_upgrade", "LXL/PCP/LXL", P=PN + "gps_tool")
    pneumatic("coordinate_tracker_upgrade", "LXL/NCN/LXL", N=node)
    pneumatic("charging_upgrade", "LXL/VCV/LXL", V=valve)
    pneumatic("chunkloader_upgrade", "LCL/ECE/NRN", N=node, R=PN + "network_registry")
    pneumatic("dispenser_upgrade", "LXL/TCT/LXL", T=trigger)
    pneumatic("elytra_upgrade", "LXL/FCF/LXL", F=PN + "flow_detector_module")
    pneumatic("ender_visor_upgrade", "LXL/PCP/LXL", P=PN + "pressure_chamber_glass")
    pneumatic("entity_tracker_upgrade", "LXL/NCN/LSL", N=node, S=sensor)
    pneumatic("flippers_upgrade", "LXL/BCB/LXL", B=PN + "turbine_blade")
    pneumatic("gilded_upgrade", "LXL/PCP/LXL", P=pad)
    pneumatic("inventory_upgrade", "LXL/CXC/LHL", H=PN + "omnidirectional_hopper")
    pneumatic("item_life_upgrade", "LXL/GCG/LXL", G=PN + "glycerol")
    pneumatic("magnet_upgrade", "LXL/WCW/LXL", W=IE + "coil_lv")
    pneumatic("muffler_upgrade", "LXL/XCX/RHR", R=rubber, H=lagging)
    pneumatic("night_vision_upgrade", "LNL/GNG/TNT", T=transistor)
    pneumatic("radiation_shielding_upgrade", "LIL/IRI/PLP", P="#c:plates/lead")
    pneumatic("range_upgrade", "LXL/XCX/LSL", S=PN + "seismic_sensor")
    pneumatic("scuba_upgrade", "LTL/PRP/VSV", S=safety, V=high)
    pneumatic("search_upgrade", "LXL/NCN/LDL", N=node, D=PN + "network_data_storage")
    pneumatic("security_upgrade", "LXL/TCT/LXL", T=PN + "pressure_gauge_module")
    pneumatic("speed_upgrade", "LXL/BCB/LXL", B=PN + "turbine_blade")
    pneumatic("speed_upgrade_from_glycerol", "LXL/XCX/PRP", P=pad, R=rotor)
    pneumatic("standby_upgrade", "LXL/RCR/LXL", R=relay)
    pneumatic("stomp_upgrade", "LXL/PCP/LXL", P=cylinder)
    pneumatic("volume_upgrade", "LXL/XCX/LGL", G=gauge)
    pneumatic("vortex_cannon", "IDI/C T/ILI", T=PN + "air_grate_module")
    pneumatic("jumping_upgrade_1", "LCL/VTV/GPG", G=gear)
    pneumatic("jet_boots_upgrade_1", "LTL/VCV/RTR", R=rotor)
    pneumatic("camo_applicator", "IDI/C P/ILI", P=PN + "air_grate_module")
    pneumatic("pneumatic_boots", "CPC/RAR", R=cylinder)
    pneumatic("pneumatic_helmet", "CPC/CAC/ G ", G=PN + "manometer")
    pneumatic("pneumatic_leggings", "CPC/CAC/ITI", T=PN + "tube_junction")
    pneumatic("pneumatic_chestplate", "CPC/CAC/CSC", S=safety)
    pneumatic("bandage", " G /GCG/ R ", R=rubber)
    pneumatic("crop_support", "I I/P P", P=plastic)

    # Farms supply more than an arbitrary machine part. The sewers and plant gatherer
    # feed fertilizer, the reactor feeds lubricant and the slaughterhouse supplies binder.
    factory("plant_sower", "PBP/LML/GCG", C=cylinder)
    factory("plant_gatherer", "PHP/AMA/GRG", G=gear, R=relay)
    factory("plant_fertilizer", "PBP/LML/GVG", V=valve, L=PN + "air_grate_module")
    factory("bioreactor", "PDP/SMS/ARA", A=PN + "thermal_lagging", R=rotor)
    factory("biofuel_generator", "PDP/SMS/ARA", S=cylinder, R=IE + "generator")
    factory("sewer", "PEP/TMT/BGB", T=pipe)
    factory("sewage_composter", "PFP/DMD/BGB", D=gear, F=PN + "heat_frame")
    factory("sludge_refiner", "PBP/LML/GRG", L=heatpipe, R=PN + "fluid_mixer")
    factory("spores_recreator", "PSP/IMI/VTV", V=valve, T=PN + "thermostat_module")
    factory("hydroponic_bed", "PDP/SBS/VMV", S=PN + "crop_support", V=valve)
    factory("hydroponic_simulation_processor", "PCP/DRD/NGN", R=pcb, N=node)
    factory("simulated_hydroponic_bed", "PDP/SBS/GMG", S=PN + "crop_support", G=PN + "logistics_module")
    factory("animal_feeder", "PAP/CMC/DHD", H=PN + "omnidirectional_hopper")
    factory("animal_rancher", "PVP/SBS/GMG", V=valve, G=gear)
    factory("animal_baby_separator", "PAP/CMC/SGL", S=PN + "seismic_sensor", L=PN + "logistics_module")
    factory("marine_fisher", "pfp/bmb/grg", g=gear, r=PN + "vacuum_module")
    factory("mob_slaughter_factory", "PDP/SMS/ARA", A=cylinder, R=rotor)
    factory("mob_imprisonment_tool", " P /PGP/ S ", S=sealed)
    factory("mob_detector", "ptp/rcr/omo", t=sensor)
    factory("mob_crusher", "PSP/BMB/GRG", G=cylinder, R=IF + "mob_detector")
    factory("mob_duplicator", "PWP/CMC/ERE", C=PN + "spawner_core", R=pcb)
    factory("stasis_chamber", "sVs/gmg/ipi", V=PN + "vacuum_trap", p=IF + "mob_detector")
    factory("wither_builder", "PNP/WCW/SDS", D=IF + "block_placer")
    factory("material_stonework_factory", "pcp/gmf/aba", a=gear, f=PN + "heat_frame")
    factory("block_breaker", "PGP/IMD/SRS", S=cylinder, R=trigger)
    factory("block_placer", "PDP/DMD/PRP", D=PN + "omnidirectional_hopper", R=relay)
    factory("dye_mixer", "PDP/DMD/PRP", R=PN + "fluid_mixer", P=PN + "liquid_hopper")
    factory("conveyor", "ppp/iri/BBB", i=iron, B=IE + "conveyor_basic")
    factory("conveyor_blinking_upgrade", "IPI/IDI/ICI", I=film, D=IF + "item_transporter_type")
    factory("conveyor_bouncing_upgrade", "IPI/IDI/ICI", I=rubber, D=cylinder)
    factory("conveyor_detection_upgrade", "IPI/IDI/TCT", T=trigger, I=pad)
    factory("conveyor_dropping_upgrade", "IPI/IDI/LCL", L=core, I=iron)
    factory("conveyor_extraction_upgrade", "IPI/IDI/GCG", G=gear, D=PN + "omnidirectional_hopper")
    factory("conveyor_insertion_upgrade", "IPI/IDI/TCT", T=tube, D=PN + "logistics_module")
    factory("conveyor_splitting_upgrade", "IPI/IDI/RCR", D=IE + "sorter", R=relay)
    factory("fluid_transporter_type", "IPI/GMG/ICI", I=pipe, C=PN + "liquid_hopper")
    factory("item_transporter_type", "IPI/GMG/ICI", I=core, C=PN + "omnidirectional_hopper")
    factory("world_transporter_type", "IPI/GMG/ICI", I=node, C=PN + "gps_tool")
    factory("laser_drill", "pfp/bmb/grg", p=PN + "solar_cell", b=cylinder, r=pcb)
    factory("infinity_backpack", "CDC/BPB/GTG", T=IF + "item_transporter_type")
    factory("infinity_charger", "pBp/rcr/omo", B=pcb, r=IE + "coil_hv")
    factory("enchantment_factory", "PBP/DMD/OCO", C=pcb)
    factory("enchantment_applicator", "PLP/BMB/GBG", L=PN + "logistics_module", G=cylinder)
    factory("enchantment_extractor", "PSP/BMB/DGD", S=PN + "vacuum_module", G=rotor)
    factory("enchantment_sorter", "PSP/BME/PGP", S=PN + "classify_filter", G=IE + "sorter")
    factory("potion_brewer", "PSP/BMB/GTG", T=PN + "thermostat_module", B=PN + "liquid_hopper")
    simple, advanced, supreme = ("#industrialforegoing:machine_frame/" + i for i in ("simple", "advanced", "supreme"))
    pity = "#industrialforegoing:machine_frame/pity"
    netherite, star = "minecraft:netherite_ingot", "minecraft:nether_star"
    dissolve("simple_machine_frame", plastic, pity, tube, "minecraft:nether_brick", "minecraft:nether_brick",
             steel, gear_gold, relay)
    dissolve("advanced_machine_frame", pcb, simple, seal, "minecraft:netherite_scrap", "minecraft:netherite_scrap",
             steel, gear_diamond, cylinder)
    dissolve("supreme_machine_frame", high, advanced, seal, netherite, netherite, pcb, gear_diamond, "minecraft:diamond")
    dissolve("pink_slime_ball", glass_pane, rubber)
    dissolve("pink_slime_ingot", iron, steel, "minecraft:gold_ingot", "minecraft:gold_ingot", film)
    dissolve("mechanical_dirt", "minecraft:dirt", "minecraft:rotten_flesh", IF + "fertilizer", pity, valve)
    dissolve("mycelial_reactor", pcb, supreme, high, netherite, netherite, gear_diamond, star, PN + "network_registry")
    # Keep all major costs, non-stackable components and the range/charge data on infinity equipment.
    for tool, part, drive in [
        ("infinity_drill", PN + "drill_bit_diamond", PN + "jackhammer"),
        ("infinity_hammer", cylinder, shaft),
        ("infinity_launcher", PN + "air_cannon", sensor),
        ("infinity_saw", rotor, gear),
        ("infinity_trident", PN + "flow_detector_module", high),
    ]:
        row = edit(IF + "dissolution_chamber/" + tool)
        row["input"][-2:] = [ingredient(part), ingredient(drive)]

    # The first upgrade uses ordinary hardware. Its successor consumes that upgrade,
    # plus a more specialized controller. Higher extension tiers retain their original fluid.
    for name, basic, advanced_part, action, upgrades in [
        ("efficiency", cap, PN + "thermostat_module", "minecraft:blaze_rod",
         [sink, PN + "vortex_tube", PN + "air_conditioning_upgrade", PN + "thermal_compressor"]),
        ("speed", PN + "turbine_blade", rotor, "minecraft:sugar",
         [gear, PN + "flow_detector_module", PN + "speed_upgrade", PN + "advanced_liquid_compressor"]),
        ("processing", transistor, pcb, "minecraft:crafting_table",
         [core, PN + "network_node", PN + "network_api", PN + "programmable_controller"])
    ]:
        prefix = name + "_addon_tier_"
        support = "minecraft:furnace" if name == "processing" else action
        dissolve(prefix + "1", basic, relay, glass_pane, plastic, gear_gold, gear_gold, support, action)
        dissolve(prefix + "2", IF + prefix + "1", advanced_part, glass, seal, gear_diamond, gear_diamond, support, action)
        for tier, part in enumerate(upgrades, start=3):
            row = edit(IF + "dissolution_chamber/" + name + "_addon_" + str(tier))
            previous = IF + prefix + "2" if tier == 3 else EU + name + "_addon_" + str(tier - 1)
            row["input"][:4] = list(map(ingredient, [previous, part, PN + "module_expansion_card", seal]))

    # IFEU fluid work and late-game tools. Preserve both legal lens acquisition paths.
    shape(EU + "precision_crafting_table", "PAP/BCB/GMG", P=pad, G=gear, M=pcb)
    shape(EU + "infuser", "AVA/BDB/ATA", V=valve, T=PN + "thermopneumatic_processing_plant")
    shape(EU + "arcane_dragon_egg_forging", "ABA/VDV/AHA", V=high, H=PN + "heat_frame")
    shape(EU + "configuration_tool", "ABA/CDC/MEM", M=PN + "memory_stick")
    shape(EU + "wrench", " AB/ CA/G  ", G=gear)
    shape(EU + "fermenter", "PDP/SMS/ARA", P=PN + "thermostat_module", M=simple)
    shape(EU + "saucepan", "PDP/SMS/ARA", P=heatpipe, A=PN + "thermal_lagging")
    shape(EU + "platform_builder", "ABA/CDC/EFG", A=PN + "gps_area_tool")
    shape(EU + "dragon_generator", "ACA/DFE/GBG", A=high, B=PN + "advanced_liquid_compressor")
    shape(EU + "dragon_star_generator", "ACA/DFE/GBG", A=PN + "network_registry", B=EU + "dragon_generator")
    shape(EU + "rule_controller", "ABA/CDC/APA", P=PN + "programmable_controller")
    shape(EU + "time_controller", "ABA/CDC/ATA", T=PN + "standby_upgrade")
    shape(EU + "weather_controller", "ABA/CDC/ASA", S=PN + "electrostatic_compressor")
    dissolve("fluid_crafting_table", glass, advanced, glass, valve, valve, pipe, gear_diamond, pcb)
    dissolve("ultimate_machine_frame", high, supreme, PN + "network_registry", EU + "dragon_star_block",
             EU + "dragon_star_block", "minecraft:dragon_egg", "#c:gears/sculk", "minecraft:dragon_egg")
    dissolve("empty_nether_star", netherite, seal, netherite, film, film, netherite, matrix, netherite)
    dissolve("rough_dragon_star", EU + "empty_nether_star", "minecraft:wither_skeleton_skull",
             EU + "empty_nether_star", "#c:rods/blaze", PN + "solar_cell", "minecraft:diamond_block",
             "#c:rods/blaze", "minecraft:diamond_block")
    dissolve("nether_star", EU + "rough_dragon_star", "minecraft:soul_sand", PN + "solar_wafer")
    dissolve("silk_addon", matrix, pcb, glass, glass, "#c:gears/sculk", "#c:gears/sculk",
             "minecraft:diamond_pickaxe", "minecraft:book")
    for lens, focus in [("dragon", PN + "solar_cell"), ("sculk", sensor)]:
        loose(EU + "laser_lens_" + lens, focus)
        row = edit(IF + "dissolution_chamber/laser_lens_" + lens)
        row["input"][:2] = [ingredient(focus), ingredient(glass)]
    return recipes
