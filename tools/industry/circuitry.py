"""地面红石、仪表和充电接口。python -B tools/industry_build.py circuitry

首个活塞同时服务畜力压榨机和 IE 冲压机。铁机械零件能手作，铜线可用剪线钳取得。
不收触片、钢或电动元件。Terralith 同产物和 AA 黏性活塞保留原 ID，转作成对生产。
比较两只活塞，逐件需 2 铁机械零件、6 木板、4 石材、4 铜线、2 红石。合做仍用 2 零件，
另用 3 木板、3 石材、1 继电器。把继电器按整批展开时另计 2 铜线、2 铁板、1 红石，
余下三只可供投掷器、发射器和侦测器各一对。机器投产后用不同的批量配方。

红石火把保留直接制作。More Red 平滑石板可从平滑石台阶切出，不需先有红合金。
一批 12 片，手做 4 个比较器和 2 个中继器正好用完，另用 16 支火把、6 铜线、
4 石英和 2 红石。精密线批产信号件才要求红合金线，不回锁地面仪表或首个充电站。
"""
from copy import deepcopy

from ground_check import FALSE
from industry.solar import ingredient


def build(jar, existing):
    rows = {}
    ctc, ie = 'crust_to_cosmos:', 'immersiveengineering:'
    copper, iron = '#c:wires/copper', '#c:plates/iron'
    contact, relay = ctc+'pressed_contact', ctc+'electromechanical_relay'
    mech, glass = ie+'component_iron', ie+'insulating_glass'
    signal, blank = 'morered:red_alloy_wire', 'morered:stone_plate'
    quartz, stone = '#c:gems/quartz', '#minecraft:stone_crafting_materials'
    rope, slime = 'farmersdelight:rope', '#c:slime_balls'
    planks, torch = '#minecraft:planks', 'redstone_torch'

    def edit(key, serializer):
        if key in existing or key in rows or jar[key]['type'] != serializer:
            raise ValueError('Invalid circuitry recipe ' + key)
        rows[key] = deepcopy(jar[key])
        return rows[key]

    def grid(key, cells, count=1, **parts):
        row = edit(key if ':' in key else 'minecraft:'+key, 'minecraft:crafting_shaped')
        row['pattern'] = cells.split('/')
        row['key'] = {letter: ingredient(part) for letter, part in parts.items()}
        row['result']['count'] = count

    def precision(name, product, count, *costs, fluid='phenolic_resin', mb=250):
        key = ctc+'circuitry/'+name
        if key in rows or key in existing or key in jar:
            raise ValueError(key)
        rows[key] = {
            'type': ctc+'precision_assembly', 'blueprint': 'components',
            'inputs': [{'basePredicate': ingredient(item), 'count': n} for item, n in costs],
            'fluid_input': {'fluid': ie+fluid, 'amount': mb},
            'outputs': [{'id': ingredient(product)['item'], 'count': count}],
            'energy': 32000, 'time': 128
        }

    # 手工先做第一只，再用继电器或绳索共用一副机构。石材统一兼容原有标签。
    grid('piston', 'PPP/SMS/WRW', P=planks, S=stone, M=mech, W=copper, R='redstone')
    grid('terralith:piston_alt', 'PPP/MLM/SSS', 2, P=planks, S=stone, M=mech, L=relay)
    grid('sticky_piston', ' S /TPT', S=slime, T='string', P='piston')
    grid('actuallyadditions:tagged_sticky_piston', 'S S/PRP', 2, P='piston', R=rope, S=slime)
    grid('dropper', 'SSS/W W/SRS', S=stone, W=copper, R='redstone')
    grid('terralith:dropper_alt', 'SSS/WLW/SSS', 2, S=stone, W=copper, L=relay)
    grid('dispenser', ' B /WDW', B='bow', W=copper, D='dropper')
    grid('terralith:dispenser_alt', 'TRT/DLD/TRT', 2, T='stick', R=rope, D='dropper', L=relay)

    grid('repeater', 'TRT/PWP', T=torch, R='redstone', P=blank, W=copper)
    grid('comparator', ' T /TQT/PWP', T=torch, Q=quartz, P=blank, W=copper)
    grid('observer', 'SSS/CWQ/SSS', S=stone, C='comparator', W=copper, Q=quartz)
    grid('terralith:observer_alt', 'QCQ/WLW/SSS', 2, Q=quartz, C='comparator', W=copper, L=relay, S=stone)
    grid('daylight_detector', 'GGG/QWQ/PPP', G='#c:glass_blocks/colorless', Q=quartz,
         W=copper, P='#minecraft:wooden_slabs')
    grid('redstone_lamp', ' R /WGW/ R ', R='redstone', W=copper, G='glowstone')
    grid('crafter', 'IPI/WCW/LDL', I=iron, P='repeater', W=copper, C='crafting_table', L=relay, D='dropper')

    # 固化机三格上限。保留熔融红石/荧石/黏液的流体规格、能耗和产量。
    for name, costs in [
        ('dropper', ['cyclic:compressed_cobblestone', copper]),
        ('dispenser', ['dropper', rope, 'stick']),
        ('redstone_comparator', [quartz, blank, copper]),
        ('redstone_repeater', [blank, copper]),
        ('redstone_lamp', ['glowstone', copper]),
        ('redstone_lamp0', ['redstone', copper, 'redstone']),
        ('sticky_piston', ['piston', 'string'])
    ]:
        row = edit('cyclic:solidifier/solidifier_'+name, 'cyclic:solidifier')
        row['ingredients'] = list(map(ingredient, costs))

    # 熔化一粉得 100 mB，一块得 900 mB。固化只节省木棍，两支火把仍要两粉。
    torches = edit('cyclic:solidifier/solidifier_redstone_torch', 'cyclic:solidifier')
    torches['mix']['amount'] = 200
    # 固化的比较器每两件只用一石英，中继器每两件仅用两粉的熔融红石。
    # 成对或精密制作的侦测器还共用比较器。关闭三条按原版单件用料返粉、返石英的粉碎。
    for name in ('redsone_comparator', 'redstone_repeater', 'redstone_observer'):
        edit('cyclic:crusher/'+name, 'cyclic:crusher')['neoforge:conditions'] = deepcopy(FALSE)

    # Oritech 的 recyclable/redstone_dust 标签允许中继器和比较器各返一粉。
    # 每件至少用一支火把，不把红合金线和红石酸折算进最低成本。
    precision('repeaters', 'repeater', 8, (blank, 8), (signal, 4), (torch, 8), (contact, 2),
              fluid='redstone_acid')
    precision('comparators', 'comparator', 8, (blank, 8), (signal, 4), (torch, 8),
              (quartz, 6), ('morered:diode', 2), fluid='redstone_acid')
    precision('observers', 'observer', 8, ('comparator', 4), ('morered:pulse_gate', 2),
              (stone, 12), (quartz, 6), (copper, 4))
    precision('pistons', 'piston', 8, (mech, 6), (planks, 10), (stone, 8),
              (relay, 2), ('#c:rods/iron', 4))
    precision('dispensers', 'dispenser', 8, ('dropper', 8), (rope, 6),
              ('#c:rods/wooden', 6), (relay, 2), (contact, 2))

    # 首台燃煤充电站和电表只用地面件。无线端保留旧机身，按接收对象装配。
    grid('charginggadgets:charging_station', 'IPI/WLW/IFI', I=iron, P=relay, W=copper,
         L=ie+'wirecoil_copper', F='#c:storage_blocks/coal')
    grid('energymeter:meter', 'ICI/WGW/IOI', I=iron, C='comparator', W=copper, G='#c:glass_panes', O='observer')
    grid('energymeter:monitor', 'GMG/MEM/PML', 4, G=glass, M='energymeter:meter',
         E='powah:ender_core', L='morered:multiplexer', P=contact)
    for receiver, terminal in [('block', 'powah:energy_cable_hardened'), ('player', 'powah:aerial_pearl')]:
        name = 'wireless_'+receiver+'_charger'
        grid('wirelesschargers:advanced_'+name, 'WTW/ECE/PLP', W='oritech:magnetic_coil',
             T=terminal, E='enderio:double_layer_capacitor', C='wirelesschargers:basic_'+name,
             P='powah:steel_energized', L='powah:ender_core')
    return rows
