"""Companion 0.5.0 associated veins. Python 3.11+, standard library only.

python -B tools/ig_veins.py --stage     # create replacement JSON in outputs/0.5.0/overlay
python -B tools/ig_veins.py --estimate  # verify overlay and show sensitivity by host
python -B tools/ig_veins.py --installed # verify deployed files read-only, optionally --dump DIR
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from ctc_paths import outputs
import tomllib
from zipfile import ZipFile

import veins

OVERLAY = outputs(veins.ROOT) / '0.5.0/overlay' / veins.PACK.relative_to(veins.ROOT)
CONFIGURED = 'worldgen/configured_feature/veins/'
PLACED = 'worldgen/placed_feature/veins/'
MODIFIERS = 'neoforge/biome_modifier/veins/'
FEATURE = 'crust_to_cosmos:ig_associated_vein'
STEP = 'underground_decoration'
DIMENSIONS = {k: 'minecraft:' + k for k in ('overworld', 'the_nether', 'the_end')}
DIMENSIONS['otherside'] = 'deeperdarker:otherside'

# Stable feature IDs, biome selectors, centers, host variants and placement filters
# come from veins.py. Sizes below control IG noise, not vanilla ore ellipsoids.
# pattern, size, half-height, density, chunks per attempt
PARAMS = {
    'graphitic_seam':    ('BANDED', 12, 7, .18, 14),
    'soul_quartz':       ('BANDED', 10, 7, .11, 16),
    'redstone_lapis':    ('BANDED', 12, 7, .18, 10),
    'kimberlite':        ('TUBE',   20, 3, .14, 32),
    'sapphire':          ('TUBE',   18, 3, .14, 45),
    'lithium_pegmatite': ('BANDED',  9, 6, .14, 52),
    'weathered_contact': ('TUBE',   24, 5, .16, 32),
    'blazing_quartz':    ('BANDED', 12, 6, .14,  9),
    'refractory_seam':   ('TUBE',   20, 3, .14, 48),
    'astral_seam':       ('TUBE',   20, 6, .19, 19),
    'echoing_seam':      ('TUBE',   20, 4, .12, 20),
}

# Keep Malum natural quartz, brilliant stone and cthonic gold in soul_quartz.
# Preserve both dilithium processing paths and the two non-interchangeable iridiums.
# Coal and quartz mark the low-yield diamond and debris tubes respectively.
WEIGHTS = {
    'graphitic_seam': {'malum:natural_quartz_ore': 0},
    'kimberlite': {'minecraft:deepslate_diamond_ore': 2, 'minecraft:deepslate_emerald_ore': 0,
                   'minecraft:deepslate_coal_ore': 20, 'malum:cthonic_gold_ore': 0},
    'sapphire': {'minecraft:emerald_ore': 3, 'minecraft:lapis_ore': 16, 'malum:brilliant_stone': 0},
    'refractory_seam': {'minecraft:ancient_debris': 2, 'ultimatesolarpanels:iridium_ore': 5},
    'echoing_seam': {f'deeperdarker:{host}_{gem}_ore': 2
                     for host in ('sculk_stone', 'gloomslate') for gem in ('diamond', 'emerald')},
}


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def build():
    base = veins.build()
    require(PARAMS.keys() == veins.VEINS.keys() and WEIGHTS.keys() <= PARAMS.keys(),
            'Review changed vein IDs')
    changes = {}
    for name, (pattern, size, half, density, rarity) in PARAMS.items():
        where, _, _, _, _, mix = veins.VEINS[name]
        require(pattern in ('DEFAULT', 'BANDED', 'TUBE') and all(type(v) is int for v in (size, half, rarity))
                and 4 <= size <= 24 and 1 <= half <= 16 and 0 < density <= 1 and rarity > 1,
                f'Invalid generation parameters: {name}')
        overrides = WEIGHTS.get(name, {})
        require(overrides.keys() <= {b for rows in mix.values() for b in rows},
                f'Unknown ore in weight overrides: {name}')
        hosts = []
        for host, rows in mix.items():
            weights = {block: overrides.get(block, share) for block, share in rows.items()}
            require(all(type(w) is int and w >= 0 for w in weights.values())
                    and 0 < sum(weights.values()) <= 100 and weights.keys().isdisjoint(mix),
                    f'Invalid ore weights or host collision: {name}/{host}')
            ores = [{'block': b, 'weight': w} for b, w in weights.items() if w]
            hosts.append({'host': host, 'ores': ores})
        changes[CONFIGURED + name] = {'type': FEATURE, 'config': {
            'dimension': DIMENSIONS[where], 'pattern': pattern, 'size': size,
            'half_height': half, 'density': density, 'hosts': hosts}}
        placed = base[PLACED + name]
        first, *rest = placed['placement']
        require(first['type'] == 'minecraft:rarity_filter', f'Changed placement: {name}')
        if first['chance'] != rarity:
            changes[PLACED + name] = dict(placed, placement=[dict(first, chance=rarity), *rest])
        # Reuse modifier IDs so applying the overlay replaces the existing registration.
        key = MODIFIERS + where + '_underground_ores'
        changes[key] = dict(base[key], step=STEP)
    return base, changes


def check_native(changes):
    cfg = tomllib.loads((veins.ROOT / 'minecraft/config/immersivegeology-server.toml').read_text('utf8'))
    names = {name.lower() for name in cfg['ores']}
    evaporates = {'carnallite_evaporate', 'rocksalt_evaporate', 'saltpeter_evaporate'}
    require(len(names) == 41, 'Review changed IG ore list')
    jars = list((veins.ROOT / 'minecraft/mods').glob('ImmersiveGeology-*.jar'))
    require(len(jars) == 1, 'Expected one ImmersiveGeology JAR')
    with ZipFile(jars[0]) as z:
        for name in sorted(names | evaporates):
            modifier = json.loads(z.read(f'data/immersivegeology/neoforge/biome_modifier/{name}.json'))
            expected = 'surface_structures' if name in evaporates else 'underground_ores'
            require(modifier.get('step') == expected and modifier.get('features') == 'immersivegeology:' + name,
                    f'Review changed native IG modifier: {name}')
        tag = json.loads(z.read('data/c/tags/block/ore_block.json'))['values']
        detectable = {v['id'] if isinstance(v, dict) else v for v in tag}
        poor = changes[CONFIGURED + 'weathered_contact']['config']['hosts']
        blocks = {ore['block'] for row in poor for ore in row['ores']}
        require(len(blocks) == 6 and blocks <= detectable and all('_poor_ore_block_' in b for b in blocks),
                'Review shallow IG ore grade and prospector tag')


def estimate(changes):
    # IGOreGenUtils.noise tapers at r>16 and vanishes at r>=24. Vary the
    # fraction of that disk passing both host and attenuated noise > 0.4.
    area = sum(x*x + z*z < 24**2 for x in range(-24, 24) for z in range(-24, 24))
    print(f'Scenarios, not measured yields. {area} cells/layer. '
          'Expected blocks per attempt at 5% / 10% / 20% eligible cells.')
    for name in PARAMS:
        config = changes[CONFIGURED + name]['config']
        capacity = area * (2 * config['half_height'] + 1) * config['density']
        for row in config['hosts']:
            print(name, row['host'], '(single-host scenario)')
            for ore in row['ores']:
                amount = capacity * ore['weight'] / 100
                print(' ', ore['block'], ' / '.join(f'{amount * f:.1f}' for f in (.05, .10, .20)))


def verify(files, changes, installed):
    for key, expected in files.items():
        path = veins.PACK / (key + '.json')
        staged = OVERLAY / (key + '.json')
        if not installed and (key in changes or staged.exists()):
            path = staged
        require(path.is_file() and json.loads(path.read_text('utf8')) == expected,
                f'Missing or mismatched JSON: {path}')
    # Catch stale renamed modifiers registering existing veins a second time.
    modifiers = {}
    for root in ([veins.PACK] if installed else [veins.PACK, OVERLAY]):
        for path in (root / 'neoforge/biome_modifier').rglob('*.json'):
            modifiers[path.relative_to(root)] = json.loads(path.read_text('utf8'))
    counts = Counter()
    for data in modifiers.values():
        if data.get('type') == 'neoforge:add_features':
            refs = data['features']
            counts.update([refs] if isinstance(refs, str) else refs)
    for name in PARAMS:
        ref = 'crust_to_cosmos:veins/' + name
        require(counts[ref] == 1, f'Expected one modifier reference to {ref}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--stage', action='store_true', help='create overlay JSON only')
    mode.add_argument('--installed', action='store_true', help='read deployed data instead of overlay')
    parser.add_argument('--estimate', action='store_true', help='show yield sensitivity')
    parser.add_argument('--dump', type=Path, help='check companion worldgen all true dump')
    args = parser.parse_args()
    base, changes = build()
    files = base | changes
    veins.audit(base)  # Includes every host and ore referenced by this subset.
    check_native(changes)
    if args.stage:
        for key, value in changes.items():
            path = OVERLAY / (key + '.json')
            require(path.resolve() == path, f'Unexpected redirected output: {path}')
            require(not path.exists() or json.loads(path.read_text('utf8')) == value,
                    f'Conflicting overlay, review before regenerating: {path}')
        for key, value in changes.items():
            path = OVERLAY / (key + '.json')
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('x', encoding='utf8', newline='\n') as f:
                    json.dump(value, f, indent=2, ensure_ascii=False)
                    f.write('\n')
    verify(files, changes, args.installed)
    print(f'{len(files)} JSON verified, {len(changes)} replacements. '
          f'IG 41 ores + 3 evaporates, {len(PARAMS)} associated veins. '
          f'Checked {veins.PACK if args.installed else OVERLAY}')
    if args.estimate:
        estimate(changes)
    if args.dump:
        associated = {'crust_to_cosmos:veins/' + n: changes[CONFIGURED + n]['config'] for n in PARAMS}
        veins.check_dump(args.dump, associated)


if __name__ == '__main__':
    main()
