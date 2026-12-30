"""Audit draconium ingress offline. Run python -B tools/draconium_check.py [--loot].

Reads installed JARs and generated pack files. --loot also checks compressed
structures, loot tables and functions. No game, instance or save is changed.
"""
import argparse
import gzip
import hashlib
import json
import re
import subprocess
from zipfile import ZipFile

from campaign_check import check_assets
from ground_check import EVENTS, FALSE, ROOT, generated, require
from industry.matter import check_sources as check_matter
from ore_balance_check import check_replication
from route_scan import ends, index_jars

CT = 'crust_to_cosmos:'
DE = 'draconicevolution:'
DATA = ROOT / 'kubejs/data'
FIXES = ROOT / 'kubejs/server_scripts/fixes'
ROCK, CONCENTRATE, DUST = CT+'dragon_breccia', CT+'dragon_concentrate', DE+'draconium_dust'
HOSTS = dict(overworld='cobblestone', deepslate='cobbled_deepslate', nether='netherrack', end='end_stone')
ORES = {DE + host + '_draconium_ore' for host in HOSTS}
METALS = {'#c:' + tag + '/draconium': DE + 'draconium_' + item
          for tag, item in [('dusts', 'dust'), ('nuggets', 'nugget'), ('ingots', 'ingot'), ('storage_blocks', 'block')]}
MATERIALS = {ROCK, CONCENTRATE, *METALS, *METALS.values(), *ORES, '#c:ores/draconium'}


def check_recipes():
    jar, tags, _, skipped = index_jars()
    require(not skipped, f'Unparsed JAR recipes/tags: {skipped[:5]}')
    changes, _ = generated()
    samples = check_replication()
    registered, _ = check_assets()
    require(samples <= registered.keys(), f'Missing MekMM sample items: {samples - registered.keys()}')
    require(samples.isdisjoint(MATERIALS), 'Draconium in MekMM sample list')
    require(not any(tags.get(item) for item in samples), 'Review new tags on MekMM samples')
    require(not changes.keys() & {'mekmm:replicator', 'mekmm:nucleosynthesizing/uu_matter',
                                  'mekmm:chemical_conversion/uuitem_to_uuchemical', 'mekmm:oxidizing/uu_matter'},
            'Review overrides to MekMM replication or fuel')
    fuel = {'mekmm:uu_matter', 'mekmm:empty_crystal', 'mekmm:scrap', 'mekmm:scrap_box', 'mekanism:antimatter'}
    made, used = set(), set()
    for tag, item in METALS.items():
        require({k for k, v in tags.items() if tag in v} == {item}, 'Review substitutions in ' + tag)
    for key in (DE+'components/draconium_ingot_from_ore', 'industrialforegoing:laser_drill_ore/ores/draconium',
                *('envirotech:envirotech/void_miner_drops/ore/' + name for name in
                  ['overworld/de_draconium', 'overworld/de_draconium_deepslate',
                   'nether/de_draconium', 'end/de_draconium'])):
        require(changes[key] == {'type': jar[key]['type'], 'neoforge:conditions': FALSE}, 'Unblocked ' + key)
    bee = 'productivebees:centrifuge/draconicevolution/honeycomb_draconium'
    require(changes[bee] == dict(jar[bee], outputs=[{'item': {'item': 'productivebees:wax'}}]), bee)
    preserved = {DE + k for k in ('components/draconium_ingot_from_dust', 'compress/draconium_ingot',
                                 'decompress/draconium_ingot', 'compress/draconium_block',
                                 'decompress/draconium_nugget')}
    require(preserved <= jar.keys() and not preserved & changes.keys(), 'Review smelting or unpacking')
    processing = set()
    parent_tags = set().union(*(tags[item] for item in MATERIALS))
    valid_inputs = {CONCENTRATE: ROCK, DUST: CONCENTRATE, DE+'draconium_ingot': CONCENTRATE}
    for key, row in (jar | changes).items():
        if row.get('neoforge:conditions') == FALSE:
            continue
        inputs, outputs = ends(row)
        made.update((outputs - inputs) & samples)
        if inputs & samples:
            used.update(inputs & samples)
            require(inputs - samples, 'Review recipe using only replicable parts: ' + key)
            require(not outputs & fuel, 'MekMM sample to fuel: ' + key)
        require(not (inputs | outputs) & (ORES | {'#c:ores/draconium'}), 'Old ore route: ' + key)
        for item in outputs & (MATERIALS | parent_tags):
            if key in preserved:
                continue
            require(valid_inputs.get(item) in inputs, f'Unexpected source: {key} -> {item} from {sorted(inputs)}')
            if item == DE+'draconium_ingot':
                require(row['type'] == CT+'plasma_refining_tower', 'Review direct ingot route ' + key)
            processing.add(key)
    require(made == used == samples, f'Review MekMM samples: no source {samples - made}, no use {samples - used}')
    require({CT+'reef/dragon_concentrate', CT+'reef/draconium_dust'} <= processing, 'Missing first line')
    print('Processing:', ', '.join(sorted(processing)))


def check_seam(seam):
    config = seam['config']
    require(seam['type'] == CT+'ig_associated_vein' and config['dimension'] == 'minecraft:the_end'
            and config['density'] == 0.19 and config['hosts'] == [{
                'host': 'minecraft:end_stone',
                'ores': [{'block': 'rftoolsbase:dimensionalshard_end', 'weight': 21}],
            }], 'Review astral_seam dimension, density, host and weighted ores')


def check_world():
    pack = DATA / 'crust_to_cosmos'
    removed = json.loads((pack / 'neoforge/biome_modifier/remove_scattered_ores.json').read_text('utf8'))
    require(removed['type'] == 'neoforge:remove_features' and removed['biomes'] == {'type': 'neoforge:any'}
            and ORES - {DE+'deepslate_draconium_ore'} <= set(removed['features']), 'Check DE placed features')
    seam = json.loads((pack / 'worldgen/configured_feature/veins/astral_seam.json').read_text('utf8'))
    check_seam(seam)
    reef = pack / 'adv_rocketry/asteroid/draconium_reef.json'
    spec = json.loads(reef.read_text('utf8'))
    require(spec['base'] == ROCK and spec['required_artifacts'] == [{'id': CT+'resonance_probe', 'count': 1}],
            'Review asteroid cargo or probe')
    for file in DATA.rglob('*.json'):
        if file == reef or file == pack / 'neoforge/biome_modifier/remove_scattered_ores.json':
            continue
        text = file.read_text('utf8')
        require(not any('"' + item.lstrip('#') + '"' in text for item in MATERIALS), 'Data source: ' + str(file))
    overrides = json.loads(subprocess.check_output(['node', '-e', EVENTS, str(FIXES / 'draconium_ores.js')]))
    for registry in ('item', 'block'):
        for tag in ('ores', 'ores/draconium'):
            row = overrides[f'c:tags/{registry}/{tag}']
            require(set(row['remove']) == ORES and not row['values'] and not row.get('replace'), tag)
    for host, rock in HOSTS.items():
        ore = host + '_draconium_ore'
        table = overrides[DE+'loot_table/blocks/'+ore]
        pool, = table['pools']
        entry, = pool['entries']
        silk, normal = entry['children']
        require(entry['type'] == 'minecraft:alternatives' and silk['name'] == DE+ore
                and 'minecraft:silk_touch' in json.dumps(silk['conditions'])
                and normal['name'] == 'minecraft:'+rock and DUST not in json.dumps(table), ore)
    # The event order and public config field were reviewed for this exact binary.
    de, = (ROOT / 'mods').glob('Draconic-Evolution-*.jar')
    require(hashlib.sha256(de.read_bytes()).hexdigest() ==
            'e89f3a23a5478e35099905d7c08f9f6a2ff70289e964904e91f06a7ceeed39b5',
            'Recheck DE LootEventHandler, DEConfig and ore features')
    listener = FIXES / 'draconium_drops.js'
    subprocess.run(['node', '--check', str(listener)], check=True)
    text = listener.read_text('utf8')
    require(all(s in text for s in ('LivingDropsEvent', 'NativeEvents.onEvent(ctcDragonPriority.HIGHEST',
                                    'instanceof ctcEnderDragon', 'instanceof ctcGuardian',
                                    'ctcDEConfig.dragonDustLootModifier = 0')), 'Review drop handler')
    print('World: 3 placed features, 4 legacy ores, 4 tag removals, DE version and listener syntax checked')


def check_loot():
    count = 0
    danger = re.compile(rb'draconium|draconicevolution:|dragon_(?:breccia|concentrate)|c:(?:dusts|ores|ingots|nuggets|storage_blocks)"')
    for jar in (ROOT / 'mods').glob('*.jar'):
        with ZipFile(jar) as z:
            for path in z.namelist():
                if not (path.endswith(('.nbt', '.snbt', '.mcfunction')) or
                        path.endswith('.json') and re.search(r'/(loot|global_loot|trade|reward|structure/)', path)):
                    continue
                if path.startswith('data/draconicevolution/loot_table/blocks/'):
                    continue  # Includes the four replaced ore tables and normal machine self drops.
                raw = z.read(path)
                if raw.startswith(b'\x1f\x8b'):
                    raw = gzip.decompress(raw)
                require(not danger.search(raw), f'Check loot: {jar.name} {path}')
                count += 1
    print(f'Loot, functions and structures checked: {count}')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--loot', action='store_true')
    args = cli.parse_args()
    check_recipes()
    check_world()
    check_matter()
    book = ROOT / 'config/ftbquests/quests'
    for file in (*book.glob('reward_tables/*.snbt'), *book.glob('chapters/*.snbt')):
        text = file.read_text('utf8')
        rewards = text if file.parent.name == 'reward_tables' else '\n'.join(re.findall(r'rewards:\s*\[(.*?)\]', text, re.S))
        require(not re.search(r'draconicevolution:|draconium|dragon_(breccia|concentrate)', rewards), str(file))
    if args.loot:
        check_loot()
    print('Static only. No live tags, event registration, modded machines, JEI or save data checked.')


if __name__ == '__main__':
    main()
