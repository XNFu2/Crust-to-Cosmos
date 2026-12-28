"""电磁分离阵列与等离子精炼塔。python -B tools/industry_build.py mill

按配套模组 AdvancedRecipe 和 BatchSchedule 生成。只接已结清品级的固体。
首单、并行上限和同终点对照见 docs/MILL_ORDER.md。
"""

from ground_check import require

CT = 'crust_to_cosmos:'
IG = 'immersivegeology:'
IE = 'immersiveengineering:'
AR = 'adv_rocketry:'
MO = 'matteroverdrive:'
SEPARATOR = CT + 'electromagnetic_separator'
TOWER = CT + 'plasma_refining_tower'
FLUX = CT + 'flux_concentrate'
BILLET = CT + 'plasma_billet'
WATER = 'minecraft:water'


def ingredient(item):
    return {'tag': item[1:]} if item.startswith('#') else {'item': item}


def oxide(metal):
    return IG + 'metal_oxide_' + metal


def build(jar, existing):
    rows = {}
    feeds = {}

    def add(name, recipe):
        key = CT + 'mill/' + name
        require(key not in rows and key not in existing and key not in jar, 'Duplicate recipe ' + key)
        rows[key] = recipe

    # 分离阵列和精炼塔共用 314 块机壳。零散手装，连续订单改用精密装配。
    add('advanced_casing', dict(type='minecraft:crafting_shaped', pattern=['STS', 'PMP', 'STS'],
        key=dict(S=ingredient('#c:plates/stainless_steel'), T=ingredient('#c:plates/titanium'),
                 P=ingredient(MO+'tritanium_plate'), M=ingredient(MO+'me_conversion_matrix')),
        result=dict(id=CT+'advanced_casing', count=4)))

    # 四条生产线在这里汇合。各批的机器物品端和进液均在八并行上限内。
    def module(name, output, count, fluid, *items):
        require(len(items) <= 6 and len(dict(items)) == len(items)
                and all(1 <= n <= 8 for _, n in items) and 1 <= count <= 8, name)
        add(name, dict(type=CT+'precision_assembly', blueprint='ctc_orbital',
            inputs=[dict(basePredicate=ingredient(i), count=n) for i,n in items],
            outputs=[dict(id=CT+output, count=count)], time=200, energy=144000,
            fluid_input=dict(fluid=IE+fluid, amount=500)))

    module('casing_run', 'advanced_casing', 8, 'phenolic_resin',
           ('#c:plates/stainless_steel', 6), ('#c:plates/titanium', 3),
           (MO+'tritanium_plate', 3), (MO+'me_conversion_matrix', 1))
    module('core_frame', 'core_frame', 8, 'phenolic_resin',
           ('#c:plates/stainless_steel', 6), (AR+'titanium_aluminide_ingot', 2),
           ('oritech:reinforced_carbon_sheet', 2))
    module('containment_glass', 'containment_glass', 8, 'phenolic_resin',
           (MO+'industrial_glass', 4), (IE+'insulating_glass', 4), (CT+'pressure_seal', 1))
    module('field_winding', 'field_winding', 6, 'redstone_acid',
           ('oritech:magnetic_coil', 2), (IE+'wire_electrum', 6),
           (MO+'s_magnet', 1), (CT+'osmium_contact', 1))
    module('torch_insulator', 'torch_insulator', 8, 'phenolic_resin',
           (IG+'ingot_tungsten_carbide', 2), ('oritech:reinforced_carbon_sheet', 4),
           (IE+'insulating_glass', 4), (AR+'titanium_aluminide_ingot', 1))
    module('flux_port', 'flux_port', 4, 'redstone_acid',
           (CT+'avionics_board', 2), (CT+'servo_actuator', 2), (CT+'reinforced_hose', 2),
           (CT+'osmium_contact', 4), (MO+'isolinear_circuit_tier2', 1))

    def controller(name, tier, energy, parts):
        require(len(parts) == 8, 'Check injector count ' + name)
        add(name, dict(type='draconicevolution:fusion_crafting', techLevel=tier, totalEnergy=energy,
            catalyst=ingredient(MO+'integration_matrix'),
            ingredients=[dict(consume=True, ingredient=ingredient(item)) for item in parts],
            result=dict(id=CT+name, count=1)))

    control = [CT+'isotope_matrix', CT+'field_coil', CT+'field_coil', CT+'cryogenic_manifold']
    controller('electromagnetic_controller', 'draconium', 32_000_000, control + [
        MO+'s_magnet', MO+'s_magnet', CT+'parallel_processor', 'envirocore:erodium_crystal'])
    controller('plasma_controller', 'wyvern', 64_000_000, control + [
        FLUX, FLUX, 'envirocore:pladium_crystal', 'envirocore:pladium_crystal'])

    def batch(machine, name, inputs, outputs, ticks, energy, liquid=None, mode='primary'):
        # 一种配方最多四种输入和四种输出。物品堆叠上限 64，满批 64 单时
        # 每单的件数恰是所占槽数。输入、输出各自有 16 格，进液共用一只罐。
        require(mode == 'primary' or (mode == 'secondary' and machine == SEPARATOR), name)
        for items in (inputs, outputs):
            require(1 <= len(items) <= 4 and len(dict(items)) == len(items)
                    and all(n > 0 for _, n in items) and sum(n for _, n in items) <= 16,
                    '64-job inventory limit ' + name)
        require(0 < energy * 64 <= ticks * 1_048_576, '64-job power limit ' + name)
        data = dict(type=machine, mode=mode, time=ticks, energy=energy,
            inputs=[dict(basePredicate=ingredient(item), count=n) for item, n in inputs],
            outputs=[dict(id=item, count=n) for item, n in outputs])
        if liquid:
            fluid, amount = liquid
            require(0 < amount * 64 <= 64000, '64-job fluid limit ' + name)
            data['fluid_input'] = dict(fluid=fluid, amount=amount)
        # 调度器按 ID 顺序试配。不要让单一订单的投料也满足同档另一张配方。
        # 不同单子仍须分开供料，尤其不能把两种合金的原料倒在同一仓。
        keys = set(dict(inputs))
        if liquid:
            keys.add('fluid/' + fluid)
        orders = feeds.setdefault((machine, mode), {})
        for other, parts in orders.items():
            require(not (keys <= parts or parts <= keys), 'Overlapping mill feeds ' + other + ', ' + name)
        orders[name] = keys
        add(name, data)

    def split(name, inputs, liquid, main, side, primary, secondary, ticks, energy, limit, side_value=1):
        # 锇化合物粉能再分出一铂一锇，按两个金属单位核算。
        require(primary[0] > secondary[0] and primary[1] < secondary[1], 'No tradeoff ' + name)
        for mode, (a, b) in [('primary', primary), ('secondary', secondary)]:
            require(a + b * side_value <= limit, 'Excess recovery ' + name)
            batch(SEPARATOR, 'separation/'+name+'/'+mode, inputs, [(main, a), (side, b)],
                  ticks, energy, liquid, mode)

    # 输入、伴生元素与 IG 重选逐项比对。和 refining/crystallizer 共用矿粉。
    for ore, metal, side in (
        ('hematite', 'iron', 'chromium'), ('magnetite', 'iron', 'nickel'),
        ('cuprite', 'copper', 'manganese'), ('cassiterite', 'tin', 'tungsten'),
        ('pyrolusite', 'manganese', 'iron'), ('acanthite', 'silver', 'lead'),
        ('chalcocite', 'copper', 'nickel'), ('galena', 'lead', 'silver'),
        ('millerite', 'nickel', 'chromium'), ('pyrite', 'iron', 'molybdenum'),
        ('smithsonite', 'zinc', 'copper'),
    ):
        key = IG + 'wash/wash_' + ore
        wash = jar[key]
        powder = wash['input'] == {'tag': 'c:powders/' + ore}
        require(key not in existing and wash['type'] == IG+'gravity_separator'
                and (powder or wash['input'] == {'tag': 'c:powdered_slag/'+ore})
                and wash['result'] == {'id': oxide(metal)} and wash['byproduct'] == {'id': oxide(side)}
                and wash['byproduct_chance'] == .075, 'Review IG separation ' + key)
        feed = IG + ('powder_' if powder else 'powdered_slag_') + ore
        split(ore, [(feed, 8)], (WATER, 1000), oxide(metal), oxide(side),
              (7, 1), (4, 4), 60, 115200, 8)

    # 黑钨矿、铂矿不再产生可重复结晶的液体。两笔返航订单在首批核心之后。
    split('wolframite', [(IG+'powder_wolframite', 4)], (IG+'fluid_hydrochloric_acid', 1000),
          oxide('tungsten'), oxide('manganese'), (3, 1), (1, 3), 60, 76800, 4)
    crystal = IG+'crystal_platinum'
    residue = IG+'compound_dust_osmium'
    for name, additive, side, primary, secondary in (
        ('lunar', 'lunar_concentrate', residue, (10, 2), (8, 4)),
        ('meteorite', 'meteoric_laminate', residue, (8, 4), (6, 5)),
        ('spectrum', 'spectral_prism', AR+'iridium_dust', (10, 2), (8, 4)),
    ):
        split(name, [(IG+'crushed_ore_platinum', 12), (CT+additive, 1)], (IG+'fluid_aqua_regia', 1000),
              crystal, side, primary, secondary, 60, 540000, 16 if side == residue else 12,
              side_value=2 if side == residue else 1)

    # 前置湿法启动龙系后，阵列用同趟返航的两种矿石在龙和铱之间分配收率。
    split('dragon', [(CT+'dragon_breccia', 4), (CT+'iridium_nodule', 1)],
          (IG+'fluid_aqua_regia', 500), CT+'dragon_concentrate', AR+'iridium_dust',
          (6, 1), (4, 3), 100, 640000, 7)

    # 先在伴生回收档攒齐四种氧化物，再切回主产优先。仅此一处出磁选精矿。
    batch(SEPARATOR, 'flux_concentrate',
          [(oxide(x), 4) for x in ('chromium', 'nickel', 'tungsten', 'molybdenum')],
          [(FLUX, 4)], 80, 320000, (WATER, 1000))

    def refine(name, inputs, outputs, ticks, energy, liquid=None):
        batch(TOWER, 'refining/'+name, inputs, outputs, ticks, energy, liquid)

    # 还原用木炭，合金用焦煤粉。避免多批合金的氧化铁、铜或钨被还原单抢走。
    for metal in ('iron', 'copper', 'chromium', 'nickel', 'tin', 'lead', 'manganese', 'tungsten', 'molybdenum'):
        blast = jar[IG+'blasting/blast_pellet_'+metal+'_to_ingot']
        require(blast['input'] == {'tag': 'c:oxide_pellet/'+metal} and blast['result'].get('count', 1) == 1,
                'Check oxide yield ' + metal)
        refine(metal, [(oxide(metal), 8), ('minecraft:charcoal', 2)],
               [(blast['result']['id'], 8)], 80, 28800)
    refine('silver', [(oxide('silver'), 8), ('minecraft:charcoal', 2)], [(IE+'ingot_silver', 8)], 80, 28800)
    refine('zinc', [(oxide('zinc'), 8), ('minecraft:charcoal', 2), (oxide('calcium'), 2)],
           [(IG+'ingot_zinc', 8)], 80, 28800)

    coke = IE+'dust_coke'
    graphite = IE+'dust_hop_graphite'
    refine('stainless', [(oxide('iron'), 6), (oxide('chromium'), 2), (coke, 2)],
           [(IG+'ingot_stainless_steel', 8)], 120, 28800)
    refine('bronze', [(oxide('copper'), 6), (oxide('tin'), 2), (coke, 2)],
           [(IG+'ingot_bronze', 8)], 120, 28800)
    refine('constantan', [(oxide('copper'), 4), (oxide('nickel'), 4), (coke, 2)],
           [(IE+'ingot_constantan', 8)], 120, 28800)
    refine('carbide', [(oxide('tungsten'), 4), (graphite, 4), (coke, 2)],
           [(IG+'ingot_tungsten_carbide', 4)], 100, 120000)
    refine('titanium_aluminide', [('#c:plates/titanium', 3), ('#c:plates/aluminum', 7)],
           [(AR+'titanium_aluminide_ingot', 3)], 120, 33600)
    refine('titanium_iridium', [('#c:plates/titanium', 4), ('#c:dusts/iridium', 4)],
           [(AR+'titanium_iridium_ingot', 8)], 80, 35840)

    # 氨浸、铂回收与熔炼一次结算。也接原釜和高速线交回的中间物。
    pt, os = IG+'ingot_platinum', IG+'ingot_osmium'
    refine('ammoniation', [(residue, 4), (graphite, 1)], [(os, 4), (pt, 4)],
           80, 624000, (IG+'fluid_ammonia_solution', 1000))
    refine('platinum_compound', [(IG+'compound_dust_platinum', 4), (graphite, 1)], [(pt, 4)],
           60, 270000, (IG+'fluid_aqua_regia', 500))
    refine('crystals', [(crystal, 8)], [(pt, 8)], 120, 120000)
    refine('sponge', [(IG+'grit_osmium', 4), (IG+'grit_platinum', 4)],
           [(os, 4), (pt, 4)], 120, 120000)
    refine('duratium', [('#c:plates/platinum', 8), ('oritech:reinforced_carbon_sheet', 8)],
           [('oritech:duratium_ingot', 8)], 80, 720000, (IG+'fluid_binding_agent', 1000))
    refine('plasma_billet', [(FLUX, 2), (AR+'titanium_aluminide_ingot', 2),
                             ('#c:ingots/osmium', 2), ('#c:ingots/stainless_steel', 2)],
           [(BILLET, 2)], 160, 1_920_000)
    refine('draconium', [(CT+'dragon_concentrate', 4), (graphite, 1)],
           [('draconicevolution:draconium_ingot', 12)], 120, 1_440_000)
    return rows
