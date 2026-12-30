"""Run python -X utf8 -B tools/draconic_evolution_check.py. Static recipe data only."""
from collections import Counter

from route_scan import FALSE, ends, generated, index_jars

DE = 'draconicevolution:'
CT = 'crust_to_cosmos:'
BATCH = CT + 'deep/wyvern_cores'


def require(condition, key):
    if not condition:
        raise ValueError(key)


def main():
    original, _, _, skipped = index_jars()
    require(not skipped, skipped)
    changed, _ = generated()
    active = {k: r for k, r in (original | changed).items() if r.get('neoforge:conditions') != FALSE}
    small = DE + 'components/wyvern_core'
    require(active[small] == original[small], small)
    alloy = 'mekanism:metallurgic_infusing/alloy/infused'
    require(active[alloy] == dict(type='mekanism:metallurgic_infusing', per_tick_usage=False,
                                  chemical_input=dict(amount=40, tag='mekanism:redstone'),
                                  item_input=dict(count=1, tag='c:ingots/copper'),
                                  output=dict(count=1, id='mekanism:alloy_infused')), alloy)
    paths = {
        BATCH: ('wyvern', 8, 2),
        DE + 'machines/awakened_crafting_injector': ('wyvern', 6, 2),
        DE + 'components/awakened_core': ('wyvern', 8, 1),
        DE + 'components/chaotic_core': ('draconic', 12, 1),
        DE + 'tools/chaotic_chestpiece': ('chaotic', 8, 1),
        **{DE + 'tools/draconic_' + part: ('draconic', 8, 1) for part in ('bow', 'sword', 'chestpiece')},
    }
    outputs = {DE + 'wyvern_core': {small, BATCH}}
    for key, expected in paths.items():
        r = changed[key]
        require(r['type'] == DE + 'fusion_crafting' and
                (r['techLevel'], len(r['ingredients']), r['result']['count']) == expected, key)
        require(all(p['consume'] for p in r['ingredients']), key)
        if key == BATCH:
            require(r['catalyst'] == dict(type=DE + 'stack', items=DE + 'draconium_core', count=6)
                    and r['result']['id'] == DE + 'wyvern_core', key)
        else:
            require(r['catalyst'] == original[key]['catalyst'] and
                    r['result']['id'] == original[key]['result']['id'], key)
            outputs[r['result']['id']] = {key}
        parts = [p['ingredient'].get('item') for p in r['ingredients']]
        if key == BATCH:
            budget = Counter(p['ingredient'].get('item') or '#' + p['ingredient']['tag']
                             for p in r['ingredients'])
            require(budget == Counter({'#c:nether_stars': 1, '#c:storage_blocks/draconium': 1,
                                       CT + 'field_coil': 1, CT + 'cryogenic_manifold': 1,
                                       CT + 'osmium_contact': 2, 'mekanism:alloy_infused': 2})
                    and r['totalEnergy'] == 32_000_000, (key, budget))
        if key.endswith('/awakened_core'):
            require(parts.count(CT + 'isotope_matrix') == 1, key)
        if key.endswith('/awakened_crafting_injector'):
            require(parts.count(DE + 'wyvern_crafting_injector') == 1, key)
        if key.endswith('/chaotic_core'):
            require(parts.count(DE + 'large_chaos_frag') == 4 and parts.count(DE + 'awakened_core') == 4
                    and CT + 'plasma_billet' in parts and 'advanced_ae:quantum_alloy_plate' in parts, key)
        print(key, expected, r['totalEnergy'])
    actual = {item: set() for item in outputs}
    for key, row in active.items():
        for item in ends(row)[1] & outputs.keys():
            actual[item].add(key)
    for item, keys in outputs.items():
        require(keys == actual[item], (item, actual[item]))
    print('OK: 8 fusion recipes, 9 expected routes including the workbench starter')


if __name__ == '__main__':
    main()
