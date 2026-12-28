"""Generate and audit the CTC vein data. Python 3.11+, no external modules.

Run from the instance directory. --write regenerates legacy JSON only.
Use ig_veins.py for companion 0.5.0 associated veins.
--dump DIR checks a fresh '/ctc dump worldgen all true' after a world restart.
"""
import argparse
from local_mc import client_jar
import json
import re
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'minecraft/kubejs/data/crust_to_cosmos'
MC = 'minecraft:'
CTC = 'crust_to_cosmos:'
ANY = {'type': 'neoforge:any'}
BIOMES = {
    'overworld': '#minecraft:is_overworld',
    'the_nether': '#minecraft:is_nether',
    'the_end': '#minecraft:is_end',
    'otherside': ['deeperdarker:' + k for k in
                  ['blooming_caverns', 'deeplands', 'echoing_forest', 'overcast_columns']],
}

# Named targets only. Do not remove e.g. ore_gravel, ore_mud, or a structure using ores.
def ids(namespace, *names):
    return [f'{namespace}:{name}' for name in names]


VANILLA = ids('minecraft', *('ore_' + k for k in (
    'coal_lower coal_upper copper copper_large diamond diamond_buried diamond_large '
    'diamond_medium emerald gold gold_extra gold_lower iron_middle iron_small iron_upper '
    'lapis lapis_buried redstone redstone_lower gold_deltas gold_nether quartz_deltas '
    'quartz_nether ancient_debris_large debris_small').split()))

MEK = ids('mekanism', *('ore_' + k for k in (
    'tin_small tin_large osmium_upper osmium_middle osmium_small uranium_small '
    'uranium_buried lead_normal fluorite_normal fluorite_buried').split()))
DUPLICATES = [
    *MEK, *ids('mekmm', 'ore_silver_small', 'ore_silver_large'),
    *ids('enderio_evolution', 'silver_ore', 'silver_ore_extra', 'silver_ore_lower'),
    *ids('oritech', 'ore_nickel', 'ore_platinum', 'uranium_patch'),
    *ids('adv_rocketry', 'aluminum_ore', 'tin_ore', 'titanium_ore'),
    'immersive_mechanical:chrome_ore_large',
]
REDIRECTED = [
    *VANILLA,
    *ids('immersiveengineering', 'bauxite', 'deep_nickel', 'nickel', 'lead', 'silver', 'uranium'),
    'actuallyadditions:ore_black_quartz',
    *ids('adv_rocketry', 'dilithium_ore', 'iridium_ore'),
    *ids('draconicevolution', 'overworld_draconium_ore', 'nether_draconium_ore', 'end_draconium_ore'),
    *ids('malum', 'ore_brilliant', 'cthonic_gold_ore', 'ore_natural_quartz', 'ore_soulstone', 'blazing_quartz_ore'),
    *ids('matteroverdrive', 'dilithium_ore', 'tritanium_ore'),
    'ultimatesolarpanels:iridium_ore',
    *ids('oritech', 'resource_node_common', 'resource_node_other', 'resource_node_rare'),
    *ids('powah', 'uraninite_ore', 'uraninite_ore_dense', 'uraninite_ore_poor', 'dry_ice'),
    *ids('rftoolsbase', 'dimshard_dimensions', 'dimshard_end', 'dimshard_nether', 'dimshard_overworld'),
    *ids('mekanism', 'salt', 'salt_retrogen'), *(k + '_retrogen' for k in MEK),
    *[f'deeperdarker:{base}_{ore}' for base in ['gloomslate', 'sculk']
      for ore in 'coal copper diamond emerald gold iron lapis redstone'.split()],
]
# These can live inside optional built-in data packs or disappear after a mod change.
OPTIONAL = [
    'terralith:cave/fungal/ore_coal_extra', 'create:zinc_ore', 'quark:ore_lapis_extra',
    *ids('tectonic', 'ore_diamond', 'ore_diamond_buried', 'ore_diamond_large', 'ore_diamond_medium',
         'ore_gold', 'ore_gold_extra', 'ore_lapis', 'ore_lapis_buried', 'ore_redstone', 'ore_redstone_lower'),
]

# Each roll makes ONE coherent ore body. Targets specify host-specific fractions of
# the body, not independent placement attempts. Unassigned material stays in situ.
STONE, DEEP = 'minecraft:stone', 'minecraft:deepslate'
NETHER, END = 'minecraft:netherrack', 'minecraft:end_stone'
SCULK, GLOOM = 'deeperdarker:sculk_stone', 'deeperdarker:gloomslate'
VEINS = {
    # dimension, rarity (chunks/attempt), center Y range, vanilla ore feature size, host -> mix
    'graphitic_seam': ('overworld', 14, 8, 105, 56, {
        STONE: {'minecraft:coal_ore': 43, 'actuallyadditions:black_quartz_ore': 15,
                'malum:natural_quartz_ore': 13},
    }),
    'soul_quartz': ('overworld', 16, -40, 54, 54, {
        STONE: {'malum:soulstone_ore': 32, 'malum:brilliant_stone': 11,
                'malum:natural_quartz_ore': 16},
        DEEP: {'malum:deepslate_soulstone_ore': 32, 'malum:brilliant_deepslate': 11,
               'malum:deepslate_quartz_ore': 16, 'malum:cthonic_gold_ore': 9},
    }),
    'redstone_lapis': ('overworld', 10, -53, 23, 56, {
        STONE: {'minecraft:redstone_ore': 39, 'minecraft:lapis_ore': 11,
                'rftoolsbase:dimensionalshard_overworld': 6},
        DEEP: {'minecraft:deepslate_redstone_ore': 39, 'minecraft:deepslate_lapis_ore': 11,
               'rftoolsbase:dimensionalshard_overworld': 6},
    }),
    'kimberlite': ('overworld', 32, -55, -12, 54, {
        DEEP: {'minecraft:deepslate_diamond_ore': 4, 'minecraft:deepslate_emerald_ore': 4,
               'minecraft:deepslate_coal_ore': 28, 'malum:cthonic_gold_ore': 6},
    }),
    # Retain the feature ID for existing worlds. The removed sapphire share stays stone.
    'sapphire': ('overworld', 45, 5, 90, 50, {
        STONE: {'minecraft:emerald_ore': 12,
                'minecraft:lapis_ore': 22, 'malum:brilliant_stone': 8},
    }),
    'lithium_pegmatite': ('overworld', 52, 5, 56, 54, {
        STONE: {'adv_rocketry:dilithium_ore': 22, 'adv_rocketry:iridium_ore': 7,
                'matteroverdrive:dilithium_ore': 15, 'matteroverdrive:tritanium_ore': 22},
    }),
    # A prospector kit can detect all three IG ores from the surface. Poor grade
    # covers the first iron, copper and blueprint lead without replacing full IG lodes.
    # The two bounds here are offsets below OCEAN_FLOOR_WG, not absolute Y.
    'weathered_contact': ('overworld', 56, -16, -12, 58, {
        host: {f'immersivegeology:minecraft_poor_ore_block_{mineral}_{host.removeprefix(MC)}': share
               for mineral, share in [('hematite', 44), ('cuprite', 22), ('lead', 7)]}
        for host in (STONE, DEEP)
    }),
    'blazing_quartz': ('the_nether', 9, 12, 111, 56, {
        NETHER: {'minecraft:nether_quartz_ore': 42, 'malum:blazing_quartz_ore': 19,
                 'rftoolsbase:dimensionalshard_nether': 7},
    }),
    'refractory_seam': ('the_nether', 48, 10, 44, 54, {
        NETHER: {'minecraft:ancient_debris': 6,
                 'ultimatesolarpanels:iridium_ore': 8, 'minecraft:nether_quartz_ore': 28},
    }),
    'astral_seam': ('the_end', 19, 36, 68, 58, {
        # Keep the original 21% shard share. Only AR cargo supplies draconium.
        END: {'rftoolsbase:dimensionalshard_end': 21},
    }),
    'echoing_seam': ('otherside', 20, 9, 84, 56, {
        base: {f'deeperdarker:{base.split(":")[1]}_{ore}_ore': share for ore, share in
               [('redstone', 27), ('lapis', 13), ('diamond', 8), ('emerald', 7), ('coal', 12)]}
        for base in [SCULK, GLOOM]
    }),
}


def ore(mix, size):
    targets = []
    for host, rows in mix.items():
        remaining = 100
        for block, share in rows.items():
            assert 0 < share <= remaining and block not in mix
            # OreFeature evaluates targets in order and stops after a match.
            probability = round(share / remaining, 7)
            remaining -= share
            target = {'predicate_type': 'minecraft:random_block_match',
                      'block': host, 'probability': probability}
            targets.append({'target': target, 'state': {'Name': block}})
    return {'type': 'minecraft:ore', 'config': {
        'size': size, 'discard_chance_on_air_exposure': 0.0, 'targets': targets}}


def build():
    files = {}
    modifier = 'neoforge/biome_modifier/'
    groups = {
        'remove_duplicate_overworld_ores': DUPLICATES,
        'remove_duplicate_end_ores': ['oritech:ore_platinum_end'],
        'remove_scattered_ores': sorted(REDIRECTED),
        'remove_optional_ores': '#crust_to_cosmos:optional_scattered_ores',
    }
    for key, features in groups.items():
        files[modifier + key] = {'type': 'neoforge:remove_features', 'biomes': ANY, 'features': features}
    files['tags/worldgen/placed_feature/optional_scattered_ores'] = {
        'replace': False, 'values': [{'id': k, 'required': False} for k in OPTIONAL]}
    additions = {}

    def add(name, where, step, definition, placement):
        key = 'veins/' + name
        files['worldgen/configured_feature/' + key] = definition
        files['worldgen/placed_feature/' + key] = {'feature': CTC + key, 'placement': placement}
        additions.setdefault((where, step), []).append(CTC + key)

    for name, (where, rarity, low, high, size, mix) in VEINS.items():
        assert 1 < rarity and 40 <= size <= 64 and low < high
        if name == 'weathered_contact':
            assert -16 <= low < high < 0
            height = [
                {'type': 'minecraft:heightmap', 'heightmap': 'OCEAN_FLOOR_WG'},
                {'type': 'minecraft:random_offset', 'xz_spread': 0,
                 'y_spread': {'type': 'minecraft:uniform', 'min_inclusive': low, 'max_inclusive': high}},
            ]
        else:
            height = [{'type': 'minecraft:height_range', 'height': {
                'type': 'minecraft:uniform',
                'min_inclusive': {'absolute': low}, 'max_inclusive': {'absolute': high}}}]
        add(name, where, 'underground_ores', ore(mix, size), [
            {'type': 'minecraft:rarity_filter', 'chance': rarity},
            {'type': 'minecraft:in_square'},
            *height,
            {'type': 'minecraft:biome'},
        ])

    # Preserve Oritech deep-drill nodes and oil overlays. Strip the independent,
    # mineable vanilla metal/diamond boulders above them.
    with zipfile.ZipFile(next((ROOT / 'minecraft/mods').glob('oritech-neoforge-*.jar'))) as z:
        for tier in ['common', 'other', 'rare']:
            name = 'resource_node_' + tier
            base = 'data/oritech/worldgen/'
            config = json.loads(z.read(base + 'configured_feature/' + name + '.json'))
            assert config['type'] == 'oritech:resource_node'
            config['config']['boulderOres'] = ['minecraft:deepslate', 'minecraft:tuff']
            placement = json.loads(z.read(base + 'placed_feature/' + name + '.json'))['placement']
            add(name, 'overworld', 'top_layer_modification', config, placement)

    for (where, step), features in additions.items():
        files[f'{modifier}veins/{where}_{step}'] = {
            'type': 'neoforge:add_features', 'biomes': BIOMES[where], 'features': features, 'step': step}
    return files


def audit(files):
    placed, blocks, biomes = set(), set(), set()
    if not (ROOT / 'minecraft/mods').exists():
        raise SystemExit('Run in a staged Prism instance with mods installed.')
    vanilla = client_jar()
    for jar in [vanilla, *(ROOT / 'minecraft/mods').glob('*.jar')]:
        with zipfile.ZipFile(jar) as z:
            for k in z.namelist():
                if not k.endswith('.json'):
                    continue
                m = re.fullmatch(r'data/([^/]+)/worldgen/(placed_feature|biome)/(.+)\.json', k)
                if m:
                    target = placed if m[2] == 'placed_feature' else biomes
                    target.add(m[1] + ':' + m[3])
                n = re.fullmatch(r'assets/([^/]+)/blockstates/(.+)\.json', k)
                if n:
                    blocks.add(n[1] + ':' + n[2])
    removed = set(REDIRECTED + DUPLICATES + ['oritech:ore_platinum_end'])
    targets = {x for _, _, _, _, _, mix in VEINS.values() for host, rows in mix.items() for x in [host, *rows]}
    missing = (removed - placed) | (targets - blocks) | (set(BIOMES['otherside']) - biomes)
    if missing:
        raise SystemExit(f'Missing worldgen references: {sorted(missing)}')
    ig = tomllib.loads((ROOT / 'minecraft/config/immersivegeology-server.toml').read_text(encoding='utf8'))
    assert not ig['global_settings']['disable_mineral_generation']
    assert all(v['canSpawn'] and v['generation_chance'] > 0 and v['vein_size'] > 0 for v in ig['ores'].values())
    print(f'IG ores: {len(ig["ores"])}. Removed placed features: {len(removed)} + {len(OPTIONAL)} optional.')
    print(f'Mixed veins: {len(VEINS)}. Checked blocks including host rocks: {len(targets)}.')


def check_dump(directory, associated=None):
    def read(filename):
        return json.loads((directory / filename).read_text(encoding='utf8'))

    index = read('_index.json')
    if not index['all_features_included']:
        raise SystemExit('Need /ctc dump worldgen all true after reopening the world.')
    banned = set(REDIRECTED + DUPLICATES + OPTIONAL + ['oritech:ore_platinum_end'])
    expected = {'minecraft:overworld': {
        'immersivegeology:hematite': None, 'immersivegeology:cuprite': None,
        'immersivegeology:bituminous': None, 'immersiveengineering:mineral_veins': None,
        'immersivepetroleum:reservoir': None,
        **{CTC + 'veins/resource_node_' + k: None for k in ['common', 'other', 'rare']},
    }}
    for name, (where, _, _, _, size, _) in VEINS.items():
        dim = ('deeperdarker:' if where == 'otherside' else MC) + where
        key = CTC + 'veins/' + name
        expected.setdefault(dim, {})[key] = associated[key]['size'] if associated else size

    ig = tomllib.loads((ROOT / 'minecraft/config/immersivegeology-server.toml').read_text(encoding='utf8'))
    ig_keys = [name.lower() for name in ig['ores']] + [
        'carnallite_evaporate', 'rocksalt_evaporate', 'saltpeter_evaporate']
    expected['minecraft:overworld'].update({'immersivegeology:' + k: None for k in ig_keys})
    # These deposits occur as part of a terrain decoration, geode, or structure.
    retained = set(ids('malum', 'quartz_geode', 'deepslate_quartz_geode') + ids('terralith',
        'skylands/floating_islands', 'skylands/spring/floating_islands', 'skylands/summer/floating_islands',
        'volcano/top_secret_do_not_touch', 'taiga/mega/boulders', 'mountains/emerald/emerald_geode'
    ) + ['unusualend:bouncy_gloopslate_patchs'])
    errors = []
    for row in index['dimensions']:
        dim = row['dimension']
        data = read(row['file'])
        if data['dimension'] != dim or data['parse_error_count']:
            errors.append(f'{dim}: invalid report or parse errors')
        features = {f['placed_feature']: f for f in data['all_features']}
        if associated:
            for f in data['all_features']:
                key = f['placed_feature']
                if key in associated and (f['feature_type'] != CTC + 'ig_associated_vein'
                                          or f['step'].lower() != 'underground_decoration'
                                          or f['configured_feature'] != key):
                    errors.append(f'{dim}: unexpected associated vein registration {key}')
        for name in sorted(banned.intersection(features)):
            errors.append(f'{dim}: retained {name}')
        for name, size in expected.pop(dim, {}).items():
            if name not in features:
                errors.append(f'{dim}: missing {name}')
            elif size and features[name].get('vein_size') != size:
                errors.append(f'{dim}: unexpected size {name}')
        sources = {s['placed_feature'] for ore_row in data['ores'] for s in ore_row['sources']}
        for name in sorted(sources - retained):
            if not name.startswith(CTC + 'veins/'):
                errors.append(f'{dim}: review new ore source {name}')
        candidates = sorted(key for key, v in features.items() if
                            v.get('feature_type') in ('minecraft:ore', 'minecraft:scattered_ore')
                            and not key.startswith(CTC))
        print(f'{dim}: {len(features)} features. Review residual ore types: {candidates}')
    if expected:
        errors.append(f'Missing dimensions: {sorted(expected)}')
    if errors:
        raise SystemExit('\n'.join(errors))
    print('Worldgen feature checks passed.')


def guard_legacy_write():
    # Preflight the entire set before writing even the first unrelated modifier.
    expected = {f'worldgen/configured_feature/veins/{name}': ('type', 'minecraft:ore')
                for name in VEINS}
    expected.update({f'neoforge/biome_modifier/veins/{where}_underground_ores':
                     ('step', 'underground_ores') for where in BIOMES})
    for name, (field, value) in expected.items():
        path = PACK / (name + '.json')
        if path.is_file() and json.loads(path.read_text('utf8')).get(field) != value:
            raise SystemExit(f'Refusing legacy overwrite of {path}. Use tools/ig_veins.py.')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--write', action='store_true')
    p.add_argument('--dump', type=Path)
    a = p.parse_args()
    if a.write:
        guard_legacy_write()
    files = build()
    audit(files)
    for name, data in files.items():
        path = PACK / (name + '.json')
        if a.write:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
        if not path.exists() or json.loads(path.read_text(encoding='utf8')) != data:
            raise SystemExit(f'Generated data differs: {path}')
    print(f'{len(files)} JSON files verified.')
    if a.dump:
        check_dump(a.dump)


if __name__ == '__main__':
    main()
