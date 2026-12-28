"""Mek 灌注、富集、电解副产与聚合。运行 python -B tools/industry_build.py atom chemistry。

首批锇锭、红石粉和琥珀金触片由原子锻造器做基础控制电路。灌注机与富集仓各自
可先建。两份灌注合金给首批集流器，需 2 铜锭和 80 mB 红石，即直投 8 粉，
或 4 粉干法富集一次。加压反应室会用掉一台富集仓，保留一台用于 HDPE 压片。

只计合金生产，按 Mek 的 1 钻石磨 1 粉，从零库存做 4 份原子合金。
干法用 4 铜锭、8 红石粉、24 钻石、16 黑曜石粉。12 份富集钻石中 4 份升级
合金、8 份制强化黑曜石粉。湿法用 4 铜锭、6 红石粉、15 钻石粉、12 黑曜石粉，
加压 10 批另耗 2500 mB 水、100 mB 氢、250 mB 氧、200 mB 氯化氢。制气另计。

同一台机器装满 16 速度与 16 能量，单件制作共 64 合金。深空零件蓝图各两批共
32 合金，按 40 mB 每份，直投 128 红石粉，干法 64，湿法 48。另需蓝图辅料。
此处只核算静态配方。机组投资、实际耗电、输送余量和动态统一未计入。
"""
from copy import deepcopy


def build(jar, existing):
    rows = {}
    mek = 'mekanism:'
    ctc = 'crust_to_cosmos:'

    def edit(path, serializer, *, copy_from=None):
        key = path if ':' in path else mek + path
        if key in rows or key in existing or (copy_from and key in jar):
            raise ValueError('duplicate recipe ' + key)
        data = deepcopy(jar[copy_from or key])
        if data['type'] != serializer:
            raise ValueError('unexpected serializer ' + key)
        rows[key] = data
        return data

    # 首枚基础控制电路在原子锻造器里用地面触片制作。后续灌注不再用触片。
    first = edit('oritech:atomicforge/compat/mekanism/basic_control_circuit', 'oritech:atomic_forge')
    first['ingredients'].append({'item': ctc + 'pressed_contact'})
    first['time'] = 20

    # 保留锇锭、铜锭和上一级合金的输入标签，化学品在整批完成时扣除。
    # 铁锭与铁粉、青铜锭与青铜粉同价。锡和金的湿法仍需付足整份金属。
    for path, amount in {
        'control_circuit/basic': 40,
        'metallurgic_infusing/alloy/infused': 40,
        'metallurgic_infusing/alloy/reinforced': 80,
        'metallurgic_infusing/alloy/atomic': 160,
        'processing/refined_obsidian/dust/from_obsidian_dust': 40,
        'processing/iron/enriched': 40,
        'processing/iron/enriched_dust': 40,
        'processing/steel/enriched_iron_to_dust': 40,
        'processing/bronze/ingot/from_infusing': 60,
        'processing/bronze/dust/from_infusing': 60,
        'processing/netherite/scrap_to_dust': 240,
        'mekanismgenerators:hohlraum': 80,
        'oritech:compat/mekanism/infusing/adamant_dust': 80,
    }.items():
        data = edit(path, mek + 'metallurgic_infusing')
        data['chemical_input']['amount'] = amount
        data['per_tick_usage'] = False

    # 压缩机与压缩工厂按整锭结算。化学品升级仍可用于其他按刻消耗的工艺。
    # 锇锭、锇块分别供给 200、1800 mB，强化荧石用一锭，强化黑曜石用两锭。
    for metal, amount in [('refined_glowstone', 200), ('refined_obsidian', 400)]:
        data = edit('processing/' + metal + '/ingot/from_dust', mek + 'compressing')
        data['chemical_input']['amount'] = amount
        data['per_tick_usage'] = False

    # 单件直接充填与集中氧化两条入口都保留 80 mB/份。节省原料发生在制备环节。
    # 前四条沿用旧加压配方 ID，空槽才能换气，炭粉加氢与煤粉加氧可同时保留。
    substrate = mek + 'reaction/substrate/'
    for material, raw, dry, gas, gas_count in [
        ('gold', '#c:plates/gold', 2, 'hydrogen', 100),
        ('diamond', '#c:dusts/diamond', 2, 'oxygen', 50),
        ('carbon', 'mekanism:dust_charcoal', 2, 'hydrogen', 100),
        ('tin', '#c:ingots/tin', 2, 'hydrogen', 100),
        ('redstone', '#c:dusts/redstone', 4, 'hydrogen', 100),
        ('refined_obsidian', '#c:dusts/refined_obsidian', 2, 'hydrogen_chloride', 50),
    ]:
        dry_recipe = edit('enriching/enriched/' + material, mek + 'enriching')
        dry_recipe['input']['count'] = dry
        output = dry_recipe['output']['id']
        for route in ('chemical_conversion', 'oxidizing'):
            key = mek + route + '/' + material + '/from_enriched'
            source = existing.get(key, jar[key])
            if source['input']['count'] != 1 or source['output'] != {'amount': 80, 'id': mek + material}:
                raise ValueError('check enriched yield ' + key)
        data = edit(ctc + 'atom/reaction/' + output.split(':')[1], mek + 'reaction',
                    copy_from=substrate + 'ethene_oxygen')
        item = {'tag': raw[1:]} if raw.startswith('#') else {'item': raw}
        data.update({
            'duration': 180, 'energy_required': 600,
            'chemical_input': {'amount': gas_count, 'chemical': mek + gas},
            'fluid_input': {'amount': 250, 'tag': 'minecraft:water'},
            'item_input': item | {'count': dry * 3 // 2},
            'item_output': {'id': output, 'count': 2},
        })

    # 以一张 HDPE 片为单位，保留原有三粒压片。首单用 12 燃料，三次产气后
    # 全部液化。电解 600 mB 水得 600 氢和 300 氧，另向反应室供 750 mB 水。
    start = edit(substrate + 'water_hydrogen', mek + 'reaction')
    start['item_input']['count'] = 4
    start['chemical_input']['amount'] = 200
    start['fluid_input']['amount'] = 250
    start['duration'] = 160
    start['energy_required'] = 200
    pellet = edit(substrate + 'ethene_oxygen', mek + 'reaction')
    pellet['chemical_input']['amount'] = 100
    pellet['fluid_input']['amount'] = 100
    pellet['duration'] = 120

    # 盐水批次优先回流 100 mB 气态乙烯做三份基片，余 300 液化。
    # 400 氢同批电解得 200 氧，回流又得 100 氧。先排空副产物再换料。
    bulk = edit(ctc + 'atom/reaction/brine_hydrogen', mek + 'reaction',
                copy_from=substrate + 'water_hydrogen')
    bulk['item_input']['count'] = 8
    bulk['fluid_input'] = {'amount': 500, 'tag': 'c:brine'}
    bulk['chemical_input']['amount'] = 400
    bulk['chemical_output']['amount'] = 400
    bulk['duration'] = 360
    bulk['energy_required'] = 600
    recycle = edit(substrate + 'water_ethene', mek + 'reaction')
    recycle['item_output']['count'] = 3
    recycle['fluid_input']['amount'] = 250
    recycle['chemical_output']['amount'] = 100

    # 两份煤、木炭或对应粉末为一批。块料按九批结算，避免先压块额外产氢。
    for form in ('coals', 'dusts_coals', 'blocks_coals'):
        count = 9 if form == 'blocks_coals' else 1
        data = edit('reaction/coal_gasification/' + form, mek + 'reaction')
        data['item_input']['count'] = 2
        data['chemical_input']['amount'] = 100 * count
        data['fluid_input']['amount'] = 100 * count
        data['chemical_output']['amount'] = 100 * count
        data['item_output']['count'] = count
        data['duration'] = 160 * count

    return rows
