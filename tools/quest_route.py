"""Static task / recipe lookup. Run after the two generators and tools/quests/check.ps1.
python -B tools/quest_route.py press_board crust_to_cosmos:servo_actuator
python -B tools/quest_route.py --summary --check --minimum 3000
Items, task keys and 16-digit FTB IDs work directly. Prefix recipe IDs with @.
Only explicit IDs are linked. Use route_scan.py for tag candidates.
"""
import argparse
from collections import Counter, defaultdict
import re

from ground_check import generated
from industry_build import kind
from quests import campaign
from route_scan import ends, index_jars


ITEM_ID = r'(?:id:\s*"|item\()([a-z0-9_.-]+:[a-z0-9_./-]+)'
ITEM_TAG = r'"ftbfiltersystem:filter":\s*"item_tag\(([a-z0-9_.-]+:[a-z0-9_./-]+)\)"'


def required_items(part, pattern=ITEM_ID):
    """Read top-level elements of tasks, including FTB's multi-line save format."""
    items = set()
    body = part.split('tasks: [', 1)[1]
    level = 0
    for token in re.finditer(r'"(?:\\.|[^"\\])*"|[{}\]]', body):
        char = token[0]
        if char == ']' and not level:
            items.discard('ftbfiltersystem:smart_filter')
            return items
        if char == '{':
            if not level:
                start = token.start()
            level += 1
        elif char == '}':
            level -= 1
            if not level:
                task = body[start:token.end()]
                if not re.search(r'\boptional_task:\s*true\b', task):
                    items.update(re.findall(pattern, task))
    raise ValueError('Unclosed quest tasks list')


def catalog(*, tag_targets=None):
    """Optionally collect simple required item_tag filters separately from exact IDs."""
    # Use the written SNBT as the authority. This reader only handles CTC's two
    # chapter formats. The independent FTB Library audit remains authoritative.
    lang = (campaign.BOOK / 'lang/zh_cn.snbt').read_text('utf8')
    labels = dict(re.findall(r'chapter\.([0-9A-F]{16})\.title: "([^"]+)"', lang))
    aliases, sources = {}, {}
    for _,prefix,page in campaign.read_pages():
        for quest in page['quests']:
            aliases[quest['_uid']] = quest['id']
            sources[quest['id']] = quest['_source']
    tasks = {}
    for file in sorted((campaign.BOOK / 'chapters').glob('*.snbt')):
        head,body = file.read_text('utf8').split('\n\tquests: [',1)
        title = labels[re.search(r'(?m)^\tid: "(.*?)"',head)[1]]
        rows = re.findall(r'(?ms)^\t\t\{\n(.+?)^\t\t\}',body)
        if not rows:
            raise ValueError('Unrecognised chapter ' + file.name)
        for part in rows:
            code = re.search(r'(?m)^\t\t\tid: "(.*?)"',part)[1]
            key = aliases.get(code,code)
            if key in tasks:
                raise ValueError('Duplicate ' + key)
            needs = re.search(r'(?s)\bdependencies: \[(.*?)\]',part)
            deps = re.findall(r'[A-F0-9]{16}',needs[1]) if needs else []
            items = required_items(part)
            source = sources[key]
            tasks[key] = (code,title,source,items,[aliases.get(d,d) for d in deps])
            if tag_targets is not None and 'item_tag(' in part:
                tags = required_items(part, ITEM_TAG)
                if tags:
                    tag_targets[key] = tags
    if set(aliases.values()) - tasks.keys():
        raise ValueError('Missing quests. Regenerate with tools/quests/campaign.py --write')
    return lang,tasks


def source(group):
    if group.startswith('industry/'):
        return 'tools/' + group + '.py'
    return 'minecraft/kubejs/server_scripts/recipe/' + group + '/'


# In each row the first task must use outputs of the others. Check both the
# dependency graph and every edited producer, including its bulk variant.
SUPPLY = {
    "press_board": "press_etched press_transistor press_capacitor",
    "cargo_panel": "press_board press_plastic",
    "l_precise": "cargo_panel",
    "l_electro": "cargo_panel",
    "l_servo": "solar_steel cargo_motor arc_coil",
    "l_hose": "press_tube press_plastic",
    "l_inertial": "l_track beam_crystal",
    "beam_crystal": "arc_enderic solar_hotred",
    "d_binary": "beam_crystal astro_exit",
    "d_probe": "quantum_exit",
    "cosmos_exit": "mill_billet",
    "l_engine": "l_servo",
    "l_nav": "l_inertial l_logic",
    "l_tanks": "l_hose",
    "l_oxygen": {
        "adv_rocketry:oxygen_charger": "l_hose l_tanks l_seal cargo_panel l_board l_frame",
        "adv_rocketry:suit_workstation": "l_board l_frame",
    },
    "s_contact": "forge_graphite",
    "s_manifold": "s_contact",
    "c_programmer": "c_flash cargo_cpu",
    "c_assembler": "c_flash cargo_cpu",
    "d_shell": "l_servo l_inertial cargo_photocell",
    "d_builder": "cargo_advanced_motor cargo_blade",
    "d_drill": "l_servo l_hose s_manifold cargo_blade",
    "d_probe2": "cargo_lensblock d_plate quantum_exit",
}


def upstream(tasks, key):
    seen, pending = set(), [key]
    while pending:
        nxt = pending.pop()
        if nxt not in seen:
            seen.add(nxt)
            pending.extend(tasks[nxt][-1])
    return seen


def verify_supply(tasks, made, routes, supply):
    """A supplier is required for every recipe of the stated product, including batches."""
    checks = 0
    for consumer, inputs in supply.items():
        parents = upstream(tasks, consumer) - {consumer}
        targets = tasks[consumer][3]
        if isinstance(inputs, str) and len(targets) == 1:
            inputs = {next(iter(targets)): inputs}
        if not targets or not isinstance(inputs, dict) or set(inputs) != targets:
            raise ValueError(f'Review products for {consumer}: {sorted(targets)}')
        for product, suppliers in inputs.items():
            producers = made.get(product)
            if not producers or not suppliers.split():
                raise ValueError(f'No edited recipe or suppliers for {consumer} / {product}')
            for supplier in suppliers.split():
                if supplier not in parents:
                    raise ValueError(f'Missing prerequisite {supplier} -> {consumer}')
                for rid in sorted(producers):
                    if not tasks[supplier][3].intersection(routes[rid][0]):
                        raise ValueError(f'Review {supplier} -> {consumer} / {product} at {rid}')
                    checks += 1
    return checks


def verify_links(tasks, made, routes):
    from graphlib import TopologicalSorter
    tuple(TopologicalSorter({k:t[-1] for k,t in tasks.items()}).static_order())
    checks = verify_supply(tasks, made, routes, SUPPLY)
    # The lunar batch saves the hand sequencer, but still takes one collision per pair.
    bulk = "crust_to_cosmos:launch/guidance_run"
    gyro = {rid for it in tasks["l_inertial"][3] for rid in made[it]}
    if len(gyro) != 2 or bulk not in gyro or "logic_sequencer" not in upstream(tasks, "l_inertial"):
        raise ValueError("Check first gyro and lunar batch")
    for rid in gyro:
        required = "crust_to_cosmos:lunar_concentrate" if rid == bulk else "rftoolsutility:sequencer"
        if required not in routes[rid][0]:
            raise ValueError("Review guidance variant " + rid)
        checks += 1
    # Equipment and flight milestones do not all appear as recipe ItemStacks.
    for target, keys in {
        "ground_exit":"g_0503 ritual_plate",
        "l_launch":"gearing_steel beam_crystal s_accelerator arc_sensor",
        "cosmos_exit":"matter_exit ref_line mill_separator power_station mill_tower mill_billet",
        "c_dragon":"reef_probe d_drill d_processor reef_ore reef_concentrate reef_exit",
        "deep_exit":"finale_rotor",
        "infinity_core":"finale_insert",
        "d_binary":"quantum_exit astro_power astro_ride astro_firstlight astro_return",
    }.items():
        missing = set(keys.split()) - upstream(tasks, target)
        if missing:
            raise ValueError(f"Missing factory before {target}: {sorted(missing)}")
    first = upstream(tasks, "l_launch")
    if "l_resin" in first or "cargo_arc" in first or "l_upgrade" in first:
        raise ValueError("Unintended mandatory detour before launch")
    print("Quest/recipe supply checks", checks)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("queries",nargs="*")
    cli.add_argument("--summary",action="store_true")
    cli.add_argument("--check",action="store_true",help="compare critical task paths with explicit edited inputs")
    cli.add_argument("--minimum",type=int,default=0,help="minimum conservative edit count")
    cli.add_argument("--limit",type=int,default=12,help="max recipes shown per item per direction")
    args = cli.parse_args()
    lang,tasks = catalog()
    by_item,children = defaultdict(set),defaultdict(set)
    by_code = {}
    for key,(code,_,_,items,deps) in tasks.items():
        by_code[code] = key
        for item in items:
            by_item[item].add(key)
        for dep in deps:
            if dep not in tasks:
                raise ValueError('Unresolved task dependency ' + dep)
            children[dep].add(key)
    rows,groups = generated()
    jar,_,_,skipped = index_jars()
    changes = {k:kind(k,v,jar) for k,v in rows.items()}
    routes = {k:ends(rows[k]) for k,v in changes.items() if v in ('replaced','added')}
    made,used = defaultdict(set),defaultdict(set)
    for k,(inputs,outputs) in routes.items():
        for item in inputs:
            used[item].add(k)
        for item in outputs:
            made[item].add(k)
    if args.check:
        verify_links(tasks,made,routes)
    if args.summary or not args.queries or args.minimum:
        main_path = upstream(tasks, 'deep_exit')
        stage = {page['title']:page['stage'] for _,_,page in campaign.read_pages()}
        print('Quests',len(tasks),'by stage',dict(Counter(stage[t[1]] for t in tasks.values())))
        print('Final prerequisites incl. finale',len(main_path),dict(Counter(stage[tasks[k][1]] for k in main_path)))
        for field in ['title','quest_desc']:
            print(field, sum('quest.'+code+'.'+field+':' in lang for code in by_code))
        for name,targets in [('product',made),('ingredient or product',made.keys()|used.keys())]:
            print('Explicit '+name+' matches',sum(not t[3].isdisjoint(targets) for t in tasks.values()))
        print('JAR JSON skipped',len(skipped),'script ID changes',dict(Counter(changes.values())))
        print('Edited',len(routes),'industry',sum(groups[k].startswith('industry/') for k in routes),
              'conditional',sum('neoforge:conditions' in rows[k] for k in routes))
        # Exclude conditional data even when true locally. All X-key Aether
        # patterns are omitted, a superset of the 74 direct cell recipes.
        strict = {k for k,(ins,outs) in routes.items()
                  if ins and outs and 'neoforge:conditions' not in rows[k]
                  and (k not in jar or ins != ends(jar[k])[0])
                  and not k.startswith('mekanismtools:')
                  and not (groups[k]=='industry/aether' and 'X' in rows[k].get('key',{}))}
        pairs = {(frozenset(routes[k][0]), frozenset(routes[k][1])) for k in strict}
        print('Conservative IDs (explicit input/output, new or different input IDs, no conditions,'
              ' Mek tools or Aether X grids)',len(strict),'unique input/output sets',len(pairs))
        if len(pairs) < args.minimum:
            raise SystemExit('Fewer edits than requested')
    def describe(task):
        code,title,path,items,deps = tasks[task]
        print(f'{title} / {task} [{code}] {path}')
        print('  前置',', '.join(deps) or '—','  后续',', '.join(sorted(children[task])) or '—')
    failed = False
    for query in args.queries:
        key = by_code.get(query.upper(),query)
        if key in tasks:
            describe(key)
            targets = tasks[key][3]
        elif key.startswith('@') and key[1:] in routes:
            rid = key[1:]
            print(rid,source(groups[rid]),'输入',*sorted(routes[rid][0]))
            targets = routes[rid][1]
        elif key in by_item or key in made or key in used:
            targets = {key}
        else:
            print('No exact item, task or @recipe match:',query)
            failed = True
            continue
        for item in sorted(targets):
            print(item)
            for task in sorted(by_item[item]-{key}):
                describe(task)
            for label,refs,index in [('产出',made[item],0),('消耗',used[item],1)]:
                for rid in sorted(refs)[:args.limit]:
                    related = routes[rid][index]
                    hits = {t for i in related for t in by_item[i]}
                    print(' ',label,rid,source(groups[rid]),'·',', '.join(sorted(related)),
                          ' '.join(sorted(hits)) if hits else '')
                if len(refs)>args.limit:
                    print('  …', len(refs)-args.limit)
    print('Static explicit IDs only. Conditions, tags, custom serializers and dynamic sources need separate review.')
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
