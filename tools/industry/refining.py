"""返航选冶。python -B tools/industry_build.py refining，订单见 docs/REFINING.md。

分选、提纯与成材通过 IG 现有的氧化物、晶体、化合物粉和粗粉交接。
只在品级已结算的节点分流。保持原本的小批开机方式，设备按瓶颈扩建。
"""

from math import ceil

AR = 'adv_rocketry:'
CT = 'crust_to_cosmos:'
IE = 'immersiveengineering:'
IG = 'immersivegeology:'
MANIFOLD = CT + 'cryogenic_manifold'
PROCESSOR = CT + 'parallel_processor'
LUNAR = CT + 'lunar_concentrate'


def build(jar, existing):
    rows = {}

    def add(name, data):
        key = CT + 'refining/' + name
        if key in rows or key in existing or key in jar:
            raise ValueError('Duplicate refining recipe ' + key)
        rows[key] = data

    def ingredient(item):
        return {'tag': item[1:]} if item.startswith('#') else {'item': item}

    def stacks(products):
        return [dict(id=item, count=n) for item, n in products]

    def machine(machine_id, name, parts, control, products, ticks, power, **fields):
        # AR 控制件放物品输入舱，匹配 catalysts，正常消耗只扣 inputs。
        if len(parts) + 1 > 4 or len(products) > 4 or control in dict(parts):
            raise ValueError('Check AR hatch layout ' + name)
        add(machine_id + '/' + name, dict(type=AR+'processing', machine=machine_id,
            inputs=[ingredient(item) | {'count': n} for item, n in parts],
            catalysts=[dict(item=control, count=1)], outputs=stacks(products),
            ticks=ticks, energy=power, **fields))

    # 原生重选保留全部主产和一次 7.5% 副产。冷却结晶固定让出一份主产。
    # AR 1.3.2 结晶器有物品、流体输入和物品输出，离心机没有物品入口。
    # 从实际 JAR 取伴生关系，避免更换 IG 后错配矿种或重复计算品级。
    for form, ores in (
        ('powder', ('hematite', 'magnetite', 'cuprite', 'cassiterite')),
        ('powdered_slag', ('acanthite', 'chalcocite', 'galena', 'millerite', 'pyrite', 'smithsonite')),
    ):
        for ore in ores:
            key = IG + 'wash/wash_' + ore
            wash = jar[key]
            tag = 'c:' + ('powders' if form == 'powder' else form) + '/' + ore
            outputs = [wash[x] for x in ('result', 'byproduct')]
            if (key in existing or wash['type'] != IG+'gravity_separator'
                    or wash['input'] != {'tag': tag} or wash['byproduct_chance'] != .075
                    or any(not x['id'].startswith(IG+'metal_oxide_') or x.get('count', 1) != 1
                           for x in outputs)):
                raise ValueError('Recheck IG separation ' + key)
            machine('crystallizer', ore, [(IG+form+'_'+ore, 8)], MANIFOLD,
                    [(outputs[0]['id'], 7), (outputs[1]['id'], 1)], 480, 320,
                    fluid_inputs=[dict(tag='c:water', amount=1000)])

    # IE 精炼厂基础时间是 1 tick，原机缓冲 16 kFE。配套高压设施最低
    # 10 tick、最多 32 并行。单液进料时另一输入罐保持为空。
    for ore, amount, reagent, recovered, catalyst in (
        ('molybdenite', 360, 'ammonia_solution', 200, MANIFOLD),
        ('bauxite', 480, 'sodium_hydroxide', 200, MANIFOLD),
        ('monazite', 648, 'sodium_hydroxide', 225, PROCESSOR),
        ('uraninite', 600, 'nitric_acid', 200, PROCESSOR),
    ):
        state = 'clean' if ore == 'monazite' else 'cloudy'
        add('recovery/' + ore, dict(type=IE+'refinery', catalyst=ingredient(catalyst),
            input0=dict(tag='c:'+state+'_chemical_waste_'+ore, amount=amount),
            result=dict(id=IG+'fluid_'+reagent, amount=recovered), energy=12000))

    def precision(name, parts, fluid, amount, products, ticks, energy):
        # 高速线 8 并行、4 倍速，单口 64 kFE/t，4 格出料。功率写总 FE。
        if (ceil(8 * energy / max(10, ticks // 4)) > 64000 or 8 * amount > 32000
                or sum(ceil(8*n/64) for _, n in products) > 4):
            raise ValueError('Check precision line capacity ' + name)
        add('precision/' + name, dict(type=CT+'precision_assembly', blueprint='ctc_orbital',
            inputs=[dict(basePredicate=ingredient(item), count=n) for item, n in parts],
            fluid_input=dict(fluid=IG+'fluid_'+fluid, amount=amount),
            outputs=stacks(products), time=ticks, energy=energy))

    # 12 碎铂矿原工艺相当于 8 铂晶体 + 4 锇化合物粉。每份后者还能
    # 从氨浸回收一铂一锇。只给出实体中间物，不另发可再次结晶的浆液。
    crystal = IG + 'crystal_platinum'
    residue = IG + 'compound_dust_osmium'
    platinum = IG + 'compound_dust_platinum'
    iridium = AR + 'iridium_dust'
    for name, material, main, side, count, acid in (
        ('lunar', LUNAR, 8, residue, 4, 1200),
        ('meteorite', CT+'meteoric_laminate', 6, residue, 5, 1000),
        ('spectrum', CT+'spectral_prism', 8, iridium, 4, 1000),
    ):
        if main + count > 12 or main + count * (2 if side == residue else 1) > 16:
            raise ValueError('Excess platinum-group recovery ' + name)
        precision(name, [(IG+'crushed_ore_platinum', 12), (material, 1)],
                  'aqua_regia', acid, [(crystal, main), (side, count)], 480, 720000)

    # 新提纯订单按 4 份原料收一次月样和石墨。少量补货仍可走 IG 原釜。
    graphite = IE + 'dust_hop_graphite'
    osmium_grit, platinum_grit = IG+'grit_osmium', IG+'grit_platinum'
    precision('ammoniation', [(residue, 4), (LUNAR, 1), (graphite, 1)],
              'ammonia_solution', 1000, [(osmium_grit, 4), (platinum, 4)], 320, 384000)
    precision('platinum_sponge', [(platinum, 4), (LUNAR, 1), (graphite, 1)],
              'aqua_regia', 500, [(platinum_grit, 4)], 240, 288000)

    # AR 电弧炉独立接收旧 IG 的产物。两种钛合金用钛板进炉，避开
    # 普通钛锭配方。铂和锇也可分别交给 IE 电弧炉，处理不等量库存。
    def furnace(name, parts, products, ticks, power):
        machine('electric_arc_furnace', name, parts, PROCESSOR, products, ticks, power)

    furnace('sponge', [(osmium_grit, 4), (platinum_grit, 4)],
            [(IG+'ingot_osmium', 4), (IG+'ingot_platinum', 4)], 2000, 640)
    furnace('crystals', [(crystal, 8)], [(IG+'ingot_platinum', 8)], 2000, 640)
    furnace('stainless', [(IG+'metal_oxide_iron', 6), (IG+'metal_oxide_chromium', 2),
                          (IE+'dust_coke', 2)], [(IG+'ingot_stainless_steel', 8)], 600, 512)
    furnace('titanium_iridium', [('#c:plates/titanium', 4), ('#c:dusts/iridium', 4)],
            [(AR+'titanium_iridium_ingot', 8)], 1500, 256)
    furnace('titanium_aluminide', [('#c:plates/titanium', 3), ('#c:plates/aluminum', 7)],
            [(AR+'titanium_aluminide_ingot', 3)], 2250, 160)

    # 原钛铱齿轮 2 板 + 4 杆 + 1 锭，用车床制杆合 5 锭；薄片仍要轧制。
    for alloy, mold, cost, energy in (
        ('iridium', 'plate', 1, 6000),
        ('titanium_iridium', 'plate', 1, 6000),
        ('titanium_iridium', 'gear', 5, 18000),
        ('titanium_aluminide', 'plate', 1, 6000),
    ):
        add('press/'+alloy+'_'+mold, dict(type=IE+'metal_press', mold=IE+'mold_'+mold,
            input=dict(basePredicate=ingredient(AR+alloy+'_ingot'), count=cost),
            result=dict(id=AR+alloy+'_'+mold, count=1), energy=energy))

    # 这里的并行处理器随料消耗，与 AR 输入舱中的常驻控制件分开备货。
    precision('duratium', [('#c:plates/platinum', 8), ('oritech:reinforced_carbon_sheet', 8),
                           (PROCESSOR, 1)], 'binding_agent', 1000,
              [('oritech:duratium_ingot', 8)], 640, 960000)
    return rows
