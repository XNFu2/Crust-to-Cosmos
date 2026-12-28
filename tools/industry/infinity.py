"""星海铸造核心之后的四条可选订单。python -B tools/industry_build.py infinity

先用飞龙注入器制备八个神龙注入器。每炉中央放两件固态 UU，按 MekMM
原配方耗 128 枚空晶体、4 mB 反物质。四种首件合计 512 枚、16 mB，另为
化学品罐结晶一粒反物质。复制机订单已花掉的 UU 不计入库存。每炉另用
一枚双相嵌片、一颗觉醒核心和五件专用原料。铸造核心留在注入器上。

五款电源均能持续供电，接口和传输上限各自保留。两款流体罐要手动给样。
只有默认组件的设备能换型，避免清空物资。气压和化学品分别生产。
"""
from ground_check import FALSE, require
from route_scan import ends


ROOT = 'crust_to_cosmos:infinity/'
FOUNDRY = 'crust_to_cosmos:stellar_foundry'
POWER = 'enderio:creative_power'
POWER_OPTIONS = {
    'ie': 'immersiveengineering:capacitor_creative',
    'powah': 'powah:energy_cell_creative',
    'draconic': 'draconicevolution:creative_op_capacitor',
    'eternal': 'enderio_evolution:eternal_creative_power',
}
ETERNAL = 'enderio_evolution:machine/eternal_creative_power'
TANK = 'mekanism:creative_fluid_tank'
OTHER_TANK = 'oritech:creative_tank_block'
CHEMICAL = 'mekanism:creative_chemical_tank'
PRESSURE = 'pneumaticcraft:creative_compressor'


def fresh(item):
    # NeoForge DataComponentIngredient builds a default stack plus the supplied patch.
    return {'type': 'neoforge:components', 'items': item, 'components': {}, 'strict': True}


def build(jar, existing):
    # Surface new upstream production paths on pack updates. Only one legacy upgrade
    # exists, and it used to consume eight stellar alloy blocks per conversion.
    devices = {POWER, *POWER_OPTIONS.values(), TANK, OTHER_TANK, CHEMICAL, PRESSURE}
    sources = {key for key, row in (jar | existing).items()
               if row.get('neoforge:conditions') != FALSE and ends(row)[1] & devices}
    require(sources == {ETERNAL}, f'Review creative device recipes: {sorted(sources)}')
    require(ends(jar[ETERNAL]) == ({POWER, 'enderio_evolution:stellar_alloy_block'},
                                   {POWER_OPTIONS['eternal']}), 'Changed eternal power upgrade')
    rows = {}

    def fuse(name, output, energy, parts):
        require(len(parts) == 5 and energy % 8 == 0, 'Invalid eight-injector order ' + name)
        consumed = [{'item': 'crust_to_cosmos:phase_insert'}, {'item': 'draconicevolution:awakened_core'}, *parts]
        rows[ROOT + name] = {
            'type': 'draconicevolution:fusion_crafting', 'techLevel': 'draconic', 'totalEnergy': energy,
            'catalyst': {'type': 'draconicevolution:stack', 'items': 'mekmm:uu_matter', 'count': 2},
            'ingredients': [{'ingredient': {'item': FOUNDRY}, 'consume': False},
                            *({'ingredient': part, 'consume': True} for part in consumed)],
            'result': {'id': output, 'count': 1},
        }

    fuse('power', POWER, 800_000_000, [
        fresh('enderio:vibrant_capacitor_bank'), fresh('immersiveengineering:capacitor_hv'),
        fresh('powah:energy_cell_nitro'), fresh('mekanism:ultimate_induction_provider'),
        {'item': 'draconicevolution:draconic_energy_core'},
    ])
    fuse('fluid', TANK, 480_000_000, [
        fresh('mekanism:ultimate_fluid_tank'), fresh('ae2:fluid_storage_cell_256k'),
        {'item': 'draconicevolution:fluid_gate'}, {'item': 'crust_to_cosmos:cryogenic_manifold'},
        {'item': 'crust_to_cosmos:spectral_prism'},
    ])
    fuse('chemical', CHEMICAL, 960_000_000, [
        fresh('mekanism:ultimate_chemical_tank'), fresh('appmek:chemical_storage_cell_256k'),
        fresh('mekanism:isotopic_centrifuge'), {'item': 'crust_to_cosmos:isotope_matrix'},
        {'item': 'mekanism:pellet_antimatter'},
    ])
    fuse('pressure', PRESSURE, 320_000_000, [
        fresh('pneumaticcraft:advanced_air_compressor'), fresh('pneumaticcraft:advanced_liquid_compressor'),
        fresh('pneumaticcraft:flux_compressor'), {'item': 'crust_to_cosmos:pressure_seal'},
        {'item': 'crust_to_cosmos:meteoric_laminate'},
    ])

    def swap(name, source, output):
        rows[ROOT + 'exchange/' + name] = {
            'type': 'minecraft:crafting_shapeless', 'category': 'misc',
            'ingredients': [fresh(source)], 'result': {'id': output, 'count': 1},
        }

    # StonecutterMenu caches the last item type, so keep all containers off that input.
    # The Ender IO source has neither an inventory nor an energy component to transfer.
    for name, target in POWER_OPTIONS.items():
        key = ETERNAL if name == 'eternal' else ROOT + 'exchange/to_' + name
        rows[key] = {'type': 'minecraft:stonecutting', 'ingredient': fresh(POWER),
                     'result': {'id': target, 'count': 1}}
        swap('from_' + name, target, POWER)
    swap('to_oritech', TANK, OTHER_TANK)
    swap('from_oritech', OTHER_TANK, TANK)
    return rows
