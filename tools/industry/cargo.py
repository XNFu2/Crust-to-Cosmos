"""航天、采晶和聚合。脚本只处理配方，工作台结果、条件及组件取自现装 JAR。

按 EXPERT_PACK_PROGRESSION §6 从首航倒查，借用 CASES §6 的首机回馈扩建。
LAUNCH_REWORK 的 5×5 工地和四机仍用 65 个壳，直接订单仍为 59/19/30。
6 个显示面板给四机、建造机、充氧器，3 批用气动 PCB 3 块和 IF 塑料 6 片。
首台精密装配机用 1 个电源、3 个物品口。手工做 2 批控制板、1 批电池、
2 批物品板和 1 批电缆，剩 1 块物品板和 10 段电缆。余下 5 个电源、4 个物品口、
8 个流体口全手工补件需再做 8 批控制板。开机做 1 批物品板与 2 批流体板则只需
13 块控制板，可用 2 批精密装配和 1 批手工供给。含首台的过滤模块和压力表从
4、4 减为 3、2。先手做 8 节电池供装配机和轧机，轧出 2 铁薄片后再机装 12 节、
手工 4 节。中型电容从 12 枚减为 8 枚。六个电源口占 12 段电缆，物品板和电池
机装各需另 1 段。机身 5 台基础马达、控制器 2 台、双机的伺服执行器
用 1 台，共 8 台。精密装配机和轧机投产后，最后两台可改用轧片装配省一只铜线圈。
惯性制导组件仍吃两枚跟踪电路，无须先做切割机或飞往月球。
环境科技首矿保留原晶体、黑曜石板、壳和互连件用量。EC 保留首台到终极台的黑铁、
精华和晶素预算。聚合首装与飞龙注入器不吃觉醒物。保留 DE 组件条件和注入等级。
仅对照 JAR 和现有生成数据。运行时标签合并、带数据升级、机器槽位匹配未经实测。
"""
from copy import deepcopy

AR = 'adv_rocketry:'
IE = 'immersiveengineering:'
CT = 'crust_to_cosmos:'
EN = 'envirocore:'
ET = 'envirotech:'
EE = 'enviroenergy:'
EC = 'extendedcrafting:'
DE = 'draconicevolution:'
MC = 'minecraft:'
FILTER_MODULE = 'rftoolsbase:filter_module'
BLANK_ONLY = {AR + name for name in (
    'satellite_id_chip', 'planet_id_chip', 'station_id_chip', 'asteroid_chip',
    'linker', 'item_data_storage', 'ore_scanner',
)} | {FILTER_MODULE}


def ingredient(value):
    if isinstance(value, list):
        return [ingredient(option) for option in value]
    if isinstance(value, dict):
        if value.keys() != {'item'}:
            return deepcopy(value)
        value = value['item']
    if value.startswith('#'):
        return {'tag': value[1:]}
    item = value if ':' in value else AR + value
    if item in BLANK_ONLY:
        # 对照默认组件严格匹配，保留已写入的目标、研究数据和 RFTools 筛选设置。
        return {'type': 'neoforge:components', 'items': item, 'components': {}, 'strict': True}
    return {'item': item}


def build(jar, existing):
    rows = {}

    def original(key):
        if key in rows or key in existing:
            raise ValueError(key)
        rows[key] = deepcopy(jar[key])
        return rows[key]

    def grid(key, pattern, count=None, **parts):
        row = original(key)
        if row['type'] not in ('minecraft:crafting_shaped', 'minecraft:crafting_shapeless',
                               EC+'shaped_ender_crafter', EC+'shaped_flux_crafter'):
            raise ValueError(f'Unsupported grid serializer in {key}')
        if row['type'] == 'minecraft:crafting_shapeless':
            del row['ingredients']
            row['type'] = 'minecraft:crafting_shaped'
        base = row.get('key', {})
        symbols = set(pattern) - {'/', ' '}
        assert parts.keys() <= symbols, key
        row['key'] = {k: ingredient(parts[k] if k in parts else base[k]) for k in sorted(symbols)}
        row['pattern'] = pattern.split('/')
        if count:
            row['result']['count'] = count
        return row

    def legacy(name, pattern, count=None, **parts):
        return grid(AR + 'legacy/' + name, pattern, count, **parts)

    def process(name, *parts, count=None):
        row = original(AR + 'processing/' + name)
        if len(parts) + len(row.get('catalysts', [])) > 4:
            raise ValueError(f'Too many ingredients for one hatch in {name}')
        row['inputs'] = ingredients(parts)
        if count:
            row['outputs'][0]['count'] = count

    def ingredients(parts):
        result = []
        for part in parts:
            item, n = part if isinstance(part, tuple) else (part, 1)
            result.append(dict(ingredient(item), count=n))
        return result

    def assemble(name, result, count, ticks, power, *parts):
        key = CT + 'cargo/' + name
        assert key not in jar and key not in existing and key not in rows and len(parts) <= 4
        rows[key] = {
            'type': AR + 'processing', 'machine': 'precision_assembler',
            'ticks': ticks, 'energy': power, 'inputs': ingredients(parts),
            'outputs': [{'id': result if ':' in result else AR + result, 'count': count}]
        }

    # 投影工具和工地。没有依赖装配机、轧机的首次加工。
    plastic = 'industrialforegoing:plastic'
    pcb = 'pneumaticcraft:printed_circuit_board'
    capacitor = 'powah:capacitor_basic'
    gauge = 'pneumaticcraft:pressure_gauge'
    wire = IE + 'wire_copper'
    goldwire = IE + 'wire_electrum'
    insulation = IE + 'insulating_glass'
    pipe = IE + 'fluid_pipe'
    steel = '#c:plates/steel'
    titanium = '#c:plates/titanium'
    sealed = CT + 'sealed_circuit'
    control = 'control_circuit_board'
    item = 'item_io_circuit_board'
    fluid = 'fluid_io_circuit_board'
    basic = 'basic_circuit'
    advanced = 'advanced_circuit'
    motor = 'block_motor_block'
    shell = 'block_structure_block'
    panel = 'user_interface'
    sensor = 'optical_sensor'
    lens = 'basic_lens'
    cell = 'battery'
    pack = 'advanced_battery'
    fan = 'steel_fan'
    track = 'tracking_circuit'
    ram = 'item_data_storage'
    coil = 'copper_coil'
    legacy('lens', ' g /gQg/ S ', 2, Q=MC+'quartz', S=IE+'plate_silver')
    legacy('opticalsensor', ' L /WgW/ l ', L=lens, W=wire)
    legacy('holoprojector', 'owo/WCW/ p ', W=goldwire, C=sealed)
    legacy('userinterface', 'fgf/PBP/WrW', 2, P=plastic, B=pcb, W=wire)
    legacy('controlcircuitboard', 'rvr/WCW/ p ', 2, C=sealed, W=wire)
    legacy('iocircuitboard', ' W /dCd/ p ', 2, W=FILTER_MODULE, C=control)
    legacy('liquidiocircuitboard', ' P /dCG/ W ', 2, P=plastic, C=control, G=gauge, W=pipe)
    legacy('battery', 'QcQ/pLp/WrW', 4, Q=capacitor, L=IE+'plate_lead', W=wire)
    legacy('advbattery', 'bWb/pCp/bWb', W=goldwire, C=control)
    grid(AR+'energy_cable', 'PPP/WWW/PPP', 12, P=plastic, W=IE+'wirecoil_electrum')
    grid(AR+'fluid_pipe', 'III/GPG/III', 12, I=steel, G=insulation, P=pipe)
    legacy('inputhatch', ' x /CYC/ B ', C=MC+'iron_bars', Y=shell, B=item)
    legacy('outputhatch', ' B /CYC/ x ', C=MC+'iron_bars', Y=shell, B=item)
    legacy('fluidinputhatch', ' x /PYP/ B ', P=pipe, Y=shell, B=fluid)
    legacy('fluidoutputhatch', ' B /PYP/ x ', P=pipe, Y=shell, B=fluid)
    legacy('forgepowerinput', 'WxW/xmx/CxC', W='energy_cable', C=control)
    # 输入与输出可以互转，两方向用料保持一致。
    legacy('fan_steel', 'p p/WrW/p p', 2, W=IE+'wire_steel')
    legacy('coil_copper', 'xxx/xWx/xxx', W=IE+'wirecoil_copper')
    legacy('basicmotor', ' cP/FrP/ cP', P=steel, F=fan)
    legacy('advancedmotor', ' cp/rMp/ cp', M=motor)
    legacy('enhancedmotor', ' cp/rMp/ cp', M='advanced_motor')
    legacy('elitemotor', ' cp/rMp/ cp', M='enhanced_motor')
    legacy('blockconcrete', 'SCS/GBG/SCS', 16, S=MC+'sand', C=MC+'clay_ball',
           B=MC+'water_bucket', G=MC+'gravel')
    legacy('blastbrick', 'BTB/BMB/BTB', 16, B=MC+'bricks', T='thermite', M=MC+'magma_cream')
    legacy('thermite', 'IAI/ P ', 3, I='#c:dusts/iron', A='#c:dusts/aluminum', P=MC+'gunpowder')
    legacy('thermitetorch', ' T / F / S ', 4, T='thermite', F=IE+'hemp_fabric', S=IE+'stick_treated')
    legacy('charcoalbrick', 'CCC/ B /CCC', C=MC+'charcoal', B=MC+'clay_ball')
    legacy('platepress', ' G /PAP/IRI', G='#c:gears/steel', P=steel, A=MC+'piston',
           I=MC+'iron_ingot', R=IE+'component_steel')
    legacy('quartz_crucible', ' a /aba/SaS', S=MC+'nether_brick')
    legacy('sawbladeiron', ' s /sps/WsW', W=IE+'wire_steel')
    legacy('sawblade', 's s/pbp/GPG', P=steel, G='#c:gears/steel')
    legacy('cuttingmachine', 'aba/cde/opo', p='saw_blade_assembly')
    legacy('lathe', 'rsr/abc/pgp', r='#c:rods/steel', g=motor, p=IE+'component_steel')
    legacy('crystallizer', 'ada/ecf/bgb', g='quartz_crucible', a=insulation)
    legacy('precisionlaseretcher', 'psp/abc/rlr', l='lens_block', p=sensor)
    legacy('advstructuremachine', 'xpx/pCp/xpx', C=shell)
    grid(AR+'centrifuge_casing', 'PSP/SFS/PSP', F=fan)
    legacy('centrifuge', 'rsr/abc/pgp', p='centrifuge_casing', r=pipe, g=motor)
    legacy('blockpump', 'psp/aba/iti', i=pipe, t=motor)
    legacy('coalgenerator', 'WaW/SbS/ F ', W=wire, S=steel, F=fan)
    grid(AR+'fuel_generator', 'iri/tgt/imi', i='fluid_pipe', m='advanced_motor')
    legacy('linker', ' x /WyW/ z ', W=wire)
    legacy('monitoringstation', 'coc/sbs/rpr', s=control, r=MC+'repeater')
    legacy('guidancecomputeraccesshatch', ' z /xmx/ I ', I=item)
    legacy('intake', 'rhr/hbh/rFr', F=fan)
    legacy('smallairlockdoor', 'ppp/pIp/pCp', I=insulation, C=control)
    legacy('pipesealer', ' c /csc/ P ', P=plastic)
    legacy('pipesealer_alt', 'PPP/csc/PPP', 4, P=IE+'hemp_fabric')
    legacy('sealdetector', 'tgt/ f /WcW', W=wire)
    legacy('oxygendetection', 'pip/gbf/pcp', g=sensor, p='pipe_sealer')
    legacy('oxygenscrubber', 'bfb/bmb/xtx', x='pipe_sealer')
    legacy('oxygenvent', 'bfb/bmb/PtP', P='fluid_pipe')
    legacy('carbonscrubbercartidge', 'xix/xCx/xix', C='carbon_brick')
    legacy('liquidtank', 'tgt/tCt/tgt', C=fluid)
    legacy('jetpack', 'cpc/lsl/fMf', M=motor, l=fluid)
    legacy('jackhammer', ' pt/imp/diB', B=pack)
    legacy('hovercraft', 'bib/csc/eFe', F='fuel_tank')
    grid(AR+'night_vision_upgrade', 'PGP/LCL/PBP', G=sensor, B=cell)
    grid(AR+'basic_laser_gun', 'PLI/CBI/ WI', W=goldwire, P='lens_block')

    # 四格以内的装配单。首机用手做的口，后续扩建换不同原料、工装或工艺。
    process('controlcircuitboard_prec', pcb, (wire, 2), steel, MC+'quartz', count=6)
    process('iocircuitboard_prec', control, '#c:plates/gold', 'energy_cable', FILTER_MODULE, count=4)
    process('liquidiocircuitboard_prec', control, gauge, 'fluid_pipe', plastic, count=4)
    assemble('cell_bank', cell, 12, 240, 60, ('iron_sheet', 2), (IE+'plate_lead', 2),
             'energy_cable', (capacitor, 2))
    assemble('winding', motor, 2, 360, 100, (coil, 3), (fan, 2), ('steel_sheet', 4), ('#c:rods/steel', 2))
    assemble('sealed_display', panel, 4, 300, 80, pcb, (plastic, 2), (insulation, 2), basic)
    assemble('detectors', sensor, 4, 240, 80, (lens, 3), 'copper_sheet', basic, IE+'electron_tube')
    assemble('rotors', fan, 6, 180, 80, ('steel_sheet', 6), ('#c:rods/steel', 2), '#c:gears/steel')
    process('coil_from_copper_sheets', ('#c:sheets/copper', 8), wire)
    process('elite_motor_upgrade', 'enhanced_motor', '#c:gears/titanium_iridium',
            ('#c:sheets/titanium_iridium', 2), advanced)
    process('advcircuitplate', '#c:ingots/gold', MC+'redstone_block', '#adv_rocketry:silicon_wafers', control)
    # 单输入舱有四格，给可复用的镜片保留一格。
    process('advcircuitplateetcher', ('#c:plates/gold', 2), 'advanced_battery',
            ('#adv_rocketry:silicon_wafers', 4), count=3)
    process('blocklens', '#c:rods/iron', (lens, 3), (MC+'glass', 3), IE+'plate_silver')
    process('dataunit', '#c:dusts/redstone', '#c:gems/emerald', basic, item)
    process('antifogvisor', cell, advanced, 'pipe_sealer', lens)
    process('atmanalyser', pack, advanced, panel, sensor)
    process('beaconfinder', track, 'atmosphere_upgrade', sensor)
    process('bionicleg', 'advanced_motor', advanced, control, 'steel_sheet')
    process('flightspeed', '#c:gems/diamond', advanced, fluid, 'gas_intake')
    process('hoverupgrade', 'steel_fan', basic, control, MC+'redstone_torch')
    process('paddedboots', MC+'feather', advanced, plastic, MC+'leather_boots')

    # 卫星和空间站。芯片只做未编程的空片，绑定仍由机器处理。
    legacy('basicsolarpanel', 'xxx/yLy/zzz', L=lens, x=wire)
    legacy('largesolarpanel', 'PPP/WCW/PPP', P='basic_satellite_solar_panel', W=goldwire, C=control)
    legacy('solarpanel', 'rrr/gbg/ppp', r='basic_satellite_solar_panel', g=wire)
    legacy('solararray', 'rur/gbg/rir', g=insulation, i=control)
    legacy('solararraypanel', 'ppp/WsW/ppp', 6, W='energy_cable')
    legacy('solargenerator', ' C /BPB/ O ', C='solar_cell', B=cell, P=control, O='block_energy_output_block')
    legacy('satellitebuilder', 'dht/cbc/mas', m='advanced_motor', h='block_item_input_block')
    legacy('satellitecontrolcenter', 'oso/cbc/rpr', r=item, p=pack)
    legacy('satellitebay', ' x /xmx/ I ', I=item)
    legacy('satelliteidchip', ' B /WPW', B=basic, W=goldwire, P=plastic)
    legacy('planetidchip', 'BCB/ S ', B=basic, C=control, S='satellite_id_chip')
    legacy('asteroidchip', ' A /DTW', A=item, D=ram, T=track, W=goldwire)
    legacy('databus', ' m /WcW/ I ', W='energy_cable', I=item)
    legacy('planetanalyser', 'tst/pbp/cpc', p=ram)
    grid(AR+'observatory_auto_programmer', ' t /dcd/ I ', I=item)
    legacy('compositionsensor', 'owo/rpr/ L ', L='lens_block')
    legacy('massdetector', 'owo/rpr/ C ', C='gold_coil')
    legacy('microwavetransmitter', 'owo/rpr/ C ', C='aluminum_coil')
    legacy('microwavereciever', 'ggg/tbc/aoa', g='energy_cable', o='microwave_transmitter')
    grid(AR+'horizon_satellite_module', 'PLP/CNC/PLP', C='mass_detector')
    legacy('beacon', ' c /dbt/scs', d=sensor)
    legacy('biomescanner', 'plp/bsb/pIp', I=panel, b=pack)
    legacy('orescanner', 'ial/bgb/ S ', S=sensor, b=pack)
    legacy('oremapper', ' r /sDs/cwc', D=ram)
    legacy('planetholoselector', 'cpc/lbl/coc', p='item_holoprojector', l=panel)
    legacy('railgun', ' t /abc/ded', e='gold_coil', d='advanced_motor')
    legacy('landingpad', ' C /TWG/ C ', C='concrete', T=track, W='monitoring_station', G=control)
    legacy('rocketloader', ' T /CHC', T=track, C='item_conduit', H='block_item_input_block')
    legacy('rocketunloader', 'CHC/ T ', T=track, C='item_conduit', H='block_item_output_block')
    legacy('rocketfluidloader', ' T /CHC', T=track, C='fluid_pipe', H='block_fluid_input_block')
    legacy('rocketfluidunloader', 'CHC/ T ', T=track, C='fluid_pipe', H='block_fluid_output_block')
    legacy('deployablerocketbuilder', 'gdg/dad/rCr', C='block_advanced_structure_block')
    legacy('spacestationidchip', ' L /BCB', L='linker', B=basic, C=ram)
    legacy('stationmarker', ' T /PHP/ B ', T=track, H='satellite_hatch', P='pipe_sealer', B=pack)
    legacy('altitudecontroller', ' U /BCB/ M ', U=panel, C=shell, B=basic, M='advanced_motor')
    legacy('orientationcontroller', ' U /SCS/ M ', U=panel, S=sensor, C=shell, M=MC+'compass')
    legacy('gravitycontroller', ' P /BCB/ R ', P=MC+'piston', C=shell, B='gold_coil', R=MC+'redstone_block')
    legacy('spaceelevatorcontroller', ' d /aba/cMc', M='enhanced_motor')
    # 站卡写入航线后仍与空片同 ID。电梯和传送装置都改用不存航线的惯性制导组件。
    process('elevatorchip', CT+'inertial_unit', track, advanced, item)
    legacy('gravitymachine', 'sds/sws/ G ', G='station_gravity_controller')
    legacy('spacelaser', 'ata/bec/gpg', b=pack, p='lens_block')
    legacy('forcefieldprojector', ' c /pdp/psp', c='gold_coil', s='lens_block')
    legacy('terraformer', 'gdg/lac/gbg', c='atmosphere_detector', l='oxygen_vent', b=pack)
    legacy('blackholegenerator', 'bgb/pcp/msm', g='horizon_satellite_module', m='elite_motor')
    process('nuclearcore', 'block_advanced_structure_block', advanced,
            ('#c:sheets/titanium', 8), ('#c:gems/dilithium', 32))
    process('biomechanger', 'composition_sensor', '#c:rods/titanium', advanced, ('#adv_rocketry:silicon_wafers', 2))
    process('biomechangerremote', pack, advanced, panel, track)

    # 采晶首机的物料留在地面。只接原有互连件，保留装配机返降与 NBT 处理。
    def env(path, pattern, **parts):
        return grid(EN+path, pattern, **parts)

    diode = EN+'laser_diode'
    flash = EN+'flash_memory'
    env('items/ct_cpu', 'gcg/WlW/gcg', W=control)
    env('items/ct_volatile_memory', 'iri/WlW/iri', W=goldwire)
    env('items/ct_flash_memory', 'iri/CvC/iri', C=item)
    env('items/ct_diode', 'GLG/WRW/CCC', L=lens, W=goldwire)
    env('items/ct_rgb_controller', 'pdp/pcp/pmp', p=EN+'redstone_imbued_obsidian_plate')
    env('blocks/components/laser_core', 'pip/iLi/pip', i=steel, L=lens)
    env('blocks/components/laser_lens_holder', ' c /iLi/ c ', L=lens)
    env('blocks/components/structure_panel', 'gpg/pqp/WpW', W=goldwire)
    env('blocks/components/clear_structure_panel', 'gpg/pqp/gpg', q=insulation)
    env('blocks/machines/assembler', 'vcf/PIP/ppp', P=motor)
    env('blocks/machines/memory_programmer', 'vcF/pIp/ppp', F=flash)
    env('blocks/modifier/null_modifier', 'iGi/GIG/iGi', i=wire, G=insulation)
    env('blocks/io/null_io', 'grg/rIr/grg', r=wire, g=goldwire)
    env('blocks/io/item_output', 'iBi/iIi/iHi', B=item)
    grid(ET+'block/ct_lens', ' G /GLG/ G ', L=lens)
    grid(ET+'block/ct_lens_grinder', 'i i/iPi/ici', P='saw_blade_assembly', i=steel)
    grid(EE+'block/lightning/ct_rod', 'ici/WcW/ici', W='energy_cable')
    grid(EE+'block/lightning/ct_insulated_rod', ' p /plp/ p ', p=insulation)
    grid(EE+'block/lightning/ct_litherite', 'IRI/lBl/lCl', C=control)
    grid(EE+'block/solar_cell/ct_litherite', ' g /www/cSc', g='basic_satellite_solar_panel')
    grid(EE+'block/solar/litherite', 'cCc/CLC/cCc', c=diode)
    # 保留每阶晶体、前一控制器与采矿光路。后四阶让升级继承累积的航天工艺。
    for tier, component in [('pladium', 'lens_block'), ('ionite', 'precision_laser_etcher'),
                            ('aethium', 'mass_detector'), ('nanorite', CT+'guidance_array'),
                            ('xerothium', CT+'drive_chamber')]:
        grid(ET+'block/void_miner/ct_'+tier, 'CDC/XMX/CLC', X=component)

    # 扩展合成。黑铁、流明精华与主体用量不变，条件从原方继承。
    def ext(path, pattern, **parts):
        return grid(EC+path, pattern, **parts)

    slate = EC+'black_iron_slate'
    glow = EC+'luminessence'
    ext('basic_component', ' L /ISI/ W ', L=glow, I='#c:ingots/iron', S=slate, W=wire)
    ext('advanced_component', ' L /GSG/ W ', L=glow, G='#c:ingots/gold', S=slate, W=goldwire)
    ext('elite_component', ' L /DSD/ C ', L=glow, D='#c:gems/diamond', S=slate, C=basic)
    ext('ultimate_component', ' L /ESE/ C ', L=glow, E='#c:gems/emerald', S=slate, C=advanced)
    ext('crystaltine_component', ' L /CSC/ R ', L=glow, C=EC+'crystaltine_ingot', S=slate, R=ram)
    ext('basic_catalyst', 'WCW/CIC/ C ', W=IE+'wire_steel')
    ext('advanced_catalyst', ' C /CIC/WCW', W=control)
    ext('elite_catalyst', 'LC /CIC/ CL', L=diode)
    ext('basic_table', 'BAB/CIC/BSB', I=shell)
    ext('frame', 'IGI/GSG/IGI', G=insulation)
    ext('pedestal', ' L / I /IBI', L=EC+'frame')
    ext('crafting_core', 'CAC/BIB/CSC', C=control, S=EC+'basic_catalyst')
    ext('compressor', 'CBC/AIA/CSC', C=MC+'piston', S='plate_press')
    ext('ender_ingot', ' P /WIS', I='#c:ingots/iron', P='#c:ender_pearls', W=wire, S=MC+'quartz')
    ext('redstone_ingot', ' R /WIW', R='#c:dusts/redstone', W=wire, I='#c:ingots/iron')
    ext('ender_component', ' L /ISI/ P ', L=glow, I=EC+'ender_ingot', S=slate, P='linker')
    ext('redstone_component', ' L /ISI/ C ', L=glow, I=EC+'redstone_ingot', S=slate, C=control)
    ext('ender_catalyst', ' C /CIC/PCP', P=MC+'chorus_fruit')
    ext('redstone_catalyst', 'WCW/CIC/ C ', W=MC+'repeater')
    ext('ender_crafter', 'EEE/ICI/IAI', A=EC+'ender_catalyst')
    ext('ender_alternator', ' E / W /III', W=EC+'ender_component')
    ext('flux_crafter', 'EEE/ICI/IAI', A=EC+'redstone_catalyst')
    ext('flux_alternator', ' E / W /III', W=EC+'redstone_component')
    ext('ender_star', 'WEW/ESE/ E ', W=MC+'popped_chorus_fruit')
    ext('flux_star', ' E /ESE/WEW', W=IE+'wirecoil_electrum')
    ext('enhanced_ender_ingot', ' E /ESE/WEW', W='satellite_id_chip')
    ext('enhanced_redstone_ingot', 'WEW/ESE/ E ', W='energy_cable')
    ext('auto_flux_crafter', 'BSB/CTC/BFB', F=EC+'flux_alternator')
    ext('auto_ender_crafter', 'BSB/CTC/BFB', F=EC+'ender_alternator')

    # 龙能分配、聚变供料、反应堆和便携模组。保留注入器初装用量与前置。
    def machine(path, pattern, **parts):
        grid(DE+'machines/'+path, pattern, **parts)

    relay = DE+'basic_relay_crystal'
    machine('potentiometer', ' A /BCB/DWD', W=control)
    machine('generator', 'ABA/BCB/ADA', C='coal_generator')
    machine('particle_generator', 'ABA/BCB/AWA', W='gold_coil')
    machine('energy_core_stabilizer', 'A A/WBW/A A', W='energy_cable')
    machine('energy_core', 'AWA/BCB/AWA', W=DE+'energy_core_stabilizer')
    machine('energy_pylon', 'ABA/CDC/AEA', B=sensor, C=relay)
    machine('energy_transfuser', 'ABA/CDC/ACA', D=DE+'energy_pylon')
    machine('basic_relay_crystal', ' A /ABA/WAW', W=goldwire)
    machine('basic_wireless_crystal', 'ABA/CDC/ABA', A='linker')
    machine('wyvern_relay_crystal', 'ABA/BCB/ABW', W='microwave_transmitter')
    machine('wyvern_wireless_crystal', 'ABA/CDC/ABA', A='satellite_id_chip')
    machine('draconic_wireless_crystal', 'ABA/CDC/ABA', A='planet_id_chip')
    machine('grinder', 'ABA/CDC/AEA', A='saw_blade_assembly')
    machine('reactor_prt_out_rotor', ' F /AAA/BCC', F=fan)
    machine('reactor_prt_in_rotor', ' W /AAA/BCC', W='titanium_coil')
    machine('reactor_prt_rotor_full', 'MAB/CDD/ AB', M='elite_motor')
    machine('reactor_prt_stab_frame', 'AAA/BCS/AAA', S=DE+'energy_core_stabilizer')
    machine('reactor_prt_focus_ring', 'ABA/CBC/ABA', A='lens_block')
    grid(DE+'flux_gate', 'ABA/CDC/AEA', A='energy_cable')
    grid(DE+'fluid_gate', 'ABA/CDC/AEA', A='fluid_pipe')
    grid(DE+'entity_detector', 'ABA/CDC/EFE', B=sensor, C=control)
    grid(DE+'entity_detector_advanced', 'ABA/CDC/EFE', C='composition_sensor')
    grid(DE+'tools/crystal_binder', ' AB/ CA/D W', W='linker')
    grid(DE+'tools/magnet', 'A A/B B/CDC', C=coil)
    grid(DE+'tools/advanced_magnet', 'A A/B B/CDC', B='gold_coil')
    grid(DE+'tools/dislocator', 'ABA/BCB/AWA', W=track)
    original(DE+'tools/advanced_dislocator')['ingredients'][0]['ingredient'] = ingredient('planet_id_chip')
    grid(DE+'dislocation_inhibitor', 'AAA/BCB/AAA', B='titanium_coil')
    grid(DE+'dislocator_pedestal', ' A / B /CDC', B=EC+'pedestal')
    grid(DE+'dislocator_receptacle', 'ABA/WCW/A A', W=CT+'inertial_unit')
    grid(DE+'components/wyvern_energy_core', 'ABA/BCB/ABA', B=pack)
    grid(DE+'components/draconic_energy_core', 'ABA/BCB/AWA', W=DE+'energy_core_stabilizer')
    grid(DE+'components/chaotic_energy_core', 'ABA/BCB/AWA', W=DE+'reactor_prt_focus_ring')
    grid(DE+'modules/module_core', 'IRI/GDG/IRI', R=basic, I=steel)

    # 保留药水及其它带组件的原料，特殊功能接对应的航天系统。
    def addon(name, pattern, subsystem):
        grid(DE+'modules/item_'+name, pattern, X=subsystem)

    addon('draconium_energy', '###/ABA/#X#', pack)
    addon('draconium_damage', 'XPG/ABA/GPX', 'iron_saw_blade')
    addon('draconium_speed', 'XP#/ABA/#PX', motor)
    addon('draconium_jump', 'XPD/ABA/DPX', MC+'sticky_piston')
    addon('draconium_auto_feed', 'XC#/ABA/#DX', item)
    addon('draconium_aoe', '#I#/ABA/XIX', 'saw_blade_assembly')
    addon('wyvern_shield_control', 'XC#/ABA/#DX', 'force_field_projector')
    addon('wyvern_shield_recovery', '#I#/XBX/#I#', relay)
    addon('wyvern_shield_capacity', '#I#/XBX/#I#', pack)
    addon('wyvern_night_vision', 'XP#/ABA/#PX', sensor)
    addon('wyvern_mining_stability', '#C#/ABA/XDX', 'advanced_motor')
    addon('wyvern_energy_link', '#E#/WMW/XCX', 'microwave_transmitter')
    addon('wyvern_tree_harvest', '#A#/CMC/XAX', 'saw_blade_assembly')
    addon('wyvern_flight', '#C#/ABA/XDX', 'rocket_motor')
    addon('wyvern_junk_filter', '#C#/ABA/#X#', item)
    addon('wyvern_hill_step', 'XCX/ABA/D#D', 'legs_upgrade')
    addon('wyvern_aqua_adapt', 'XCX/ABA/#D#', 'atmosphere_upgrade')
    addon('wyvern_proj_accuracy', 'XPX/ABA/#C#', track)
    addon('wyvern_proj_velocity', 'XPX/ABA/#C#', 'gold_coil')
    addon('wyvern_proj_damage', 'XPX/ABA/#C#', 'thermite')
    addon('wyvern_proj_grav_comp', 'XPX/ABA/#C#', 'mass_detector')
    addon('wyvern_proj_penetration', 'XPX/ABA/#C#', 'lens_block')
    addon('wyvern_auto_fire', 'XPX/ABA/#C#', control)
    addon('wyvern_ender_collection', 'XCX/IMI/#W#', 'linker')
    return rows
