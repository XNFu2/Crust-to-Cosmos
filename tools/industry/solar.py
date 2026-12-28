"""地面晶体、凝胶与电网。离线复核用 python -B tools/industry_build.py solar。

地面铁壳、原子再构机、红石水晶、控制单元与初阶凝胶均沿用旧入口。油菜和手钻仍可独立开工。
早期用普通铁锭制铁晶，煤制煤晶，黑石英来自主世界石墨矿带。首台 Powah 用地面件、一级凝胶
产物和手工基础电容，充能钢经伺服执行器进入发动机，不用返航料、航电板、精密装配或二级凝胶。
二阶以后的链条交替消耗 AA 充能水晶、凝胶燃料和 Powah 晶体。保留原有地域材料及高阶凝胶
转化低阶凝胶的能力。熔炼、蜂产、战利品和设备拆装需另看实际注册，不能由 JEI 图标推定可得性。

按专家包研究的整厂订单核算，无奖励，假设已有原子再构机、地面供电和控制单元。
1. 首套 Powah 充能台、初级充能棒及首批两锭钢。两只外壳和设备共吃竖棒 5、横棒 6，按两个
   方向各做 8 根。熔岩方案的 24 份覆层用掉 12 份制棒、2 份制中型电容。4 个中型拆 1 得两小，
   余 3 个中型、10 份覆层、5 根可转向的棒。覆层和灌注各吃 1 原初煤炭，另用 2 核源铁和
   1 个 Ender IO 基础电容。首套合金炉、SAG 和大电容预留的库存另算。
   凝胶贴铁块与煤炭块，JDT 对应 raw_*_ore 掉落表各给 3–4 件，普通采掘一轮足够，精准采集例外。
   充能台投铁锭、金锭、红石水晶、原初煤炭各 1，基础 10000 FE。两锭正好手工装两套伺服。
   复产 4 套仍需两次充能，手工用完四锭，精密装配余一锭。连做 8 套时后者可少做一炉。
2. 接上单余料，交五个展示台（一个装进充能台，四个布阵）。手工用 5 高级线圈、10 铁板、
   两色装饰用石英各 10，装配线用 4 线圈、8 板和各 6 块，另花 500 mB 酚醛树脂、64000 FE。
   两路均需再做一批中型电容，手工余 2 个和 0 根棒，装配余 3 个和 1 根棒。未计建厂与其他部件。
3. 单独做两个一级方块替换器，要在充能台制两枚末影核心。另拆 1 个中型电容得 2 个小型，
   再投 2 枚末影之眼、2 枚红石水晶、2 个电磁线圈和 2 锭脉冲合金，共 100000 FE。
   工作台另需两枚末影之眼。批量核心仍由充能台供能，不给无电旁路。
4. 一块光子板从一块量子板逐级升级，量子板仍需七块终极混合板。往上四次升级各回用一块
   旧板，另需 2 个末影量子元件、4 片陨铁复合板、5 片星辉棱镜和 2 份双相星岩等。
   每种低阶阵列要 21 块。量子板前的铱来源兼容火箭模组中的铱锭和本模组的铱。
风险核对：烈焰粉和烈焰棒两条路线同锁。充能钢蜂孵化需要成品块。保留水晶拆压、凝胶原矿掉落、
电池组件和设备清空配方。AA getNearbyStands 的偏移是 3，两个方块之间空 2 格。只做静态核对。
"""
from copy import deepcopy


A = 'actuallyadditions:'
J = 'justdirethings:'
Y = 'justdynathings:'
T = 'justtieredgens:'
P = 'powah:'
S = 'simplegens:'
G = 'generatorgalore:'
IE = 'immersiveengineering:'
CTC = 'crust_to_cosmos:'
MC = 'minecraft:'


def ingredient(value):
    if isinstance(value, (dict, list)):
        return deepcopy(value)
    if value.startswith('#'):
        return {'tag': value[1:]}
    return {'item': value if ':' in value else MC + value}


def build(jar, existing):
    rows = {}

    def edit(key):
        if key in rows or key in existing:
            raise ValueError('Duplicate solar recipe ' + key)
        rows[key] = deepcopy(jar[key])
        return rows[key]

    def grid(key, pattern, **symbols):
        row = edit(key)
        if row['type'] not in (MC + 'crafting_shaped', A + 'copy_nbt'):
            raise ValueError(key)
        row['pattern'] = pattern.split('/')
        row['key'] = {k: ingredient(v) for k, v in symbols.items()}

    def mix(key, *inputs):
        row = edit(key)
        if row['type'] not in (MC + 'crafting_shapeless', P + 'energizing'):
            raise ValueError(key)
        row['ingredients'] = list(map(ingredient, inputs))

    def line(name, product, count, costs, fluid='phenolic_resin', amount=250, energy=32000):
        key = CTC + 'solar/' + name
        if key in rows or key in existing or key in jar:
            raise ValueError(key)
        rows[key] = {
            'type': CTC + 'precision_assembly', 'blueprint': 'components',
            'inputs': [{'basePredicate': ingredient(part), 'count': qty} for part, qty in costs],
            'fluid_input': {'fluid': IE + fluid, 'amount': amount},
            'outputs': [{'id': product, 'count': count}], 'energy': energy, 'time': 128,
        }

    relay, contact = CTC + 'electromechanical_relay', CTC + 'pressed_contact'
    control, circuit = CTC + 'industrial_control_unit', CTC + 'sealed_circuit'
    board, seal = CTC + 'avionics_board', CTC + 'pressure_seal'
    copper, iron, steel = '#c:wires/copper', '#c:plates/iron', '#c:plates/steel'
    mechanical, drive = IE + 'component_iron', IE + 'component_steel'
    tube, glass = IE + 'fluid_pipe', IE + 'insulating_glass'
    brick = 'immersivegeology:refractory_brick'
    red, enori, void, palis, diamond, green = (
        A + n + '_crystal' for n in ('restonia', 'enori', 'void', 'palis', 'diamatine', 'emeradic'))
    hot_red, hot_iron, hot_void, hot_blue, hot_diamond, hot_green = (
        A + 'empowered_' + n + '_crystal' for n in ('restonia', 'enori', 'void', 'palis', 'diamatine', 'emeradic'))
    quartz, casing = A + 'black_quartz', A + 'iron_casing'
    coil, winding, lens = A + 'basic_coil', A + 'advanced_coil', A + 'lens'
    paste, rod, bar, shell = (P + 'dielectric_' + n for n in ('paste', 'rod', 'rod_horizontal', 'casing'))
    capacitor, tiny, large = P + 'capacitor_basic', P + 'capacitor_basic_tiny', P + 'capacitor_basic_large'
    charged, blaze, niotic, spirit, nitro = (P + n for n in (
        'steel_energized', 'crystal_blazing', 'crystal_niotic', 'crystal_spirited', 'crystal_nitro'))
    pane, plate = P + 'photoelectric_pane', P + 'thermoelectric_plate'
    ferricore, gold, gem, eclipse = (J + n for n in (
        'ferricore_ingot', 'blazegold_ingot', 'celestigem', 'eclipsealloy_ingot'))
    fuel1, fuel2, fuel3, fuel4 = (J + 'coal_t' + str(i) for i in range(1, 5))
    blank = J + 'upgrade_blank'
    base_cap, double_cap = 'enderio:basic_capacitor', 'enderio:double_layer_capacitor'
    insulation, conductor = 'enderio:industrial_insulation', 'enderio:conductive_alloy_ingot'
    signal, diode = 'morered:red_alloy_wire', 'morered:diode'
    magnet, sheet = 'oritech:magnetic_coil', 'oritech:reinforced_carbon_sheet'

    # 铁壳与红石水晶保留给地面控制单元。下列小型机器不依赖后续凝胶和异界电网。
    grid(coil, 'WRW/RQR/WRW', W=copper, R=red, Q=quartz)
    grid(winding, 'GIG/PCP/GRG', G='gold_nugget', I=enori, P=contact, C=coil, R=relay)
    grid(A + 'wood_casing', 'TST/SLS/TST', T='#immersiveengineering:treated_wood', S='iron_nugget', L='#minecraft:logs')
    grid(A + 'canola_press', 'IPI/MCW/IAI', I=iron, P='piston', M=mechanical, C=A+'canola', W=enori, A=winding)
    grid(A + 'fermenting_barrel', 'WFW/ICI/WEW', W='#immersiveengineering:treated_wood',
         F=tube, I=iron, C=A+'wood_casing', E=enori)
    grid(A + 'oil_generator', 'IEI/PCP/IMI', I=iron, E=winding, P=tube, C=casing, M=mechanical)
    grid(A + 'coal_generator', 'BRB/ICI/BFB', B=brick, R=relay, I=casing, C='coal', F='furnace')
    grid(A + 'crusher', 'FRF/BCB/MIM', F='flint', R=red, B=coil, C=casing, M=mechanical, I=iron)
    grid(A + 'powered_furnace', 'BEB/FCF/BRB', B=brick, E=enori, F=coil, C=casing, R='furnace')
    grid(A + 'feeder', 'PFP/BCB/PGP', P='#minecraft:planks', F='hopper', B=coil, C=A+'wood_casing', G='golden_carrot')
    grid(A + 'coffee_machine', ' F /ACA/BTB', F='glass_bottle', A=coil, C=casing, B=A+'coffee_beans', T=tube)
    grid(A + 'filter', 'IBI/WQW/IBI', I='iron_bars', B='paper', W=copper, Q=quartz)
    grid(lens, ' I /GQG/ P ', I=enori, G='glass_pane', Q=quartz, P=contact)
    grid(A + 'engineers_goggles', ' S /GLG', S='leather', G='glass_pane', L=lens)
    grid(A + 'engineers_goggles_advanced', ' R /PGP', R=hot_red, P=pane, G=A+'engineers_goggles')
    grid(A + 'breaker', 'IVI/BCB/IRI', I=iron, V=void, B=coil, C='piston', R=relay)
    grid(A + 'placer', 'IPI/BCB/IRI', I=iron, P=palis, B=coil, C='dispenser', R=relay)
    grid(A + 'dropper', 'IPI/CDC/IRI', I=iron, P=palis, C=copper, D='dropper', R=relay)
    for name, body in [('fluid_collector', 'breaker'), ('fluid_placer', 'placer')]:
        grid(A + name, ' T /BFB/ M ', T=tube, B='bucket', F=A+body, M=mechanical)
    grid(A + 'item_interface', 'BFB/RCR/BFB', B=coil, F=A+'filter', R=relay, C='#c:chests/wooden')
    grid(A + 'ranged_collector', ' V /EHE/FCF', V=void, E='ender_pearl', H='hopper', F=A+'filter', C=casing)
    grid(A + 'drill_light_blue', 'DDD/ARA/IEI', D='diamond', A=winding, R=A+'drill_core', I=enori, E=mechanical)
    grid(A + 'drill_upgrade_three_by_three', 'DID/MCM/DID', D=diamond, I=enori, M=mechanical, C=coil)
    grid(A + 'drill_upgrade_block_placing', 'IPI/RAR/ICI', I=iron, P=A+'filter', R=palis, A=coil, C=relay)
    grid(A + 'drill_upgrade_speed', 'ISI/MRM/ISI', I=enori, S=copper, M=mechanical, R=red)
    grid(A + 'drill_upgrade_speed_ii', 'ISI/DCD/IRI', I=enori, S=winding, D=drive, C=coil, R=circuit)
    grid(A + 'drill_upgrade_fortune', 'ISI/PDP/ISI', I='glowstone_dust', S=hot_red, P=contact, D=hot_diamond)
    grid(A + 'drill_upgrade_fortune_ii', 'ISI/FCF/ISI', I=hot_green, S=hot_red, F=niotic, C=P+'ender_core')
    grid(A + 'drill_upgrade_silk_touch', 'DSD/PCP/DSD', D=green, S=diamond, P=hot_blue, C=winding)
    grid(A + 'ring_of_magnetizing', 'RIB/IOI/BIR', R=red, I=coil, O=A+'ring', B=palis)
    grid(A + 'leaf_blower', ' F/IM/IC', F='flint', I=enori, M=mechanical, C=coil)
    grid(A + 'advanced_leaf_blower', ' F/DP/DC', F=contact, D=diamond, P=A+'leaf_blower', C=winding)
    grid(A + 'lamp_controller', 'WRW/PLP/WTW', W=copper, R=red, P=contact, L='#actuallyadditions:lamps', T='repeater')
    grid(A + 'firework_box', 'GFG/SAS/IRI', G='#c:gunpowders', F='firework_rocket', S='dispenser',
         A=casing, I=enori, R=relay)

    # 充放电端口、展示台、四边供电与充能台。电池的 target_nbt 唯一且不变，避免抹掉电量。
    grid(A + 'single_battery', 'IRI/PCP/III', I=enori, R=red, P=contact, C=coil)
    for size, dielectric, terminal in [
        ('double', contact, red), ('triple', charged, hot_red),
        ('quadruple', insulation, blaze), ('quintuple', sheet, spirit)
    ]:
        key = A + size + '_battery'
        grid(key, 'DRD/ICI/ITI', R=jar[key]['key']['R'], C=winding, I=jar[key]['key']['I'], D=dielectric, T=terminal)
    grid(A + 'energizer', 'RPR/ACA/IRI', R=red, P=contact, A=winding, C=casing, I=enori)
    grid(A + 'enervator', 'IVI/ACA/RPR', I=enori, V=void, A=winding, C=casing, R=red, P=contact)
    mix(A + 'battery_box', A+'energizer', A+'enervator', coil, circuit, glass)
    grid(A + 'display_stand', 'ERE/GAG/ICI', E=A+'ethetic_green_block', R=rod, G=A+'ethetic_white_block',
         A=winding, I=iron, C=capacitor)
    grid(A + 'empowerer', 'LRL/SBS/CDC', L=lens, R=red, S=charged, B=A+'double_battery', C=casing, D=A+'display_stand')
    grid(A + 'ender_casing', 'EDE/PKP/EDE', E='ender_pearl', D=hot_diamond, P=P+'ender_core', K=A+'black_quartz_block')
    grid(A + 'laser_relay_advanced', ' I /PRP/ C ', I=hot_iron, P=capacitor, R=A+'laser_relay', C=charged)
    grid(A + 'laser_relay_extreme', ' I /PRP/ C ', I=hot_diamond, P=spirit, R=A+'laser_relay_advanced', C=board)
    mix(A + 'laser_relay_item_advanced', A+'laser_relay_item', winding, lens, 'enderio:basic_item_filter')
    grid(A + 'laser_upgrade_range', 'LCL/ARA/PCP', L=lens, C=winding, A=hot_red, R='compass', P=pane)
    grid(A + 'laser_upgrade_invisibility', 'GGG/RCR/PLP', G='black_stained_glass', R=void, C=winding, P=paste, L=lens)
    grid(A + 'laser_wrench', 'CP / IR/  I', C=winding, P=contact, I=enori, R=relay)
    grid(A + 'phantom_booster', 'RDR/DCD/PBP', R=hot_red, D=diamond, C=A+'ender_casing', P=niotic, B=board)
    grid(A + 'phantom_energyface', ' R /CIC/ R ', R=hot_red, C=P+'capacitor_hardened', I=A+'phantom_itemface')
    grid(A + 'phantom_liquiface', ' S /BIB/ T ', S=seal, B='bucket', I=A+'phantom_itemface', T=tube)
    grid(A + 'phantom_redstoneface', 'DRD/RIR/PCP', D=diode, R=hot_red, I=A+'phantom_itemface',
         P=signal, C='morered:multiplexer')
    grid(A + 'phantom_connector', ' PE/ LE/I  ', P=P+'aerial_pearl', E='ender_pearl', L=lens, I=charged)
    grid(A + 'shock_suppressor', 'OVO/BCB/OVO', O='obsidian', V=hot_void, B=blaze, C=winding)
    grid(A + 'lava_factory_casing', 'EBE/ICI', E=enori+'_block', B=brick, I=charged, C=casing)
    grid(A + 'xp_solidifier', 'SSS/EAE/PBP', S='experience_bottle', E=hot_diamond+'_block', A=winding, P=hot_green, B=board)

    # 块与单件均从同种水晶起步，压块仅摊薄催化剂，不改变金属或宝石个数。
    for name, small, bulk in [
        ('restonia', [charged, 'nether_brick', red, 'brick'], [charged, 'nether_bricks', 'redstone_block', 'bricks']),
        ('enori', [charged, 'snowball', enori, contact], [charged, 'snow_block', enori+'_block', relay]),
        ('void', [charged, 'flint', fuel1, 'obsidian'], [charged, 'flint', J+'coalblock_t1', 'crying_obsidian']),
        ('palis', [charged, 'prismarine_shard', lens, palis], [charged, 'prismarine', lens, palis+'_block']),
        ('diamatine', [blaze, hot_iron, 'clay_ball', 'amethyst_shard'], [blaze, hot_iron, 'clay', 'amethyst_block']),
        ('emeradic', [niotic, hot_blue, 'slime_ball', 'oak_sapling'], [niotic, hot_blue, 'slime_block', 'oak_leaves'])
    ]:
        for suffix, inputs in [('', small), ('_block', bulk)]:
            edit(A + 'empowering/' + name + suffix)['modifiers'] = list(map(ingredient, inputs))
    edit(A + 'empowering/empowered_canola')['modifiers'] = list(map(
        ingredient, [A+'canola_seeds', A+'canola', A+'crystallized_canola_seed', hot_void]))

    # 一炉绝缘覆层供两种方向的棒。原有横竖转换、基础电容拆半、外壳冲压触片不变。
    craft = P + 'crafting/'
    orb = P + 'energizing/'
    mix(craft+'dielectric_paste', void, fuel1, '#minecraft:coals', 'clay_ball', 'clay_ball', 'lava_bucket')
    mix(craft+'dielectric_paste_2', void, fuel1, 'clay_ball', 'blaze_powder')
    grid(craft+'dielectric_rod', 'PIP/PWP/PIP', P=paste, I='iron_bars', W=copper)
    grid(craft+'dielectric_rod_h', 'PPP/IWI/PPP', P=paste, I='iron_bars', W=copper)
    grid(craft+'capacitor_basic', 'PFP/ARA/IFI', P=paste, F=ferricore, A=contact, R=base_cap, I=enori)
    mix(craft+'capacitor_basic_large', capacitor, capacitor, winding, paste)
    grid(craft+'energizing_orb', 'GLG/ISI/BRB', G=glass, L=lens, I='glass', S=shell, B=bar, R=relay)
    grid(craft+'energizing_rod_starter', ' Q /CSC/ WR', Q='quartz', C=tiny, S=shell, W=winding, R=rod)
    mix(orb+'energized_steel', '#c:ingots/iron', '#c:ingots/gold', red, fuel1)
    mix(orb+'blazing_crystal', *(['blaze_powder'] * 4), fuel2, hot_void)
    mix(orb+'blazing_crystal_2', '#c:rods/blaze', fuel2, hot_void)
    mix(orb+'niotic_crystal', '#c:gems/diamond', hot_diamond, gold, 'amethyst_shard')
    mix(orb+'spirited_crystal', '#c:gems/emerald', hot_green, fuel3, 'chorus_fruit')
    mix(orb+'nitro_crystal', '#c:nether_stars', '#c:storage_blocks/redstone', '#c:storage_blocks/redstone',
        P+'blazing_crystal_block', spirit, fuel4)
    mix(orb+'dry_ice', '#c:ices/blue', '#c:ices/blue', void, 'snowball')
    mix(orb+'charged_snowball', 'snowball', hot_blue, 'amethyst_shard')
    mix(orb+'uraninite_from_uranium', '#c:ingots/uranium', hot_void, 'redstone')
    grid(craft+'thermoelectric_plate', 'BRB/CTC/BRB', B='blaze_powder', R=red, C=contact, T=tiny)
    grid(craft+'photoelectric_pane', 'PLP/LGL/PCP', P=paste, L=palis, G=glass, C=contact)
    grid(craft+'aerial_pearl', 'PRP/BEB/PCP', P=paste, R=red, B=copper, E='ender_pearl', C=contact)
    grid(craft+'blank_card', 'BPB', B=bar, P='paper')
    grid(craft+'blank_card_2', 'B/P/B', B=rod, P='paper')
    grid(craft+'binding_card', 'BR/FC', B=P+'blank_card', R=red, F='#c:dusts/ender_pearl', C=circuit)
    grid(craft+'wrench', ' IC/ PI/P  ', I=enori, P=paste, C=contact)

    # 复购件集中走装配线。首炉充能钢和控制单元都用不上这条线。
    line('coil', coil, 4, [(copper, 12), (red, 12), (quartz, 4)])
    line('winding', winding, 4, [(coil, 4), (enori, 4), (contact, 4), (relay, 2), ('gold_ingot', 1)])
    line('capacitor', capacitor, 12, [(paste, 4), (ferricore, 4), (contact, 4), (enori, 4), (base_cap, 2)],
         'redstone_acid', 250, 48000)
    line('photoelectric', pane, 6, [(paste, 12), (palis, 12), (glass, 6), (contact, 3), ('#c:silicon', 3)])
    line('thermoelectric', plate, 4, [('blaze_powder', 8), (red, 6), (contact, 4), (tiny, 4), (steel, 2)])
    line('large_capacitor', large, 4, [(capacitor, 8), (winding, 2), (paste, 2), (circuit, 1)])
    line('stand', A+'display_stand', 5, [(A+'ethetic_green_block', 6), (A+'ethetic_white_block', 6),
         (winding, 4), (iron, 8), (capacitor, 4), (rod, 4)], amount=500, energy=64000)

    # 各档电容保留同种晶体，绑入不同用途的外层材料，不要求递归制造所有低档电容。
    grid(craft+'capacitor_hardened', 'PMP/MCM/IRI', P=paste, M=charged, C=large, I=contact, R=hot_iron)
    grid(craft+'capacitor_blazing', 'BMB/MCM/PRP', B=insulation, M=blaze, C=large, P=paste, R=hot_red)
    grid(craft+'capacitor_niotic', 'GMG/MCM/ISI', G=insulation, M=niotic, C=large, I=hot_iron, S=double_cap)
    grid(craft+'capacitor_spirited', 'EME/MCM/ABA', E='enderio:pulsating_alloy_ingot', M=spirit, C=large,
         A=hot_blue, B='oritech:flux_gate')
    grid(craft+'capacitor_nitro', 'OMO/MCM/SBS', O=sheet, M=nitro, C=large, S=insulation, B=spirit)
    grid(craft+'cable_starter', 'BBB/WCW/PRP', B=bar, W=copper, C=tiny, P=paste, R=red)
    grid(craft+'energy_cell_starter', 'ICI/CSC/RCR', I=iron, C=tiny, S=shell, R=red)
    grid(craft+'energy_cell_basic', 'FCF/CSC/RCR', F=ferricore, C=capacitor, S=shell, R=relay)
    grid(craft+'energy_cell_basic_2', 'IRI/CSC/IPI', I=iron, R=relay, C=capacitor, S=P+'energy_cell_starter', P=contact)
    grid(craft+'battery_starter', 'PCP/CRC/AIA', P=paste, C=capacitor, R=red, A=contact, I=enori)
    grid(craft+'energy_hopper_starter', 'IRI/CSC/PHP', I=iron, R=relay, C=tiny, S=shell, P=paste, H='hopper')
    grid(craft+'furnator_starter', 'BRB/CSC/PFP', B=brick, R=relay, C=tiny, S=shell, P=paste, F='furnace')
    grid(craft+'magmator_starter', 'TBT/CSC/PFP', T=tube, B=brick, C=tiny, S=shell, P=paste, F='bucket')
    grid(craft+'solar_panel_starter', 'PPP/CSC/GAG', P=pane, C=tiny, S=shell, G=glass, A=coil)
    grid(craft+'thermo_generator_starter', 'TBT/CSC/PPP', T=tube, B=brick, C=tiny, S=shell, P=plate)

    # 固态电源、传输和无线端各有自己的接口。线缆保留拆老线和新布线两种报价。
    # 太阳能从三级递归消耗改为回用一块旧板，另两块用新光电板。最高级仍需全部前级和四阶燃料。
    tiers = [
        # 等级、工作材料、介质、散热或支撑、控制、燃料
        ('starter', enori, paste, iron, relay, fuel1),
        ('basic', ferricore, glass, steel, circuit, fuel1),
        ('hardened', charged, hot_iron, drive, control, fuel1),
        ('blazing', blaze, hot_void, brick, hot_red, fuel2),
        ('niotic', niotic, hot_diamond, seal, circuit, fuel2),
        ('spirited', spirit, hot_green, gem, board, fuel3),
        ('nitro', nitro, spirit, eclipse, board, fuel4),
    ]
    for i, (tier, core, insulator, support, logic, fuel) in enumerate(tiers):
        cap = tiny if i == 0 else P+'capacitor_'+tier
        cable = P+'energy_cable_'+tier

        def equipment(name, pattern, **parts):
            grid(craft+name+'_'+tier, pattern, **parts)

        equipment('energy_discharger', 'IWI/CSC/BRB', I=insulator, W=bar, C=cap, S=shell, B=contact, R=logic)
        equipment('ender_cell', 'OMO/CEC/ILI', O='obsidian', M=core, C=cap, E=P+'ender_core', I=insulator, L=logic)
        equipment('ender_gate', 'OWO/WEW/ILI', O='obsidian', W=cable, E=P+'ender_core', I=insulator, L=logic)
        if not i:
            continue
        lower = tiers[i-1][0]

        def previous(name):
            return P+name+'_'+lower

        equipment('cable', 'WIW/BCB/WIW', B=bar, I=insulator, W=previous('energy_cable'), C=cap)
        rows[craft+'cable_'+tier]['result']['count'] = 12
        grid(craft+'cable_'+tier+'_2', 'BIB/MCM/WLW', B=bar, I=insulator, M=core, C=cap, W=copper,
             L=conductor if i <= 2 else 'oritech:energite_ingot')
        equipment('energizing_rod', 'IQI/CSC/LRL', I=insulator, Q='quartz_block', C=cap, S=shell,
                  L=contact, R=previous('energizing_rod'))
        equipment('battery', 'IMI/CRC/ABA', I=insulation, M=core, C=large if i==1 else cap,
                  R=magnet, A=contact, B=previous('battery'))
        if i > 1:
            equipment('energy_cell', 'MCM/DSB/ICL', M=core, C=cap, D=previous('energy_cell'), S=shell,
                      B='oritech:basic_battery' if i <= 3 else 'oritech:advanced_battery', I=insulator, L=logic)
        equipment('energy_hopper', 'IFI/CSC/WHW', I=support, F=A+'filter', C=cap, S=shell,
                  W=cable, H=previous('energy_hopper'))
        equipment('player_tranmitter', 'ILI/CSC/WRW', I=insulator, L=logic, C=cap, S=shell, W=cable,
                  R=previous('player_transmitter'))
        equipment('reactor', 'RCR/IUL/RCR', R=previous('reactor'), C=large if i==1 else cap, I=insulator,
                  U=P+'uraninite', L=logic)
        equipment('furnator', 'MFM/CSC/BRB', M=core, F=fuel, C=cap, S=shell, B=brick, R=previous('furnator'))
        equipment('magmator', 'TMT/CSC/BRB', T=tube, M=core, C=cap, S=shell, B=support, R=previous('magmator'))
        equipment('solar_panel', 'PRP/CSC/IMI', P=pane, R=previous('solar_panel'), C=cap, S=shell, I=insulator, M=core)
        equipment('thermo_generator', 'IMI/CSC/PTP', I=support, M=core, C=cap, S=shell, P=plate,
                  T=previous('thermo_generator'))

    # 光伏板、接线和蓄电由各车间供货。初级板、量子板的控制件沿用 device_policy。
    # 铱之前就能造中子收集器。硅兼容本模组的旧标签和地面精炼硅，不改矿物及冶炼配方。
    u = 'ultimatesolarpanels:'
    silicon = [ingredient(u+'silicon'), ingredient('#c:silicon')]
    iridium = [ingredient(u+'iridium'), ingredient('#c:ingots/iridium')]
    cover, frame = u+'reinforced_glass_pane', u+'reinforced_iron_ingot'
    solar_film, substrate = 'enderio:photovoltaic_plate', 'enderio:photovoltaic_composite'
    cells, refined = u+'sunnarium', u+'enriched_sunnarium'
    grid(u+'basic_solar_array_rcp', 'GGG/SPS/WCW', G='glass_pane', S=silicon, P=pane, W=copper, C=contact)
    grid(u+'asarcp', 'GGG/SPS/WCW', G='glass_pane', S=silicon, P=substrate, W=conductor, C=capacitor)
    grid(u+'asprcp', 'AAA/WPW/ICI', A=u+'advanced_solar_array', W=charged, P=u+'solar_panel',
         I=insulation, C=large)
    grid(u+'riircp', ' O /SIS/ O ', O='#c:dusts/obsidian', S=steel, I='iron_ingot')
    mix(u+'reinofrced_glass_rcp', frame, 'glass_pane', paste)
    grid(u+'neutron_collector_rcp', 'GGG/PAP/FBF', G=cover, P=solar_film, A=u+'advanced_solar_panel',
         F=frame, B='bucket')
    grid(u+'hybrid_solar_array_rcp', 'GGG/SPS/WCW', G=cover, S=u+'pile_of_sunnarium', P=solar_film,
         W=charged, C=large)
    grid(u+'hybrid_solar_panel_rcp', 'AAA/WPW/ICI', A=u+'hybrid_solar_array', W=blaze,
         P=u+'advanced_solar_panel', I=frame, C=double_cap)
    grid(u+'ultimate_hybrid_solat_array_rcp', 'GGG/SPS/WCW', G=cover, S=cells, P=solar_film,
         W=iridium, C=P+'capacitor_niotic')
    grid(u+'uhsprcp', 'AAA/WPW/ICI', A=u+'ultimate_hybrid_solar_array', W='oritech:flux_gate',
         P=u+'hybrid_solar_panel', I=frame, C=board)
    grid(u+'enriched_sunnarium_rcp', 'SGS/CEC/SGS', S=cells, G=hot_green, C=spirit, E='ender_eye')
    grid(u+'qsarcp', 'SGS/PCP/SNS', S=refined, G=cover, P=solar_film, C=CTC+'parallel_processor', N='nether_star')
    grid(u+'ender_quantum_component_rcp', 'IEI/GSG/ICI', I=iridium, E=P+'ender_core', G='oritech:flux_gate',
         S=refined, C='enderio:octadic_capacitor')
    laminate, prism = CTC+'meteoric_laminate', CTC+'spectral_prism'
    grid(u+'ssprcp', 'GLG/WPW/ICI', G=cover, L='oritech:enderic_lens', W='oritech:superconductor',
         P=u+'quantum_solar_panel', I=nitro, C=u+'ender_quantum_component')
    grid(u+'singular_panel_rcp', 'GLG/WPW/ICI', G=cover, L=CTC+'guidance_array', W=CTC+'field_coil',
         P=u+'spectral_solar_panel', I=laminate, C=u+'ender_quantum_component')
    grid(u+'la_solar_panel_rcp', 'GLG/WPW/ICI', G=prism, L='adv_rocketry:lens_block', W=CTC+'cryogenic_manifold',
         P=u+'singular_solar_panel', I=laminate, C=CTC+'parallel_processor')
    grid(u+'photonic_solar_panel_rcp', 'GGG/WPW/ICI', G=prism, W=CTC+'paired_sample',
         P=u+'light_absorbing_solar_panel', I=CTC+'isotope_matrix', C=CTC+'drive_chamber')
    line('solar_laminate', u+'basic_solar_array', 6, [('glass_pane', 12), ('#c:silicon', 9),
         (pane, 4), (copper, 8), (contact, 4)])
    line('hybrid_laminate', u+'hybrid_solar_array', 6, [(cover, 12), (u+'pile_of_sunnarium', 10),
         (solar_film, 4), (charged, 8), (large, 4)], amount=500, energy=64000)

    # 凝胶工序共用升级账单。放置式升级器、工作台、充能凝胶三条路径的地域材料一致。
    charged_goo = [Y+'charged_'+n+'_goo' for n in ('primogel', 'blazebloom', 'voidshimmer', 'shadowpulse')]
    for i, (edge, top, side, catalyst, reagent) in enumerate([
        ('blaze_powder', 'redstone', 'nether_wart', hot_red, charged),
        ('ender_pearl', 'end_stone', 'dragon_breath', niotic, gold),
        ('sculk', 'sculk_shrieker', 'echo_shard', spirit, gem),
    ], 1):
        for key, middle in [
            (J+'gooblock_tier'+str(i+1), J+'gooblock_tier'+str(i)),
            (Y+'goo_upgrader_t'+str(i), blank),
            (charged_goo[i-1]+'_upgrade', charged_goo[i-1]),
        ]:
            grid(key, 'ETC/SMS/RTE', E=edge, T=top, C=catalyst, S=side, M=middle, R=reagent)
    for key, extra in zip(charged_goo, (charged, blaze, niotic, spirit)):
        edit(key)['ingredients'].extend([ingredient(extra), ingredient(circuit)])
    for key, base in [(Y+'goo_upgrader_t4', blank), (Y+'energized_goo', '#justdynathings:t4_goo_type')]:
        grid(key, 'RTN/EBE/NTR', R='redstone_block', T=J+'time_crystal', N=nitro, E=eclipse, B=base)
    grid(blank, ' R /FCF/ P ', R=relay, F=ferricore, C=contact, P=paste)
    for name, material, catalyst in [
        ('ferricore', ferricore, fuel1), ('blazegold', gold, fuel2),
        ('celestigem', gem, fuel3), ('eclipsealloy', eclipse, fuel4)
    ]:
        key = J+'template_'+name
        grid(key, 'MCM/MBM/ P ', M=material, C=catalyst, B=blank, P=contact)
        mix(key+'-duplicate', key, material, material, contact, catalyst)
    grid(J+'ferricore_wrench', ' I / RI/I  ', I=ferricore, R=relay)
    grid(J+'machinesettingscopier', ' C / P /FR ', C=fuel1, P='paper', F=ferricore, R=circuit)
    grid(J+'upgrade_orescanner', ' R /ABA/ L ', R=red, A='amethyst_shard', B=blank, L=lens)
    grid(J+'upgrade_oreminer', ' S /PBP/ D ', S=J+'upgrade_orescanner', P='oritech:motor', B=blank, D=drive)
    grid(J+'upgrade_hammer', ' M /PBP/ M ', M=charged, P='enderio:dark_bimetal_gear', B=blank)
    grid(J+'upgrade_smelter', ' R /FBF/ G ', R='blaze_rod', F=plate, B=blank, G=gold)
    grid(J+'upgrade_orexray', 'ESE/ABA/LCN', E='ender_eye', S='echo_shard', A=lens,
         B=blank, L=J+'upgrade_orescanner', C=board, N=niotic)
    grid(J+'upgrade_dropteleport', 'ECE/ABA/PRP', E='ender_pearl', C='oritech:enderic_lens', A='amethyst_shard', B=blank,
         P=gem, R=P+'ender_core')
    grid(J+'upgrade_time_protection', ' S /TBT/ E ', S='shield', T=J+'time_crystal', B=blank, E=eclipse)

    grid(J+'generatort1', 'FRF/CHC/FWF', F=ferricore, R=relay, C=fuel1, H='blast_furnace', W=winding)
    grid(J+'generatorfluidt1', 'GSG/BHB/GTG', G=gold, S=seal, B='bucket', H='blast_furnace', T=tube)
    grid(J+'pocket_generator', 'FRF/CHC/FWF', F=ferricore, R=red, C=fuel1, H=plate, W=capacitor)
    grid(J+'fluid_canister', ' F /PGP/ F ', F=ferricore, P=tube, G=glass)
    grid(J+'potion_canister', ' F /PGP/ F ', F=ferricore, P=glass, G='glass_bottle')
    grid(J+'fuel_canister', ' F /PCP/ F ', F=ferricore, P=brick, C=fuel1)
    mix(J+'polymorphic_catalyst', gold, 'nether_wart', hot_void, 'slime_ball')
    grid(J+'portal_fluid_catalyst', ' C /PLP/ C ', C='chorus_fruit', P=palis, L=J+'polymorphic_catalyst')
    grid(J+'energytransmitter', ' L /HEH/GBG', L=gem, H=hot_red, E=P+'aerial_pearl', G=gold, B=board)
    grid(J+'totem_of_death_recall', 'BDB/LEL/PCP', B=gold, D='diamond', L=palis, E='ender_pearl', P=ferricore, C=circuit)
    grid(J+'playeraccessor', 'FEF/LDL/GCG', F=gold, E='ender_eye', L='ender_pearl', D='dispenser', G=hot_blue, C=control)
    grid(J+'experienceholder', ' D /HEH/FCF', D=green, H='book', E='ender_pearl', F=gold, C=charged)
    grid(J+'itemcollector', ' D /HEH/FCF', D=diamond, H='hopper', E='ender_pearl', F=ferricore, C=A+'filter')
    grid(J+'inventory_holder', ' F /FAF/ C ', F=gold, A='armor_stand', C=A+'item_interface')
    for stem, head, body, module in [
        ('blockbreaker', 'diamond', 'observer', A+'breaker'),
        ('blockplacer', 'diamond', 'dispenser', A+'placer'),
        ('fluidcollector', 'bucket', 'dispenser', A+'fluid_collector'),
        ('fluidplacer', 'bucket', 'dropper', A+'fluid_placer'),
        ('dropper', red, 'dropper', A+'dropper'),
        ('clicker', 'ender_eye', 'dispenser', mechanical),
        ('sensor', 'ender_eye', 'observer', lens),
        ('blockswapper', 'ender_eye', 'observer', P+'ender_core'),
    ]:
        key = J+stem+'t1'
        swap = stem == 'blockswapper'
        grid(key, 'FHF/LOL/FRM', F=gold if swap else ferricore, H=head, L=palis, O=body, R=relay, M=module)
        grid(J+stem+'t2', 'FEF/LOL/BCB', F=eclipse if swap else gem, E='ender_eye', L=hot_blue, O=key, B=seal, C=board)

    # 传送流体在末地制备，时间水晶先用一级方块交换器搬运。交换器本身绝不能依赖时间水晶。
    grid(J+'portalgun', ' BB/BEG/B  ', B=gold, E='ender_eye', G=P+'ender_core')
    grid(J+'portalgun_v2', ' BC/PEB/GS ', B=gold, C=gem, P=J+'portalgun', E=J+'portal_fluid_catalyst',
         G=J+'fluid_canister', S=seal)
    grid(J+'paradoxmachine', 'ETE/BCB/EFE', E=eclipse, T=J+'time_crystal', B=board,
         C=J+'time_crystal_block', F=J+'time_fluid_bucket')
    grid(Y+'paradox_mixer', 'ETE/SPS/ETE', E=J+'portal_fluid_bucket', T=eclipse, S=seal, P=J+'paradoxmachine')
    grid(Y+'reforger', 'ADA/BEB/FCF', A=ferricore, D='amethyst_shard', B=niotic, E=gem, F=steel, C=board)
    grid(Y+'stabilizer', 'CDC/BAB/PSP', C=eclipse, D=J+'time_crystal_block', B=hot_red, A=J+'blockswappert1', P=seal, S=spirit)
    grid(Y+'thermo_generator', ' A /PAP/RBR', A=eclipse, P=plate, R=hot_red, B=gold)
    grid(Y+'ferricore_clock', 'ABA/RCR/ABA', A=ferricore, B=red, C='#minecraft:copper_bulbs', R=relay)
    mix(Y+'phase_box', gem, '#c:glass_blocks/tinted', palis, seal)
    grid(Y+'blackhole', 'FBF/RKR/SCS', F=ferricore, B='bucket', R=hot_void, K=J+'celestigem_block', S=seal, C=board)
    for tier, material, fuel, fluid, core in [
        ('blazegold', gold, fuel1, 'polymorphic_fluid_bucket', blaze),
        ('celestigem', gem, fuel2, 'portal_fluid_bucket', niotic),
        ('eclipse_alloy', eclipse, fuel3, 'time_fluid_bucket', spirit),
    ]:
        for mode, feed in [('coal', fuel), ('fuel', J+fluid)]:
            key = T+tier+'_'+mode+'_generator'
            old = jar[key]['key']
            grid(key, 'FRF/CBC/HLM', F=material, R=old['R'], B=old['B'], C=feed,
                 H=brick if mode=='coal' else seal, L=core, M=drive if mode=='coal' else tube)

    # Simple Generators 先按燃料建厂。升级模块兼容原标签，不碰首台和跨模组的燃烧值。
    grid(S+'simple/fluid_combustion', 'TCT/IFI/BRS', T=tube, C='cauldron', I='gold_ingot',
         F=S+'simple_combustion', B=brick, R='redstone_block', S=seal)
    grid(S+'modifiers/modifier_component', 'CrC/PIP/CrC', C='#c:dusts/coal', r=red, I=iron, P=contact)
    grid(S+'modifiers/modifier_speed', 'RGR/MCM/RGR', R=hot_red, G='gold_ingot', M=drive, C='#simplegens:modifier_components')
    grid(S+'modifiers/modifier_efficiency', 'LGL/PCP/LGL', L=hot_blue, G='gold_ingot', P=plate, C='#simplegens:modifier_components')
    for name, feed, insulator in [
        ('combustion', fuel1, brick), ('culinary', 'smoker', A+'filter'),
        ('ender', P+'ender_core', hot_void), ('fluid_combustion', tube, seal),
        ('geothermal', plate, brick), ('nether', blaze, hot_red),
        ('pink', 'pink_dye', A+'filter'), ('potion', J+'potion_canister', glass),
        ('soul', 'soul_lantern', hot_void), ('statue', 'armor_stand', hot_iron),
        ('tnt', A+'shock_suppressor', steel), ('turbine', drive, tube),
        ('xp', J+'experienceholder', hot_green),
    ]:
        grid(S+'upgradable/'+name, 'GDG/IFI/MCM', G='gold_ingot', D='diamond', I=insulator,
             F=S+'simple_'+name, M='#simplegens:modifier_components', C=feed)

    # 原位升级和拆机改装使用同种专用件。保留原机身、升级框、条件注册和下界合金锻造。
    # 8x/64x 受各机型配置控制，不把可能不存在的倍率设备当作配方输入。
    for source, name, module, interface in [
        ('copper', 'iron', mechanical, enori), ('iron', 'gold', winding, red),
        ('gold', 'culinary', 'smoker', A+'filter'), ('culinary', 'honey', 'honeycomb', tube),
        ('culinary', 'potion', J+'potion_canister', glass), ('gold', 'diamond', charged, diamond),
        ('diamond', 'emerald', green, hot_blue), ('diamond', 'obsidian', hot_void, steel),
        ('obsidian', 'enchantment', 'bookshelf', hot_diamond),
        ('obsidian', 'ender', P+'ender_core', hot_blue), ('ender', 'halitosis', gem, 'dragon_breath'),
        ('obsidian', 'magmatic', plate, tube), ('netherite', 'netherstar', nitro, board),
    ]:
        for key, center in [
            (G+'generators/'+name+'_generator', G+source+'_generator'),
            (G+'upgrades/'+source+'_to_'+name+'_upgrade', 'item_frame'),
        ]:
            old = jar[key]['key']
            grid(key, 'ITM/ICI/BRB', I=old['I'], T=old.get('C', interface), M=module,
                 C=center, B=old.get('B', old.get('E', interface)), R=old['R'])
    return rows
