"""Mek 部件、流体、能源与现场工具。运行 python -B tools/industry_build.py atom chemistry。

按 EXPERT_PACK_PROGRESSION 第六节倒查。地面耐压密封件、IE 管阀、绝缘玻璃和
电子元件视作外购。先做原子锻造器与基础电路，灌注合金、富集仓均不吃电解核心。
富集红石与灌注合金供能量板，电解、气液转换和加压反应后再制高密度聚乙烯。用原版合金
右键升级管线及安装器升级容器依然可行，所以新工艺放在基础管、基础罐及受益设备。
直接升级、MekMM 拼罐均保留 mek_data、原容器数量、档位合金和条件。多功能工具
按 PaxelRecipe 保留三件耐久工具，新附件均无耐久。灌注、富集与加压反应见 chemistry。
防化服、裂变端口与外壳、黄饼、氢氟酸、塑料球压片、制球、复制、废料和 SPS 沿用主线。

按 EXPERT_PACK_RESEARCH 的扩产方法，从已备部件核算三笔订单。首台压机需精英
电路和 CNC 冲压机，不吃以下三种产品。首批可手工，后续再压制，机时另计。
1. 基础能量立方、两座充能台和一台回旋式气液转换机耗 2+2+1=5 能量板。单做 15 金板、
10 灌注合金、10 富集红石、10 琥珀金线。压机两批 18 金板、10 灌注合金、
4 富集红石，余 1 能量板。已有 2 块时只压一批，金用量不减。
2. 两台化学灌注器和四个涡轮排气口用 4+2=6 个分压元件。单做 12 管、
18 铁栏杆、6 合金、6 密封件、12 钢锭。压机两批用 12 管、12 钢板、6 合金。
3. 首台电解分离器中电解核心吃 5 合金，分离器另用 2 合金和 2 个分压元件。
合计 9 合金。分离器与燃气发电机各做一枚核心共用 10 合金、4 锇粉、2 镍板、2 富集金。
扩建时压两枚核心用 8 合金、3 锇粉、2 富集金，另算机时和其余机身。

仅静态核对原包 JAR、标签、替代工艺及拆解，未验证运行时登记或机器接受输入。
"""
from copy import deepcopy


def build(jar, existing):
    rows = {}
    ie = 'immersiveengineering:'
    mk = 'mekanism:'
    gen = 'mekanismgenerators:'
    mm = 'mekmm:'
    ls = 'mekanism_lasers:'
    ctc = 'crust_to_cosmos:'

    def ingredient(name):
        if name.startswith('#'):
            return {'tag': name[1:]}
        return {'item': name if ':' in name else mk + name}

    def put(key, data):
        if key in existing or key in rows:
            raise ValueError('duplicate recipe ' + key)
        rows[key] = data

    def fit(name, pattern, *parts):
        """保留原符号及条件、组件、序列化器和原产量。数字 1…9 对应新增部件。"""
        key = name if ':' in name else mk + name
        data = deepcopy(jar[key])
        inputs = data['key']
        data['pattern'] = pattern.split('/')
        symbols = set(pattern) - set('/ ')
        additions = {str(i): ingredient(s) for i, s in enumerate(parts, 1)}
        if not additions or additions.keys() - symbols or symbols - inputs.keys() - additions.keys():
            raise ValueError((name, pattern, inputs.keys(), parts))
        data['key'] = {ch: value for ch, value in inputs.items() if ch in symbols} | additions
        put(key, data)

    def add(name, *parts):
        key = name if ':' in name else mk + name
        row = deepcopy(jar[key])
        row['ingredients'] += [ingredient(p) for p in parts]
        put(key, row)

    seal = ctc + 'pressure_seal'
    relay = ctc + 'electromechanical_relay'
    trace = ctc + 'pressed_contact'
    board = ctc + 'avionics_board'
    manifold = ctc + 'cryogenic_manifold'
    engine = ctc + 'parallel_processor'
    matrix = ctc + 'isotope_matrix'
    plate = '#c:plates/steel'
    lead = '#c:plates/lead'
    gold = '#c:plates/gold'
    cu = '#c:plates/copper'
    alu = '#c:plates/aluminum'
    bar = ie + 'stick_steel'
    shaft = ie + 'stick_iron'
    cloth = ie + 'hemp_fabric'
    tube = ie + 'electron_tube'
    screen = ie + 'insulating_glass'
    pipe = ie + 'fluid_pipe'
    valve = ie + 'pipe_valve'
    spring = ie + 'wire_steel'
    wire = ie + 'wire_electrum'
    copper = ie + 'wire_copper'
    insulated = ie + 'wirecoil_copper_ins'
    steel = ie + 'component_steel'
    iron = ie + 'component_iron'
    logic = ie + 'component_electronic'
    motor = 'oritech:motor'
    plastic = ie + 'plate_duroplast'
    hydraulic = 'basic_mechanical_pipe'
    air = 'basic_pressurized_tube'
    thermal = 'basic_thermodynamic_conductor'
    belt = 'basic_logistical_transporter'
    tablet = 'energy_tablet'
    enriched = 'enriched_redstone'
    optics = 'enriched_diamond'
    rod = 'hdpe_rod'
    sheet = 'hdpe_sheet'
    insert = 'configuration_card'
    pad = 'module_base'
    basic = 'basic_control_circuit'

    # 可在月面返航前预制。储罐、换热与管道先做壳体，阀门、电控、注液分别装。
    fit('gauge_dropper', ' 1 /GOG/G2G', seal, pipe)
    fit('dynamic_tank', ' 1 /SBS/ 2 ', seal, pipe)
    fit('dynamic_valve', '1#1/#C#/ 2 ', valve, hydraulic)
    fit('fluid_tank/basic', 'A1A/I I/A2A', seal, pipe)
    fit('boiler_casing', ' S /1I1/ 2 ', pipe, plate)
    fit('boiler_valve', '1#1/#C#/ 2 ', thermal, valve)
    fit('thermal_evaporation/block', ' S /1I1/ 2 ', thermal, seal)
    fit('thermal_evaporation/controller', 'CGC/#B#/1#2', board, valve)
    fit('thermal_evaporation/valve', ' 1 /#C#/#2#', hydraulic, valve)
    fit('structural_glass', ' 1 /SGS/ 2 ', seal, screen)
    fit('transmitter/pressurized_tube/basic', '1#1/S2S', pipe, seal)
    fit('transmitter/thermodynamic_conductor/basic', '1#1/S2S', cu, shaft)
    fit('transmitter/logistical_transporter/basic', '1#1/S2S', shaft, relay)
    fit('transmitter/diversion_transporter', '1R1/S#S/R2R', belt, relay)
    fit('transmitter/restrictive_transporter', ' 1 /S#S/ 2 ', belt, spring)
    fit('configurator', '1II/ A2/ S ', iron, insulated)
    fit('dosimeter', ' 1 /IRI/ 2 ', tube, trace)
    fit('geiger_counter', ' 1 /ICI/ 2 ', tube, logic)
    fit('industrial_alarm', 'I1I/C#C/I2I', tube, relay)
    fit('radioactive_waste_barrel', 'SIS/I1I/I2I', seal, lead)
    fit('cardboard_box', '##/##/11', ie + 'hemp_fiber')
    fit('canteen', ' 1 /I#I/ 2 ', seal, plastic)
    add('dye_base', 'minecraft:bone_meal')
    fit('mekanismadditions:obsidian_tnt', 'O1O/TTT/O2O', relay, plate)
    fit('mekanismadditions:walkie_talkie', ' 1O/SCS/ 2 ', copper, tablet)

    # 复用地面自动化件。富集仓是后续原料源，不要求任何富集物或含电板的马达。
    fit('enrichment_chamber', '1C1/IXI/2C3', iron, bar, motor)
    fit('crusher', '1C1/BXB/2C3', steel, bar, motor)
    fit('precision_sawmill', '1C1/AXA/I2I', spring, motor)
    fit('energized_smelter', '1C1/GXG/2C2', thermal, copper)
    fit('combiner', 'ACA/_X_/1C2', steel, motor)
    fit('fuelwood_heater', '1C1/#X#/S2S', thermal, valve)
    fit('energy_tablet', '121/A2A/323', enriched, gold, wire)
    fit('chargepad', '#1#/SES/ 2 ', trace, insulated)
    fit('network_reader', ' G /AEA/ 1 ', tube)
    fit('configuration_card', ' 1 /ACA/ 2 ', plastic, logic)
    fit('dictionary', '1C/2#', tube, trace)
    fit('oredictionificator', '1G1/CPC/S#2', logic, insert)
    fit('logistical_sorter', '1#1/ICI/2I2', belt, relay)
    fit('personal_barrel', '1G1/PCP/S2S', spring, relay)
    fit('personal_chest', '1G1/PCP/S2S', plate, relay)
    fit('security_desk', '1G1/CXC/S#2', insert, board)
    add('crafting_formula', logic, plastic)
    fit('formulaic_assemblicator', '1P1/CXC/2#3', belt, 'crafting_formula', 'logistical_sorter')
    fit('bin/basic', '_C_/A1A/_2_', 'minecraft:hopper', relay)
    fit('electric_pump', '1B1/AXA/O2O', hydraulic, motor)
    fit('fluidic_plenisher', 'I1I/CPC/I2I', valve, hydraulic)
    fit('resistive_heater', 'I1I/2X2/IEI', relay, thermal)
    fit('seismic_vibrator', 'I#I/CXC/121', spring, motor)
    fit('seismic_reader', '1#1/SES/S2S', screen, tube)
    fit('nutritional_liquifier', '1C1/#X#/2C2', hydraulic, iron)
    fit('pigment_extractor', '1C1/#X#/2C2', air, iron)
    fit('painting_machine', 'ACA/#X#/1C2', air, valve)
    fit('pigment_mixer', 'ACA/#X#/1C2', 'pressure_disperser', motor)
    fit('robit', '1S1/EAE/IPI', motor)
    fit('digital_miner', '1CA/SRS/TXT', engine)
    fit('dimensional_stabilizer', '1C1/ADA/ICI', 'teleportation_core')
    fit('teleportation_core', '#A#/1D1/#A#', 'enriched_gold')
    fit('teleporter_frame', 'I1I/IGI/I2I', 'enriched_refined_obsidian', screen)
    fit('teleporter', 'CXC/1T1/CXC', 'teleporter_frame')
    fit('portable_teleporter', '1E1/CTC/ E ', 'teleporter_frame')
    fit('quantum_entangloporter', '1C2/ATA/ICI', board, insert)
    fit('upgrade/muffling', '1#1/#I#/1#1', cloth)
    for name, part in [('anchor', board), ('chemical', air), ('filter', valve)]:
        fit('upgrade/' + name, '1G /A#A/ G2', part, trace)
    # 单件保留 2 合金。深空零件蓝图一批 8 件，速度与能量各两批可装满一台。
    fit('upgrade/energy', '1G3/A#A/4G2', insulated, trace, wire, logic)
    fit('upgrade/speed', '1G3/A#A/4G2', spring, trace, copper, relay)
    fit('upgrade/stone_generator', '1G /#AB/ G2', hydraulic, valve)

    # 分离器先把水接到核心，两侧各用一只分压元件。首批不用化学储罐或加压产物。
    fit('electrolytic_core', 'AOA/1A2/AOA', ie + 'plate_nickel', 'enriched_gold')
    fit('electrolytic_separator', '313/A#A/424', hydraulic, air, 'pressure_disperser', steel)
    fit('chemical_oxidizer', '1C2/P#T/ACA', air, valve)
    fit('rotary_condensentrator', '1C3/TE#/2C4', air, hydraulic, thermal, motor)
    fit('chemical_infuser', '2CA/TXT/1C1', 'pressure_disperser', manifold)
    # 加压反应室用掉一台富集仓。留第二台做干法和 HDPE 压片。
    fit('pressurized_reaction_chamber', '132/CPC/T#T', valve, seal, 'pressure_disperser')
    fit('purification_chamber', '1C2/OPO/ACA', air, 'pressure_disperser')
    fit('chemical_injection_chamber', 'ACA/1#1/2C3', 'enriched_gold', valve, manifold)
    fit('osmium_compressor', 'ACA/3X3/1C2', air, steel, 'pressure_disperser')
    fit('chemical_crystallizer', 'IAI/CXC/1A2', 'structural_glass', thermal)
    fit('chemical_dissolution_chamber', 'ITI/CXC/1T2', valve, manifold)
    fit('chemical_washer', 'IBI/CXC/1T2', hydraulic, motor)
    fit('solar_neutron_activator', 'A#A/CXC/I1I', gen + 'solar_panel')
    fit('hdpe_rod', '##/11/##', plastic)
    fit('hdpe_stick', ' 1 / # / # ', bar)

    # 阀组、换热、冷凝、联轴和储能各有独立订单。发电机不吃裂变产物。
    fit('pressure_disperser', '1#1/#A#/S2S', pipe, seal)
    fit('superheating_element', '1I1/IXI/2I2', thermal, insulated)
    fit(gen + 'solar_panel', 'G1G/RAR/O2O', screen, copper)
    fit(gen + 'generator/bio', '1A1/BCB/I2I', 'basic_universal_cable', motor)
    fit(gen + 'generator/gas_burning', 'OAO/XCX/1A2', air, 'pressure_disperser')
    fit(gen + 'generator/advanced_solar', 'PAP/PAP/121', alu, 'energy_tablet')
    fit(gen + 'turbine/casing', ' S /1O1/ 2 ', plate, seal)
    fit(gen + 'turbine/valve', '1#1/#C#/ 2 ', air, valve)
    fit(gen + 'turbine/vent', '1#1/#B#/ 2 ', spring, 'pressure_disperser')
    fit(gen + 'turbine/blade', ' 1 /SAS/ 2 ', plate, bar)
    fit(gen + 'turbine/rotor', 'SAS/1A1/S2S', bar, steel)
    fit(gen + 'electromagnetic_coil', 'S1S/IEI/S1S', ie + 'wirecoil_electrum')
    fit(gen + 'rotational_complex', '1A1/CAC/S2S', bar, steel)
    fit(gen + 'saturating_condenser', 'S1S/IBI/S2S', thermal, hydraulic)
    fit(gen + 'fission_reactor/logic_adapter', ' 1 /RFR/ 2 ', relay, 'industrial_alarm')
    fit(gen + 'reactor/frame', '1#A/#X#/A#1', matrix)
    fit(gen + 'reactor/port', '1F1/FCF/ F ', manifold)
    fit(gen + 'reactor/glass', 'SIS/IGI/1I1', screen)
    fit(gen + 'reactor/logic_adapter', ' 1 /RFR/ 2 ', engine, 'industrial_alarm')
    fit(gen + 'laser_focus_matrix', '1G1/GRG/2G2', optics, mm + 'reflector')
    fit('induction/casing', ' 1 /SES/ 2 ', insulated, plate)
    fit('induction/port', '1#1/#C#/ 2 ', 'basic_universal_cable', relay)
    fit('energy_cube/basic', '1E1/IPI/2E2', insulated, basic)
    # 感应元件各槽都可能带电。保留四块电板和原有元件，在供能器上接入控制件。
    fit('induction/provider/basic', 'LCL/1#1/LCL', 'induction_port')
    tiers = ['basic', 'advanced', 'elite', 'ultimate']
    for tier, electronics, bus in zip(tiers[1:], (logic, board, engine), (copper, wire, insulated)):
        fit('induction/provider/' + tier, '1PC/P#P/CP1', electronics)
        fit('energy_cube/' + tier, 'AEA/1PI/AEA', bus)
        fit('bin/' + tier, '_C_/APA/1_2', belt, electronics)
        fit('fluid_tank/' + tier, 'A1A/IPI/A2A', hydraulic, seal)
        fit('chemical_tank/' + tier, 'A1A/OPO/A2A', air, seal)
        for size, lining in [('mid', 'dynamic_tank'), ('max', 'pressure_disperser')]:
            fit(mm + size + '_chemical_tank/' + tier, 'A1A/OPO/A2A', lining, air)
    for tier in tiers:
        fit(mm + 'mid_chemical_tank/use_tank/' + tier, '1A1/ACA/2C2', air, seal)
        fit(mm + 'max_chemical_tank/use_tank/' + tier, '1A1/ACA/2C2', 'pressure_disperser', manifold)

    # 热机与 CNC 扩建保留原机械输入，不把压制件放进首台压机。
    fit(mm + 'cnc_stamper', '1C1/#X#/2C2', steel, spring)
    fit(mm + 'presser', 'A#A/CMC/1#1', motor)
    fit(mm + 'cnc_lathe', '1C1/#X#/2C2', bar, motor)
    fit(mm + 'cnc_rolling_mill', '1C1/SXS/2C2', bar, steel)
    fit(mm + 'planting_station', 'ACA/#X#/1C2', hydraulic, 'minecraft:iron_hoe')
    fit(mm + 'advanced_electrolysis_core', '1EA/2D3/AE1', 'pressure_disperser', manifold, optics)
    for name, pattern, part in [
        ('chemical_infuser', '1CB/TRT/BC1', 'pressure_disperser'),
        ('electrolytic_separator', '1EB/WRT/BE1', manifold),
        ('gas_burning_generator', 'TET/1R1/TET', 'superheating_element'),
        ('rotary_condensentrator', '1CB/TRW/BC1', gen + 'saturating_condenser'),
        ('heat_generator', '1SB/TRT/BS1', gen + 'heat_generator'),
        ('wind_generator', '1CB/BRB/1TB', gen + 'turbine_rotor'),
        ('pigment_mixer', '1CB/TRT/BT1', 'pigment_extractor'),
    ]:
        fit(mm + 'large_' + name, pattern, part)
    fit(mm + 'connector', '1IV/2 A/  S', wire, insert)
    fit(mm + 'wireless_charging_station', 'H#H/1R1/CEC', 'chargepad')
    fit(mm + 'wireless_transmission_station', 'H#H/1R1/PQP', mm + 'connector')

    # 光路从激光器与放大器分开走。两条开关式升级路线均用相同的信号控制件。
    fit('laser', 'AE1/AX#/AE1', screen)
    fit('laser_amplifier', 'S1S/SE#/S2S', optics, screen)
    fit('laser_tractor_beam', '1P2/ # ', belt, 'logistical_sorter')
    for level, lens in zip(tiers, (screen, 'enriched_redstone', optics, 'enriched_refined_obsidian')):
        fit(ls + level + '_laser', 'RCR/1#I/RCR', lens)
        fit(ls + level + '_toggleable_laser_1', ' 1 /R#R/ 2 ', relay, insert)
        if level != 'basic':
            fit(ls + level + '_toggleable_laser_2', 'RCR/1#I/RCR', lens)
    fit(ls + 'laser_splitter', ' 1 /G#G/ 1 ', optics)
    fit(ls + 'laser_stopper', '1G1/G#G/ 2 ', screen, thermal)
    fit(ls + 'energized_fence', 'HSH/1#1/HSH', 'basic_universal_cable')
    fit(ls + 'energy_storage_casing', 'G1G/GIG/G1G', screen)
    fit(ls + 'energy_storage_cell', 'G1G/RBR/G1G', tablet)
    fit(ls + 'energy_storage_port', ' 1 /RCR/ 2 ', 'basic_universal_cable', relay)
    fit(ls + 'energy_transformer', 'RCR/I1I/RCR', ie + 'coil_mv')
    fit(ls + 'interface_block', '1P1/P#P/R2R', logic, insert)
    fit(ls + 'remote_control', ' I /RCR/ 1 ', insert)
    fit(ls + 'odecm', 'S1S/I#I/HHH', 'seismic_reader')

    # 分流、跨区存储、化学路由。
    fit('qio_dashboard', 'IAI/1G1/ITI', tube)
    fit('qio_drive_array', 'TGT/C#C/T1T', engine)
    fit('qio_drive_base', '1C1/C#C/ICI', plastic)
    fit('qio_exporter', 'ITI/ACA/1#1', belt)
    fit('qio_importer', 'ITI/ACA/1#1', belt)
    fit('qio_redstone_adapter', '1W1/CRC/ITI', relay)
    fit('portable_qio_dashboard', 'AAA/1#1/ATA', tablet)
    router = 'mekanisticrouters:chemical_'
    fit(router + 'module_mk1', '1O1/GMG/ O ', air)
    fit(router + 'upgrade', ' O /GMG/1O1', seal)
    fit(router + 'refill_module', ' H /1M1/ S ', air)
    add(router + 'module_mk2', valve)
    add(router + 'module_mk2_x4', valve, valve, 'pressure_disperser')

    # 现场装备与模块。携带能量或内容的输入沿用原序列化器。
    fit('flamethrower', 'I1I/ITS/#C#', air)
    fit('electric_bow', '#A1/# E/#A1', spring)
    fit('free_runners', 'C C/A1A/E E', spring)
    fit('free_runners_armored', '1S1/#P#/I I', plate)
    fit('jetpack', 'SCS/1T1/ I ', air)
    fit('jetpack_armored', '#1#/ISI/ P ', plate)
    fit('scuba_tank', ' C /ATA/1S1', air)
    fit('scuba_mask', ' S /GCG/S1S', seal)
    fit('hdpe_elytra', 'AHA/HPH/H1H', rod)
    fit('atomic_disassembler', 'AEA/1#1/ I ', optics)
    fit('module_base', '1I1/I#I/N2N', trace, plastic)
    fit('modification_station', '1W1/CXC/PAP', pad)
    fit('meka_tool', 'CoC/1#1/AEA', pad)
    for slot, part in [('helmet', screen), ('bodyarmor', 'chargepad'), ('pants', bar), ('boots', spring)]:
        fit('mekasuit_' + slot, '1C1/2#2/AEA', pad, part)
    for name, part in {
        'attack_amplification': 'enriched_diamond', 'charge_distribution': insulated,
        'dosimeter': tube, 'electrolytic_breathing': air, 'elytra': rod,
        'energy': ie + 'wirecoil_electrum', 'excavation_escalation': motor,
        'farming': hydraulic, 'frost_walker': thermal, 'geiger': tube,
        'gyroscopic_stabilization': bar, 'hydrostatic_repulsor': 'pressure_disperser',
        'inhalation_purification': 'upgrade_filter', 'jetpack': air,
        'laser_dissipation': thermal, 'nutritional_injection': hydraulic,
        'radiation_shielding': lead, 'shearing': spring, 'soul_surfer': seal,
        'teleportation': 'teleporter_frame', 'vision_enhancement': screen,
    }.items():
        key = mk + 'module_' + name + '_unit'
        base = jar[key]['pattern']
        # 保留双工具、桶、防毒面具、下界材料及核粒子。仅重排有富余合金的位置。
        if base[1] == 'APA':
            fit(key, '/'.join([base[0], '1P1', base[2]]), part)
        else:
            fit(key, '/'.join(['1#A', base[1], base[2]]), part)
    for name, part in [('blasting', relay), ('fortune', optics), ('gravitational_modulating', matrix),
                       ('hydraulic_propulsion', hydraulic), ('locomotive_boosting', motor),
                       ('magnetic_attraction', ie + 'coil_lv'), ('motorized_servo', motor),
                       ('silk_touch', screen), ('vein_mining', 'seismic_reader')]:
        key = mk + 'module_' + name + '_unit'
        original = jar[key]['pattern']
        fit(key, '/'.join(['1' + original[0][1:]] + original[1:]), part)
    fit(gen + 'module_geothermal_generator_unit', 'A#A/1P1/HHH', thermal)
    fit(gen + 'module_solar_recharging_unit', 'A#A/1P1/HHH', insulated)

    # 工具系列保持各自材料的刃、甲片及熔炼返粒数。铆接衬底和握柄来自不同工序，
    # 青铜用防腐木，钢用钢杆，锇配绝缘件，精炼材料用灌注或聚合物制件。
    tools = 'mekanismtools:'
    for metal, grip, lining, joint in [
        ('bronze', ie + 'stick_treated', cloth, copper),
        ('lapis_lazuli', shaft, cloth, '#c:plates/iron'),
        ('steel', bar, plate, spring),
        ('osmium', ie + 'stick_aluminum', screen, wire),
        ('refined_glowstone', rod, 'enriched_gold', insulated),
        ('refined_obsidian', 'hdpe_stick', sheet, 'alloy_reinforced'),
    ]:
        root = tools + metal + '/'
        head = root + 'tools/'
        fit(head + 'sword', ' I /1I1/ 2 ', joint, grip)
        fit(head + 'pickaxe', 'III/ 1 / 2 ', joint, grip)
        fit(head + 'axe', 'II /I12/ 2 ', joint, grip)
        fit(head + 'shovel', ' I /121/ 2 ', joint, grip)
        fit(head + 'hoe', 'II / 12/ 2 ', joint, grip)
        fit(head + 'paxel', 'APS/121/ 2 ', joint, grip)
        fit(root + 'shield', 'IPI/III/1I1', lining)
        fit(root + 'armor/helmet', 'III/I1I/ 2 ', lining, '#c:glass_panes')
        fit(root + 'armor/chestplate', 'I1I/III/III', lining)
        fit(root + 'armor/leggings', 'III/I1I/I2I', lining, joint)
        fit(root + 'armor/boots', 'I I/I I/1 1', lining)
    for material, part in [('iron', iron), ('gold', wire), ('diamond', steel)]:
        fit(tools + material + '_paxel', 'APS/1R1/ 2 ', part, ie + 'stick_treated')

    # 装配扩产。压机在精英控制电路和 CNC 冲压机之后，三种输入分别占用一槽。
    def press(output, count, first, second, third):
        recipe = {'type': 'mekmm:pressing', 'output': {'id': mk + output, 'count': count}}
        for slot, (part, amount) in zip(('primary', 'secondary', 'tertiary'), (first, second, third)):
            recipe[slot + '_input'] = ingredient(part) | {'count': amount}
        put(ctc + 'atom/press/' + output, recipe)

    alloy = 'alloy_infused'
    press(tablet, 3, (gold, 9), (alloy, 5), (enriched, 2))
    press('electrolytic_core', 2, (alloy, 8), ('#c:dusts/osmium', 3), ('enriched_gold', 2))
    press('pressure_disperser', 3, (pipe, 6), (plate, 6), (alloy, 3))
    press('induction_casing', 12, (plate, 8), (tablet, 3), (insulated, 2))
    press('boiler_casing', 16, (plate, 8), (thermal, 4), (pipe, 6))
    press('thermal_evaporation_block', 12, (thermal, 5), (seal, 2), (plate, 4))
    press('structural_glass', 12, (screen, 4), (plate, 6), (seal, 2))
    press('dynamic_tank', 12, (seal, 2), (pipe, 4), (plate, 8))
    press(pad, 6, (sheet, 3), (trace, 4), ('#c:plates/tin', 9))
    press('hdpe_rod', 4, ('hdpe_pellet', 16), (plastic, 3), (bar, 2))
    press('hdpe_stick', 4, (rod, 6), (bar, 4), (plastic, 1))
    press('upgrade_chemical', 4, (air, 4), (alloy, 6), ('#c:dusts/iron', 4))
    press('upgrade_filter', 4, (valve, 3), (alloy, 6), ('#c:dusts/tin', 4))
    press('upgrade_muffling', 4, (cloth, 6), ('#minecraft:wool', 8), ('#mekanism:muffling_center', 4))

    return rows
