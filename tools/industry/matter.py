"""超能物质 0.9.3。python -B tools/industry_build.py matter

从装好的刻录机算起，两个 Mk2 可做一对 ME 转换矩阵，再把其中一件装成
集成矩阵。给机壳和控制器各交一件，不把控制器占用的矩阵重复算作库存。
四套按小批做要八个 Mk2。高速线做八个转换矩阵再装四件用六个 Mk2，
另供 500 mB 红石酸和 500 mB 酚醛树脂，辅件换型见下方两组装配。
四档电路、复制机见 device_policy，复制清单及遗迹见 data/matteroverdrive。
"""
from copy import deepcopy
import json
import tomllib

from ground_check import FALSE, ROOT as MINECRAFT, require
from route_scan import ends

MO = 'matteroverdrive:'
IE = 'immersiveengineering:'
CT = 'crust_to_cosmos:'
ORI = 'oritech:'
MEK = 'mekanism:'
MC = 'minecraft:'
ROOT = CT + 'matter/'


def ingredient(name):
    if isinstance(name, dict):
        return name
    if name.startswith('#'):
        return {'tag': name[1:]}
    return {'item': name if ':' in name else MO + name}


def parts(inputs):
    return [dict(basePredicate=ingredient(item), count=count) for item, count in inputs]


def check_sources():
    """配方以外的入口同样会影响投产顺序。只读，不替玩家重设配置。"""
    config = MINECRAFT / 'config/matteroverdrive/matteroverdrive.common.toml'
    options = tomllib.loads(config.read_text('utf8'))['matter_values']
    for key in ('useDefaultGenerators', 'postDefaultGeneratorEvent', 'postSpecialGeneratorEvent'):
        require(options[key] is False, 'Matter value generation enabled: ' + key)
    data = MINECRAFT / 'kubejs/data/matteroverdrive'
    values = json.loads((data / 'matter/values.json').read_text('utf8'))
    parts = ('industrial_glass vent_closed vent_open decorative.beams decorative.coils '
             'decorative.carbon_fiber_plate tritanium_lamp tritanium_rail '
             'tritanium_plate_stripe stripes white_plate')
    require(values == {MO + name: 8 for name in parts.split()}, 'Review spare part exchange')
    drops = json.loads((data / 'loot_table/chests/crashed_ship.json').read_text('utf8'))
    names = {entry['name'] for pool in drops['pools'] for entry in pool['entries']}
    blocked = {'isolinear_circuit_tier' + str(i) for i in range(1, 5)}
    blocked.update(('me_conversion_matrix', 'integration_matrix', 'h_compensator'))
    require(not names.intersection(MO + name for name in blocked), 'Review crashed ship loot')
    for key, machines in [('cargo_ship', ['transporter']),
                          ('crash_landing', ['matter_replicator', 'matter_analyzer', 'pattern_storage', 'star_map'])]:
        file = data / ('worldgen/processor_list/' + key + '_crates.json')
        processors = json.loads(file.read_text('utf8'))['processors']
        replaced = {rule['input_predicate']['block'] for proc in processors
                    if proc['processor_type'] == MC + 'rule' for rule in proc['rules']}
        require(replaced == {MO + name for name in machines}, 'Review salvage machines: ' + key)


def build(jar, existing):
    check_sources()
    rows = {}

    def put(key, recipe):
        require(key not in rows and key not in existing, 'Duplicate matter order ' + key)
        require(key in jar if key.startswith(MO) else key not in jar, 'Review source ' + key)
        rows[key] = recipe

    def craft(name, pattern, **symbols):
        key = MO + name
        src = deepcopy(jar[key])
        require(src['type'] == MC + 'crafting_shaped', 'Changed crafting recipe ' + key)
        used = set(pattern) - {'/', ' '}
        require(symbols.keys() <= used, 'Unused symbol ' + key)
        src['pattern'] = pattern.split('/')
        src['key'] = {s: ingredient(symbols[s]) if s in symbols else src['key'][s]
                      for s in sorted(used)}
        put(key, src)

    def assembler(name, *items):
        require(len(items) == 4, 'Oritech assembler slots ' + name)
        put(MO + name, dict(type=ORI + 'assembler', ingredients=[ingredient(x) for x in items],
                            results=[jar[MO + name]['result']], time=120))

    def blueprint(name, count, inputs):
        require(jar[MO + name]['result']['id'] == MO + name, 'Review output ' + name)
        put(MO + name, dict(type=IE + 'blueprint', category='ctc_orbital', inputs=parts(inputs),
                            result=dict(id=MO + name, count=count)))

    def batch(name, count, fluid, inputs, energy=96000, ticks=200):
        # 单次最多六种固体。按八并行、四倍速和单口 64 kFE/t 复核。
        require(1 <= len(inputs) <= 6 and len(dict(inputs)) == len(inputs)
                and all(1 <= n <= 8 for _, n in inputs), 'Check input capacity ' + name)
        require(count * 8 <= 64 and energy * 8 <= 64000 * max(10, ticks // 4),
                'Check output or power capacity ' + name)
        put(ROOT + 'precision/' + name, dict(type=CT + 'precision_assembly', blueprint='ctc_orbital',
            inputs=parts(inputs), outputs=[dict(id=MO + name, count=count)],
            fluid_input=dict(fluid=IE + fluid, amount=500), time=ticks, energy=energy))

    plate, ingot, crystal = 'tritanium_plate', 'tritanium_ingot', '#c:gems/dilithium'
    steel, copper, electrum = '#c:plates/steel', '#c:wires/copper', IE + 'wire_electrum'
    contact, seal, board = CT + 'pressed_contact', CT + 'pressure_seal', CT + 'avionics_board'
    servo, osmium, parallel = CT + 'servo_actuator', CT + 'osmium_contact', CT + 'parallel_processor'
    fibre, coil, processor = ORI + 'carbon_fibre_strands', ORI + 'magnetic_coil', ORI + 'processing_unit'
    logic, calc, eng = 'ae2:logic_processor', 'ae2:calculation_processor', 'ae2:engineering_processor'
    mk1, mk2, mk3, mk4 = ['isolinear_circuit_tier' + str(n) for n in range(1, 5)]
    magnet, casing, hull = 's_magnet', 'machine_casing', 'machine_hull'
    glass, vent, field = 'industrial_glass', 'vent_closed', 'forcefield_emitter'
    matrix, integration, compensator = 'me_conversion_matrix', 'integration_matrix', 'h_compensator'
    # 网络硬盘、物质容器、电池等有内容物的部件只收默认栈。
    def empty(name):
        return dict(type='neoforge:components', items=MO + name, components={}, strict=True)

    # 三钛合金矿掉粉。保留原熔炼、时运和精准采集，二阶段可用钛替代勘矿。
    put(MO + plate, dict(type=MC + 'crafting_shapeless', category='misc',
        ingredients=[ingredient(ingot), ingredient(ingot),
                     [ingredient(IE + 'hammer'), ingredient('immersivegeology:hammer_stainless_steel')]],
        result=dict(id=MO + plate, count=1)))
    put(ROOT + 'press/tritanium', dict(type=IE + 'metal_press', input=ingredient(ingot),
        mold=IE + 'mold_plate', energy=3200, result=dict(id=MO + plate, count=1)))
    put(ROOT + 'alloy/tritanium', dict(type='enderio:alloy_smelting', energy=24000, experience=0.0,
        inputs=[ingredient(item) | {'count': n} for item, n in
                [('#c:ingots/titanium', 2), ('#c:ingots/steel', 1), (crystal, 1)]],
        output=dict(id=MO + ingot, count=3)))
    # 本包的锂伟晶岩脉只替换石头，未投放原模组的深层变种。
    put(ROOT + 'enrich/dilithium_ore', dict(type=MEK + 'enriching',
        input=dict(item=MO + 'dilithium_ore', count=1), output=dict(id=MO + 'dilithium_crystal', count=2)))
    craft('tritanium_crate', ' T /PCP/ T ', P=plate, T='#c:rods/iron', C=MC + 'chest')
    craft('tritanium_wrench', 'P P/ W / T ', P=plate, W='#minecraft:wool')
    craft('industrial_glass', ' T /TMT/ T ', M=plate, T=MC + 'glass')
    craft('decorative_vent_closed', ' P /TRT/ P ', P=plate, R='#c:rods/iron')
    # 结构板、玻璃和通风口进入量产工单。调剂清单的备件不再拆回锭或电路。
    craft('machine_hull', ' P /SVS/ P ', P=plate, S=steel, V=vent)
    assembler('s_magnet', plate, processor, coil, 'enderio:pulsating_alloy_ingot')
    craft('machine_casing', ' W /SMS/ C ', W=copper, S=seal, M=hull, C=contact)
    craft('battery_regular', ' C /TDT/ W ', C='enderio:basic_capacitor', W=copper)
    craft('hc_battery', ' P /WBW/ M ', B=empty('battery_regular'), W=electrum, M=magnet)
    craft('inscriber', 'GSG/TCT/AMB', G=glass, S=servo, C=mk1, A=magnet, B=board)
    craft('forcefield_emitter', 'CGC/IDI/P1P', I=IE + 'insulating_glass', G=glass)
    craft('h_compensator', ' G /MIF/DCD', G=glass, I=CT + 'inertial_unit', F=field, C=mk2)
    craft('holo_sign', 'GGG/WCW/ P ', W=copper, G=glass)
    put(MO + 'data_pad', dict(type=MC + 'crafting_shapeless', category='misc',
        ingredients=[ingredient(item) for item in (mk1, MC + 'book', glass, plate)],
        result=jar[MO + 'data_pad']['result']))

    # 首批用深空零件蓝图，不消耗此次交货以后才造得出的设备。连续装配时
    # 换用脉冲水晶和运算处理器，断液后不会命中同一套普通蓝图原料。
    blueprint(matrix, 2, [(mk2, 1), (magnet, 2), (glass, 2), (osmium, 2),
                          (crystal, 1), (ORI + 'enderic_compound', 1)])
    batch(matrix, 8, 'redstone_acid', [(mk2, 3), (magnet, 6), (glass, 8), (osmium, 6),
                                        (crystal, 3), ('enderio:pulsating_crystal', 2)])
    blueprint(integration, 1, [(matrix, 1), (mk2, 1), (casing, 1), (field, 1), (logic, 1), (seal, 1)])
    batch(integration, 4, 'phenolic_resin', [(matrix, 4), (mk2, 3), (casing, 4), (field, 4),
                                            (calc, 3), (seal, 3)], 144000, 240)
    batch(magnet, 8, 'redstone_acid', [(plate, 2), (processor, 1), (coil, 2), (osmium, 1),
                                       ('enderio:pulsating_alloy_ingot', 2)])
    batch(casing, 4, 'phenolic_resin', [(hull, 4), (seal, 6), (copper, 4), (contact, 3), (fibre, 2)])
    batch(field, 4, 'redstone_acid', [(mk1, 3), (glass, 4), (magnet, 6), (crystal, 3),
                                       (IE + 'insulating_glass', 6), (plate, 6)])
    batch(compensator, 4, 'phenolic_resin', [(casing, 4), (CT + 'inertial_unit', 3), (field, 3),
                                             (crystal, 6), (glass, 4), (mk2, 3)], 160000, 240)

    # 物质与样本分开输送。分析仪和分解机要到 Mk3，复制机另收终极控制电路。
    craft('matter_container', 'TMT/PGP', P=plate, G=glass)
    craft('matter_pipe', ' G /IMI/ G ', G=glass, I=IE + 'fluid_pipe')
    craft('heavy_matter_pipe', 'CMC/TPT/CMC', P=seal, C='matter_conduit_regular')
    craft('network_pipe', 'IGI/WCW/IGI', G=glass, W=copper)
    craft('network_flash_drive', ' W /PCP', W=electrum, P='industrialforegoing:plastic')
    craft('pattern_drive', ' E /RMR/ C ', E='ae2:cell_component_1k', R=electrum)
    craft('network_switch', ' G /CDC/ M ', G=glass, C=logic, D=empty('network_flash_drive'))
    craft('pattern_monitor', ' H /1N1/ F ', F=empty('network_flash_drive'), **{'1': mk2})
    craft('pattern_storage', 'G3G/TCT/2M1', G=glass, C='ae2:chest', T=plate)
    craft('matter_scanner', 'GLG/WDW/ P ', G=glass, L=ORI + 'enderic_lens', W=electrum, P=plate)
    craft('matter_analyzer', ' L /PMF/ONO', L=mk3, P=empty('pattern_drive'), F=empty('network_flash_drive'), O=eng)
    craft('block_decomposer', 'TCT/SVS/NTM', V=vent, S=servo)
    craft('matter_recycler', 'TVT/1P2/NTM', V=vent, P=servo)
    craft('security_protocol', 'PP/CL', P=MC + 'paper', C=mk1, L=logic)
    craft('transport_flash_drive', ' I /RCR/ I ', I=plate, R=electrum, C=mk2)
    craft('transporter', 'TGT/CMC/NBH', G=field, C=mk3, B=empty('battery_highcapacity'))
    craft('pylon', 'TST/SCS/TST', C=integration)
    craft('star_map', ' S /CFC/GMR', C=mk3, G=glass, R=parallel)
    craft('solar_panel', 'CGC/GQG/KMK', C='powah:steel_energized', G=glass, Q=magnet)

    # 升级、引力与聚变。控制器要求裂变产物，高速升级和加速器要求终极电路。
    craft('upgrade_base', ' W / C / T ', W=copper)
    craft('upgrade_1', ' R /GUG/ E ', R=servo, E=mk2, G=contact)
    craft('upgrade_2', ' B /RUR/ C ', B=empty('battery_regular'), R=copper, C=processor)
    craft('upgrade_3', ' D /RUR/ G ', D=logic, R=glass, G=magnet)
    craft('upgrade_4', ' E /RUR/ G ', E=ORI + 'enderic_lens', R=electrum, G=mk2)
    craft('upgrade_5', ' G /RUR/ B ', B=empty('battery_highcapacity'), R=electrum, G=plate)
    put(MO + 'upgrade_6', dict(type=MC + 'crafting_shapeless', category='misc',
        ingredients=[ingredient(item) for item in ('upgrade_speed', mk4, parallel, crystal, MC + 'nether_star')],
        result=jar[MO + 'upgrade_6']['result']))
    craft('upgrade_7', ' C /MUM/ T ', C=empty('matter_container_regular'), T=seal)
    craft('upgrade_8', ' F /WUW/ F ', F=fibre)
    craft('spacetime_accelerator', 'THT/DCD/THT', C=mk4, D=matrix)
    craft('spacetime_equalizer', ' M /EHE/ M ', E=seal)
    craft('gravitational_stabilizer', ' H /TST/CMC', C=field)
    craft('fusion_reactor_coil', 'TMT/MVM/CMC', C=mk2, V=vent)
    craft('fusion_reactor_io', 'TGT/CVC/TGT', G=electrum, C=mk2, V='matter_conduit_heavy')
    craft('fusion_reactor_controller', 'CHC/2M3/CTC', M=CT + 'isotope_matrix', T=integration,
          **{'2': mk4, '3': parallel})

    # 远征携行装备。首件无需随机掉落，改造仿生人是独立选项。
    craft('plasma_core', 'GI /MCM/ IG', G=glass, I=plate, C=empty('matter_container_regular'))
    craft('weapon_handle', 'TWT/I I/I I', I='#c:rods/steel', W=IE + 'hemp_fabric')
    craft('weapon_receiver', 'IRT/ M /IIT', M=magnet, I=steel, R=servo)
    craft('weapon_station', ' V /GFR/CMB', G=glass, V=vent, B=empty('battery_regular'), R=servo)
    craft('omni_tool', 'IFC/SPI/ BH', I=plate, B=empty('battery_regular'))
    craft('phaser', 'IGI/IPH/WCW', I=plate, G=glass, W=fibre)
    craft('phaser_rifle', 'III/SPC/WHB', I=steel, B=empty('battery_regular'), W=fibre)
    craft('ion_sniper', 'ICI/SPP/ HB', I=ORI + 'enderic_lens', B=empty('battery_regular'))
    craft('plasma_shotgun', 'SP /ICH/SPB', I=plate, B=empty('battery_regular'))
    craft('sniper_scope', 'GFG/ICI', I=plate, G=ORI + 'enderic_lens')
    craft('block_charger', ' F /EDR/BMB', E=field, D=integration, R=logic, B=empty('battery_highcapacity'))
    craft('android_station', 'THA/2F3/GMR', G=matrix, R=servo)
    craft('contract_market', ' T /GEG/ M ', G=contact)

    # 原生注册的专用品不能被其他脚本或兼容配方直接送出。
    for product in (matrix, integration):
        sources = {key for key, row in (jar | existing | rows).items()
                   if row.get('neoforge:conditions') != FALSE and MO + product in ends(row)[1]}
        require(sources == {MO + product, ROOT + 'precision/' + product},
                'Review matrix alternatives ' + str(sources))
    return rows
