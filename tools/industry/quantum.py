"""地外工厂与探头的量子合金板。python -B tools/industry_build.py quantum

普通合金三炉共需 12 个奇点、12 个破碎奇点和三桶灌注液。
高速线一单改用 8、8、两桶，另加装配件。压印模板和处理器要另算。
第一次聚合保留远征核心，做完探头以后可以把所用的仪器放回同一工位。
"""
from copy import deepcopy

from ground_check import FALSE, require
from route_scan import ends

AE = 'ae2:'
AD = 'advanced_ae:'
EX = 'extendedae:'
MG = 'megacells:'
OR = 'applied_oritech:'
EC = 'applied_extended_crafting:'
CT = 'crust_to_cosmos:'
MO = 'matteroverdrive:'
ROOT = CT + 'quantum/'
PLATE = AD + 'quantum_alloy_plate'


def ingredient(name):
    return {'tag': name[1:]} if name.startswith('#') else {'item': name}


def build(jar, existing):
    rows = {}
    sources = {key for key, row in (jar | existing).items()
               if row.get('neoforge:conditions') != FALSE and PLATE in ends(row)[1]}
    require(sources == {PLATE} and jar[PLATE]['type'] == AD + 'reaction',
            'Review quantum alloy plate sources ' + str(sources))

    def put(key, recipe):
        require(key not in existing and key not in rows, 'Duplicate order ' + key)
        require((key in jar) != key.startswith(ROOT), 'Review original ' + key)
        rows[key] = recipe

    def grid(key, pattern, **symbols):
        row = deepcopy(jar[key])
        require(row['type'] == 'minecraft:crafting_shaped' and row['result']['id'] == key, key)
        keys = set(pattern) - {' ', '/'}
        require(symbols.keys() <= keys, 'Unused key ' + key)
        row['pattern'] = pattern.split('/')
        row['key'] = {s: ingredient(symbols[s]) if s in symbols else row['key'][s] for s in sorted(keys)}
        put(key, row)

    def crystal(product, count, inputs):
        require(1 <= len(inputs) <= 8 and len(dict(inputs)) == len(inputs) and
                all(0 < n <= 64 for _, n in inputs), 'Crystal assembler slots: ' + product)
        put(ROOT + 'crystal/' + product.split(':')[1], dict(type=EX + 'crystal_assembler',
            input_items=[dict(ingredient=ingredient(item), amount=n) for item, n in inputs],
            output=dict(id=product, count=count)))

    parallel, manifold, seal = CT + 'parallel_processor', CT + 'cryogenic_manifold', CT + 'pressure_seal'
    isotope, contact, board = CT + 'isotope_matrix', CT + 'osmium_contact', CT + 'avionics_board'
    matrix, integrated = MO + 'me_conversion_matrix', MO + 'integration_matrix'
    concurrent, accum = EX + 'concurrent_processor', MG + 'accumulation_processor'
    singularity, shard = AE + 'singularity', AD + 'shattered_singularity'
    alloy, chip, unit = AD + 'quantum_alloy', AD + 'quantum_processor', AD + 'quantum_unit'
    link, pearl, glass = AE + 'quantum_link', AE + 'fluix_pearl', AE + 'quartz_glass'
    bronze, sky_osm = MG + 'sky_bronze_ingot', MG + 'sky_osmium_ingot'
    housing = 'appmek:chemical_cell_housing'
    smart, dense = AE + 'fluix_smart_cable', AE + 'fluix_smart_dense_cable'

    # 原反应仓的小批奇点、破碎、灌注和合金配方归 aether。这里给连续生产
    # 另开工单，分开供料。每单六种固体、两桶液体，八并行时各输入不超一组。
    feed = [(bronze, 8), (shard, 8), (singularity, 8), (matrix, 1), (concurrent, 2), (contact, 2)]
    put(ROOT + 'alloy', dict(type=CT + 'precision_assembly', blueprint='ctc_orbital',
        inputs=[dict(basePredicate=ingredient(item), count=n) for item, n in feed],
        fluid_input=dict(fluid=AD + 'quantum_infusion_source', amount=2000),
        outputs=[dict(id=alloy, count=3)], time=320, energy=480000))
    # 同样是三格固体，改用末影化合物和红石酸，与普通的熔岩反应不抢料。
    put(ROOT + 'fracture', dict(type=AD + 'reaction', input_energy=720000,
        input_fluid=dict(amount=500, ingredient=dict(fluid='immersiveengineering:redstone_acid')),
        input_items=[dict(amount=n, ingredient=ingredient(item)) for item, n in
                     [(singularity, 4), ('oritech:enderic_compound', 4), (pearl, 6)]],
        output={'#': 8, '#t': 'ae2:i', 'id': shard}))

    # IFusionRecipe 仅对 consume=true 的注入器扣料。中央始终消耗下界之星。
    # 三种夹具互斥，避免同一套投料命中两单。重复做装甲时也不用另造远征核心。
    for instrument in ('expedition_core', 'ferrous_probe', 'spectral_probe'):
        key = PLATE if instrument == 'expedition_core' else ROOT + 'refit/' + instrument
        parts = [CT + instrument, link, chip, parallel, integrated, concurrent, alloy, alloy]
        put(key, dict(type='draconicevolution:fusion_crafting', techLevel='wyvern', totalEnergy=64000000,
            catalyst=ingredient('minecraft:nether_star'),
            ingredients=[dict(ingredient=ingredient(item), consume=i != 0) for i, item in enumerate(parts)],
            result=dict(id=PLATE, count=2)))

    # 网络桥、化学品外壳和远端存储。只消耗空外壳和组件，不把用过的元件塞回配方。
    crystal(link, 2, [(glass, 8), (pearl, 6), (parallel, 1), (matrix, 1), (concurrent, 2)])
    crystal(housing, 8, [(glass, 8), ('appflux:redstone_crystal', 4), (seal, 6), (manifold, 3),
                          ('#c:ingots/osmium', 10), ('mekanism:hdpe_sheet', 2)])
    crystal(MG + 'mega_chemical_cell_housing', 4, [(housing, 4), (AE + 'quartz_vibrant_glass', 8),
            (sky_osm, 6), (EX + 'entro_ingot', 6), (AE + 'sky_dust', 4), (seal, 2)])
    crystal(MG + 'mega_crafting_unit', 4, [(AE + 'crafting_unit', 16), (smart, 8), (accum, 4),
            (AE + 'logic_processor', 3), (parallel, 3), (concurrent, 2)])
    crystal(AD + 'quantum_structure', 13, [(glass, 32), (AE + 'sky_stone_block', 32),
            (CT + 'orbital_frame', 8), (matrix, 2), (concurrent, 3), ('immersiveengineering:insulating_glass', 8)])
    crystal(AD + 'quantum_storage_component', 2, [(AE + 'cell_component_256k', 6),
            (AE + 'spatial_cell_component_2', 2), (chip, 4), (AE + 'quartz_vibrant_glass', 2),
            (isotope, 1), (parallel, 1), (accum, 1)])
    crystal(unit, 4, [(AE + 'crafting_unit', 4), (singularity, 4), (parallel, 3),
                      (isotope, 3), (concurrent, 4), (integrated, 1)])
    crystal(AD + 'quantum_accelerator', 2, [(unit, 2), (shard, 6), (concurrent, 6),
            (parallel, 1), (contact, 2), (MG + 'mega_crafting_accelerator', 1)])

    # 原有普通/扩展插件和扩展核心由 return_industry 提供。接口和样板走各自的数据通路。
    grid(OR + 'me_dock', 'ASA/LBL/CDC', S=smart, L=CT + 'pressed_contact')
    grid(OR + 'me_interface_core', ' S /LAB/ C ', S=smart, L=AE + 'logic_processor', C=board)
    grid(OR + 'me_pattern_core', ' S /LAB/ C ', S=smart, L=AE + 'calculation_processor', C=board)
    # 四档扩展工作台的装配站归 interlock。保留另外三类工位原来的专用机器和材料。
    for name, extra in [('ender', link), ('flux', 'appflux:energy_processor')]:
        grid(EC + name + '_crafter_pattern_provider', 'PBA/CDE/ABT', P=extra, T=concurrent)
    grid(EC + 'crafter_core_pattern_provider', 'PBA/CDC/AET', P=dense, T=integrated)
    return rows
