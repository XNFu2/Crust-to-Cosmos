"""Offline regression for the first two draconium flights. Run python -B tools/dragon_reef_check.py.

Reads the instance JARs, scripts and quest sources. No output files or game connection.
For other ingress routes (loot, old ores, miners and replication) use draconium_check.py.
"""
from functools import cache
from hashlib import sha256

from campaign_check import check_assets, first_cores, materials, read
from ground_check import FALSE, ROOT, generated, require
from quests.campaign import read_pages
from route_scan import ends, index_jars
from trace_order import trace

CT, AR, DE = 'crust_to_cosmos:', 'adv_rocketry:', 'draconicevolution:'
REEF, MILL = CT+'reef/', CT+'mill/'
ROCK, SIDE, CONCENTRATE = CT+'dragon_breccia', CT+'iridium_nodule', CT+'dragon_concentrate'
PROBE, MANIFOLD = CT+'resonance_probe', CT+'cryogenic_manifold'
DUST, INGOT, IRIDIUM = DE+'draconium_dust', DE+'draconium_ingot', AR+'iridium_dust'


def cargo():
    # AsteroidCatalog.survey and harvest. The two rolls truncate separately per stack.
    jar, = (ROOT/'mods').glob('advancedrocketry-*.jar')
    require(sha256(jar.read_bytes()).hexdigest() ==
            'a47857381c1b464e6a16374915b87cb99f41bfa727621a8044545df3c05c1b6a',
            'Recheck AR survey, artifacts, research and disassembly for this JAR')
    spec = read(ROOT/'kubejs/data/crust_to_cosmos/adv_rocketry/asteroid/draconium_reef.json')
    items, languages = check_assets()
    require({PROBE, ROCK, SIDE, CONCENTRATE} <= items.keys() and
            all(lang['asteroid.crust_to_cosmos.draconium_reef'] for lang in languages), 'Missing reef assets')
    require(spec['base'] == ROCK and spec['ores'] == [{'item': SIDE, 'weight': 1}]
            and spec['required_artifacts'] == [{'id': PROBE, 'count': 1}]
            and spec['distance'] == 20 and spec['time_multiplier'] == 1 and spec['probability'] == 40
            and spec['mass_variability'] == spec['richness_variability'] == 0, 'Review reef survey')
    side = int(spec['mass'] * spec['richness'])
    flights = [(spec['mass'] - side, side)]
    for _ in range(2):
        flights.append(tuple(n * 5 // 4 for n in flights[-1]))
    require(flights == [(32, 8), (40, 10), (50, 12)] and max(flights[-1]) <= 64, 'Review cargo capacity')
    return flights


def quests():
    nodes = {q['id']: q for _, _, page in read_pages() for q in page['quests']}

    @cache
    def ancestors(key):
        needs = set(nodes[key]['needs'])
        return needs.union(*(ancestors(k) for k in needs))

    require({'d_drill', 'd_processor', 's_parallel'} <= ancestors('reef_probe')
            and {'reef_probe', 'reef_ore', 'reef_concentrate', 'reef_dust'} <= ancestors('reef_exit')
            and {'reef_exit', 'c_erodium'} <= ancestors('c_dragon')
            and not any(k.startswith(('mill_', 'power_', 'c_')) for k in ancestors('reef_exit')),
            'Check pre-fusion quest order')
    require('c_coil' in ancestors('mill_separator') and
            not {'power_station', 'c_erodium_miner', 'c_wyvern_core', 'mill_tower'} & ancestors('mill_separator')
            and 'c_wyvern_core' in ancestors('power_station') and 'c_wyvern' not in ancestors('power_station')
            and {'power_station', 'c_wyvern'} <= ancestors('mill_tower'), 'Review mill and station timing')


def check_supply(lava, module):
    require(module['type'] == 'minecraft:crafting_shaped'
            and module['pattern'] == ['fWf', 'fcf', 'sbs']
            and module['key'] == {'W': {'item': 'oritech:fluid_pipe'},
                                  'f': {'tag': 'c:plates/copper'}, 's': {'item': 'minecraft:slime_ball'},
                                  'b': {'item': 'oritech:small_tank_block'}, 'c': {'item': 'oritech:metal_beam_block'}}
            and module['result'] == {'count': 1, 'id': 'oritech:refinery_module_block'},
            'Review refinery module crafting')
    outputs = lava['fluidOutputs']
    require(lava['type'] == 'oritech:refinery' and lava['fluidInput'] == {'fluid': 'minecraft:lava'}
            and lava['ingredients'] == [] and lava['results'] == [] and lava['time'] == 80
            and len(outputs) == 3 and outputs[0] == {'fluid': 'oritech:still_steam', 'amount': 4000}
            and outputs[1]['fluid'] == 'oritech:still_sulfuric_acid'
            and outputs[2] == {'fluid': 'oritech:still_sheol_fire', 'amount': 200},
            'Review refinery lava recipe')
    # Oritech 1.2.15 calculateOutputFluids doubles the last unlocked slot below two modules.
    amount = outputs[1]['amount']
    acid = (0, 2 * amount, amount)
    require(acid == (0, 200, 100), 'Review acid per bucket with 0/1/2 modules')
    return acid


def factory(rows, tags):
    # With one active refinery module the second output doubles. A bare machine only makes steam.
    jar, = (ROOT/'mods').glob('oritech-neoforge-*.jar')
    require(sha256(jar.read_bytes()).hexdigest() ==
            '6feb1028ae7f24160a3d2f8e1f1cc56e565ea3eb042afb930afa5feb4ec0cdc6',
            'Recheck RefineryBlockEntity.calculateOutputFluids and FluidIngredient.matchesFluid')
    acid = check_supply(rows['oritech:refinery/lava'], rows['oritech:crafting/refinerymodule'])
    print('Sulfuric acid mB per lava bucket (0/1/2 modules):', acid)
    for path, output in [('refinery', 'refinery_block'), ('refinerymodule', 'refinery_module_block'),
                         ('addon/fluid', 'machine_fluid_addon'), ('centrifugealt', 'centrifuge_block')]:
        row = rows['oritech:crafting/'+path]
        require(row['result']['id'] == 'oritech:'+output
                and not any(i.startswith(DE) for i in materials(row)), 'Review ' + output)
    require('#c:plates/titanium' in tags['immersivegeology:plate_titanium']
            and '#c:plates/aluminum' in tags['immersiveengineering:plate_aluminum'], 'Check plate tags')
    for alloy, ti, second, qty, out in [('aluminide', 3, '#c:plates/aluminum', 7, 3),
                                        ('iridium', 4, '#c:dusts/iridium', 4, 8)]:
        arc = rows[CT+'refining/electric_arc_furnace/titanium_'+alloy]
        require(arc['machine'] == 'electric_arc_furnace'
                and materials(arc) == {'#c:plates/titanium': ti, second: qty}
                and arc['catalysts'] == [{'item': CT+'parallel_processor', 'count': 1}]
                and arc['outputs'] == [{'id': AR+'titanium_'+alloy+'_ingot', 'count': out}],
                'Check pre-mill production of titanium '+alloy)


def processing(rows, tags):
    raw = {PROBE, ROCK, SIDE, CONCENTRATE}
    require(not any(tags.get(item) for item in raw), 'Check generic ore or material tags')
    makers = {item: set() for item in raw}
    for key, row in rows.items():
        inputs, outputs = ends(row)
        require(PROBE not in inputs, 'Probe consumed by ' + key)
        for item in raw & outputs:
            makers[item].add(key)
    splits = {mode: MILL+'separation/dragon/'+mode for mode in ('primary', 'secondary')}
    require(makers == {PROBE: {REEF+'resonance_probe'}, ROCK: set(), SIDE: set(),
                       CONCENTRATE: {REEF+'dragon_concentrate', *splits.values()}}, f'Review reef sources: {makers}')
    probe = rows[REEF+'resonance_probe']
    require(probe['type'] == AR+'processing' and probe['machine'] == 'precision_assembler'
            and materials(probe) == {MANIFOLD: 1, CT+'parallel_processor': 1, CT+'osmium_contact': 1,
                                     AR+'composition_sensor': 1}
            and probe['outputs'] == [{'id': PROBE, 'count': 1}], 'Review pre-fusion probe')
    wet, crystal, ir = (rows[REEF+n] for n in ('dragon_concentrate', 'draconium_dust', 'iridium_dust'))
    require(wet['type'] == 'oritech:centrifuge_fluid' and materials(wet) == {ROCK: 1}
            and wet['fluidInput'] == {'fluid': 'oritech:still_sulfuric_acid', 'amount': 250}
            and wet['results'] == [{'id': CONCENTRATE, 'count': 1}], 'Review acid wash')
    require(crystal['type'] == AR+'processing' and crystal['machine'] == 'crystallizer'
            and materials(crystal) == {CONCENTRATE: 1} and crystal['catalysts'] == [{'item': MANIFOLD, 'count': 1}]
            and crystal['fluid_inputs'] == [{'tag': 'c:water', 'amount': 250}]
            and crystal['outputs'] == [{'id': DUST, 'count': 2}], 'Review crystallizer')
    smelt = rows[DE+'components/draconium_ingot_from_dust']
    require(smelt['type'] == 'minecraft:smelting' and '#c:dusts/draconium' in tags[DUST]
            and smelt['ingredient'] == {'tag': 'c:dusts/draconium'}
            and smelt['result'] == {'id': INGOT, 'count': 1}, 'Review smelting')
    require(ir['type'] == 'mekanism:enriching' and materials(ir) == {SIDE: 1}
            and ir['output'] == {'id': IRIDIUM, 'count': 1} and '#c:dusts/iridium' in tags[IRIDIUM],
            'Review nodule processing')
    for mode, key in splits.items():
        split = rows[key]
        main, other = (6, 1) if mode == 'primary' else (4, 3)
        require(split['type'] == CT+'electromagnetic_separator' and split['mode'] == mode
                and materials(split) == {ROCK: 4, SIDE: 1}
                and split['fluid_input'] == {'fluid': 'immersivegeology:fluid_aqua_regia', 'amount': 500}
                and split['outputs'] == [{'id': CONCENTRATE, 'count': main}, {'id': IRIDIUM, 'count': other}], key)
    tower = rows[MILL+'refining/draconium']
    require(tower['type'] == CT+'plasma_refining_tower' and not tower.get('fluid_input')
            and materials(tower) == {CONCENTRATE: 4, 'immersiveengineering:dust_hop_graphite': 1}
            and tower['outputs'] == [{'id': INGOT, 'count': 12}], 'Review plasma refining')


def order(rows, flights):
    # first_cores checks the full two-core order, including 31 coils and both controllers.
    first_cores(rows)
    rules = {}
    for name in ('components/draconium_core', 'components/wyvern_core', 'components/wyvern_energy_core',
                 'machines/energy_core', 'machines/energy_core_stabilizer', 'machines/particle_generator',
                 'machines/energy_pylon', 'machines/basic_relay_crystal'):
        row = rows[DE+name]
        rules[row['result']['id']] = {'in': materials(row), 'out': row['result'].get('count', 1)}
    leaves = {part for rule in rules.values() for part in rule['in']} - rules.keys()

    def cost(**targets):
        # Treat all components as one delivery, so the 11 loose cores cannot be used again in wyvern cores.
        delivery = {'in': {DE+item: n for item, n in targets.items()}}
        purchases, *_ = trace({'recipes': rules | {'delivery': delivery}, 'leaves': sorted(leaves)},
                              [{'check': 'delivery'}])
        return purchases['#c:ingots/draconium']

    start = cost(draconium_core=6)
    cores = cost(draconium_core=11, wyvern_core=4)
    station = cost(energy_core=1, energy_core_stabilizer=4, energy_pylon=2)
    require((start, cores, station) == (24, 124, 80), f'Review draconium cost: {start}, {cores}, {station}')
    rock, side = map(sum, zip(*flights[:2]))
    jobs, spare = divmod(rock - start // 2, 4)
    require((jobs, spare, side - jobs) == (15, 0, 3) and start + jobs * 6 * 2 >= cores + station,
            'Not enough pre-tower cargo')
    print('Two flights', flights[:2], '-> ordinary', start, '+ separator', jobs * 6 * 2,
          '| cores', cores, 'station', station, 'spare nodules', side - jobs)
    for rock, side in flights:
        lots = min(rock // 4, side)
        furnaces, extra = divmod(lots * 6, 4)
        print('Cargo', (rock, side), '| ordinary', 2 * rock, '| primary + tower, leftovers crystallized',
              furnaces * 12 + 2 * (extra + rock - lots * 4))


if __name__ == '__main__':
    flights = cargo()
    quests()
    jar, tags, _, skipped = index_jars()
    require(not skipped, 'Unparsed recipes or tags')
    rows = {k: v for k, v in (jar | generated()[0]).items() if v.get('neoforge:conditions') != FALSE}
    factory(rows, tags)
    processing(rows, tags)
    order(rows, flights)
