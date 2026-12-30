"""Read-only non-block loot and quest target audit (run after quest generation).
python -B tools/quest_sources.py --check
python -B tools/quest_sources.py --main
python -B tools/quest_sources.py press_board pneumaticcraft:logistics_core
python -B tools/quest_sources.py --gaps
--snapshot prints the candidate baseline as JSON for manual review. No files written.
Use CTC_MINECRAFT_CLIENT_JAR outside Prism. CTC_NEOFORGE_UNIVERSAL_JAR
overrides the Prism NeoForge 21.1.268 path (tags only). Queries and --gaps need Node.
Same-path JARs are alternatives, not a prediction of runtime load order. KubeJS
loot data shadows all JAR copies. Quest item_tag candidates union nested item
tags, including optional members, ignoring replace, remove, conditions and scripts.
No pool weighting, condition evaluation, loot or recipe tag expansion,
table reference traversal, trade, structure, dynamic or player transfer simulation.
"""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from ground_check import FALSE, ROOT, generated
from local_mc import client_jar
from quest_route import campaign, catalog, upstream
from route_scan import ends

RESOURCE = re.compile(r'data/[^/]+/(loot_table/(?!blocks/)|loot_modifiers/).+\.json')
TAG = re.compile(r'data/([^/]+)/tags/item/(.+)\.json')
BASELINE = Path(__file__).with_suffix('.json')


def entries(row):
    if isinstance(row, list):
        for child in row:
            yield from entries(child)
    elif isinstance(row, dict):
        if row.get('type') in ('item', 'minecraft:item'):
            yield row['name']
        for child in row.values():
            yield from entries(child)


def add_tag(tags, match, content):
    key = match[1] + ':' + match[2]
    for entry in json.loads(content).get('values', []):
        value = entry['id'] if isinstance(entry, dict) else entry
        prefix = '#' if value.startswith('#') else ''
        name = value.removeprefix('#')
        tags[key].add(prefix + (name if ':' in name else 'minecraft:' + name))


def members(tags, key):
    found, seen, pending = set(), set(), [key]
    while pending:
        tag = pending.pop()
        if tag in seen:
            continue
        seen.add(tag)
        for value in tags.get(tag, ()):
            if value.startswith('#'):
                pending.append(value[1:])
            else:
                found.add(value)
    return found


def neoforge_jar(client):
    override = os.environ.get('CTC_NEOFORGE_UNIVERSAL_JAR')
    relative = 'net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar'
    if override:
        path = Path(override).expanduser()
    else:
        path = client.parents[4] / relative if len(client.parents) > 4 else None
    if not path or not path.is_file():
        raise FileNotFoundError('Set CTC_NEOFORGE_UNIVERSAL_JAR to neoforge-21.1.268-universal.jar')
    return path


def scan(jars, data, tag_only=None):
    if not data.is_dir():
        raise FileNotFoundError(data)
    raw = Counter()
    tags = defaultdict(set)
    for file in data.glob('*/tags/item/**/*.json'):
        match = TAG.fullmatch(file.relative_to(data.parent).as_posix())
        if match:
            add_tag(tags, match, file.read_bytes())
    explicit = set()
    sources = defaultdict(set)
    overrides = {p.relative_to(data.parent).as_posix(): p for p in data.rglob('*.json')
                 if RESOURCE.fullmatch(p.relative_to(data.parent).as_posix())}

    def add(origin, path, content):
        try:
            for item in entries(json.loads(content)):
                if ":" in item:
                    explicit.add(item)
                else:
                    item = "minecraft:" + item
                sources[item].add((path, origin))
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f'{origin} / {path}: {exc}') from exc

    for jar in [*jars, tag_only]:
        if jar is None:
            continue
        with ZipFile(jar) as archive:
            for info in archive.infolist():
                path = info.filename
                if match := TAG.fullmatch(path):
                    add_tag(tags, match, archive.read(info))
                elif jar != tag_only and RESOURCE.fullmatch(path):
                    raw[path.split('/')[2]] += 1
                    if path not in overrides:
                        add(jar.name, path, archive.read(info))
    for path, file in overrides.items():
        add('kubejs', path, file.read_bytes())
    return sources, raw, len(overrides), explicit, tags


def baseline(sources, targets, required):
    # Compare per source, so an additional pool file for an existing item is visible.
    return {item: {'main': sorted(targets[item] & required),
                   'sources': sorted(f'{origin} {path}' for path, origin in sources[item])}
            for item in sorted(sources.keys() & targets.keys())}


def tag_baseline(sources, filters, required, tags):
    rows = {}
    for tag, keys in sorted(filters.items()):
        items = members(tags, tag)
        rows['#' + tag] = {
            'tasks': sorted(keys), 'main': sorted(keys & required),
            'members': sorted(items),
            'sources': sorted(f'{item} {origin} {path}' for item in items
                              for path, origin in sources.get(item, ())),
        }
    return rows


def changes(old, new):
    for item in sorted(old.keys() | new.keys()):
        for field in ('main', 'sources', 'tasks', 'members'):
            before = set(old.get(item, {}).get(field, []))
            after = set(new.get(item, {}).get(field, []))
            for sign, diff in [('+', after - before), ('-', before - after)]:
                for value in sorted(diff):
                    yield f'{sign} {item} {field} {value}'


def consumers(rows):
    uses = defaultdict(list)
    for rid, recipe in sorted(rows.items()):
        if recipe.get('neoforge:conditions') == FALSE:
            continue
        inputs, outputs = ends(recipe)
        for item in inputs:
            uses[item].append((rid, sorted(outputs)))
    return uses


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('queries', nargs='*', help='quest keys or namespaced item IDs')
    parser.add_argument('--check', action='store_true', help='exit 1 on changed candidates or main targets')
    parser.add_argument('--main', action='store_true', help='list candidates on the deep_exit path')
    parser.add_argument('--gaps', action='store_true', help='list untargeted loot with a sample pack recipe. Query its ID for details')
    parser.add_argument('--snapshot', action='store_true', help='print baseline JSON only')
    args = parser.parse_args()
    if args.snapshot and (args.queries or args.check or args.main or args.gaps):
        parser.error('--snapshot must be used alone')
    tag_targets = {}
    tasks = catalog(tag_targets=tag_targets)[1]
    filters = defaultdict(set)
    for key, tags in tag_targets.items():
        for tag in tags:
            filters[tag].add(key)
    stage = {q['id']: page['stage'] for _, _, page in campaign.read_pages() for q in page['quests']}
    required = upstream(tasks, 'deep_exit')
    targets = defaultdict(set)
    for key, task in tasks.items():
        for item in task[3]:
            targets[item].add(key)
    mods = sorted((ROOT / 'mods').glob('*.jar'))
    client = client_jar()
    sources, raw, count, explicit, tags = scan([client, *mods], ROOT / 'kubejs/data', neoforge_jar(client))
    current = baseline(sources, targets, required)
    tag_rows = tag_baseline(sources, filters, required, tags)
    combined = current | tag_rows
    if args.snapshot:
        print(json.dumps(combined, ensure_ascii=False, indent=2))
        return 0
    route = {item for item, row in current.items() if row['main']}
    print(f'mods={len(mods)} raw_tables={raw["loot_table"]} raw_modifiers={raw["loot_modifiers"]} '
          f'kubejs={count} targets={len(targets)} candidates={len(current)} main={len(route)}')
    print(f'Namespaced names only: candidates={len(explicit & current.keys())} main={len(explicit & route)}',
          'Added by default namespace:', ', '.join(sorted(current.keys() - explicit)) or '-')
    via = defaultdict(set)
    for label, row in tag_rows.items():
        for item in row['members']:
            via[item].update((key, label) for key in row['tasks'])
    hits = via.keys() & sources.keys()
    main_hits = {item for item in hits if any(key in required for key, _ in via[item])}
    print(f'item_tag: quests={len(tag_targets)} filters={sum(map(len, tag_targets.values()))} '
          f'tags={len(filters)} members={len(via)} candidates={len(hits)} main={len(main_hits)} '
          f'combined={len(current.keys() | hits)} combined_main={len(route | main_hits)}')
    print('Tags union all item data. Conditions, replace/remove, scripts and availability unverified.')
    for label, row in tag_rows.items():
        if not row['members']:
            print('No static members:', label, *row['tasks'])
    failed = False
    if args.check:
        for diff in changes(json.loads(BASELINE.read_bytes()), combined):
            print(diff)
            failed = True
    selected = route | main_hits if args.main else set()
    uses = {}
    if args.queries or args.gaps:
        uses = consumers(generated()[0])
        print('Uses: explicit pack recipe inputs only. Missing targets may still have quest guidance.')
    if args.gaps:
        gaps = (sources.keys() & uses.keys()) - targets.keys()
        print('Loot with pack uses and no direct target:', len(gaps))
        print('Possible tag targets:', len(gaps & hits), 'Remaining:', len(gaps - hits))
        for item in sorted(gaps):
            rid, outputs = uses[item][0]
            labels = [f'{key} {tag}' for key, tag in sorted(via.get(item, ()))]
            print(item, f'({len(uses[item])} uses)', rid, '->', ', '.join(outputs) or '?', *labels)
    for query in args.queries:
        if query in tasks:
            selected.update(tasks[query][3])
            for tag in sorted(tag_targets.get(query, ())):
                items = set(tag_rows['#' + tag]['members'])
                print(query, '#' + tag, len(items), 'members, loot matches:', len(items & hits))
                selected.update(items)
            if not tasks[query][3] and query not in tag_targets:
                print(query, 'no explicit target')
        elif query in sources or query in targets or query in uses or query in via:
            selected.add(query)
        else:
            print(query, 'unknown item or quest')
            failed = True
    for item in sorted(selected):
        keys = sorted(targets.get(item, ()), key=lambda key: (stage[key], key))
        tagged = sorted(via.get(item, ()))
        stages = [stage[key] for key in keys] + [stage[key] for key, _ in tagged]
        print(item, 'first candidate stage=' + str(min(stages)) if stages else 'no static target')
        for key, tag in tagged:
            print('  tag candidate', stage[key], key, tag, 'main' if key in required else 'side')
        for key in keys:
            print('  quest', stage[key], key, 'main' if key in required else 'side')
        for path, origin in sorted(sources.get(item, ())):
            print('  loot', origin, path)
        if item not in sources:
            print('  no explicit loot entry')
        for rid, outputs in uses.get(item, ()):
            downstream = sorted({key for out in outputs for key in targets.get(out, ())})
            print('  use', rid, '->', ', '.join(outputs) or '?', ' '.join(downstream))
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
