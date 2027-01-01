"""Render the campaign and industrial branches. python -B tools/quests/campaign.py [--write]
Default: report stale files and exit 1. All chapters are generated. Edit foundation.json, lines/*.json, the four story sources and atlas.py.
"""
import argparse
if __package__:
    from . import atlas, food, i18n, observe_models, rewards
else:
    import atlas, food, i18n, observe_models, rewards
import json
from pathlib import Path
import re
import zlib

HERE = Path(__file__).resolve().parent
BOOK = HERE.parents[1] / "minecraft/config/ftbquests/quests"
SOURCES = [("launch", "47C102"), ("stellar", "47C103"), ("cosmos", "47C103"), ("deep", "47C103")]
EXITS = {"ground_clay": "47C1010000011700", "ground_exit": "47C1010000011400", "deep_exit": "47C103FFFFFFFE00"}
EXITS.update(ground_components="47C1010000012500",ground_hopper="47C1010000102200", ground_harvest="47C1010000040900",
             ground_crystal="47C1010000101500", ground_wire="47C1010000010600", ground_relay="47C1010000011200")
EXITS.update(ground_tungsten="47C1010000023500", ground_roast="47C1010000022500",
             ground_steel="47C1010000021800", ground_hast="47C1010000023600")
def encode(value):
    return json.dumps(value, ensure_ascii=False)


def uid(prefix, key):
    return EXITS.get(key, f"{prefix}{zlib.crc32(key.encode()):08X}00")


def blueprint(category):
    return ('{ id: "immersiveengineering:blueprint", count: 1, components: '
            '{ "immersiveengineering:blueprint": ' + encode(category) + ' } }')


def objective(obj):
    if isinstance(obj,dict):
        if "observe" in obj:
            return obj["observe"], ['type: "observation"','observation_type: "block_entity"','observe_type: 3',
                                    'timer: 20L','to_observe: '+encode(obj["observe"]+"{}")]
        if "dimension" in obj:
            return None, ['type: "dimension"','dimension: '+encode(obj["dimension"])]
        if "check" in obj:
            return None, ['type: "checkmark"']
        if "raw" in obj:
            raw = obj["raw"]
            stack = raw["item"]
            components = ", ".join(encode(k)+": "+encode(v) for k,v in stack["components"].items())
            data = ['type: "item"', "consume_items: false", "item: { id: "+encode(stack["id"])+
                    ", count: 1, components: { "+components+" } }"]
            if raw.get("match_components"):
                data.append("match_components: "+encode(raw["match_components"]))
            if raw.get("count"):
                data.append("count: "+str(raw["count"])+"L")
            return stack["id"], data
    if isinstance(obj, dict) and "blueprint" in obj:
        return "immersiveengineering:blueprint", ['type: "item"', 'match_components: "strict"',
                                                   "item: " + blueprint(obj["blueprint"]), "consume_items: false"]
    if isinstance(obj, dict) and "advancement" in obj:
        return None, ['type: "advancement"', 'criterion: ""', "advancement: " + encode(obj["advancement"])]
    name, count = obj if isinstance(obj, list) else (obj, 1)
    if not isinstance(count, int) or not 1 <= count <= 64:
        raise ValueError(f"Invalid count {obj}")
    if isinstance(name, dict):
        opts = name["any"]
        if len(set(opts)) < 2:
            raise ValueError(f"Invalid alternatives {name}")
        match = "or(" + "".join("item(" + it + ")" for it in opts) + ")"
        stack = '{ components: { "ftbfiltersystem:filter": ' + encode(match) + ' }, count: 1, id: "ftbfiltersystem:smart_filter" }'
        name = opts[0]
    else:
        stack = "{ count: 1, id: " + encode(name) + " }"
    data = ['type: "item"', "item: " + stack, "consume_items: false"]
    if count > 1:
        data.append(f"count: {count}L")
    return name, data



# ID ownership follows the original source even if a chapter is reorganized.
MOVED = set("roots_reservoir roots_melter roots_cast roots_enrich roots_amber roots_auto roots_drop".split())
GROUPS = {"47C101":"&#69DEFFⅠ  地面时代", "47C102":"&#FFD074Ⅱ  发射时代",
          "47C103":"&#C7A3FFⅢ  深空时代", "47C104":"&#7DE7BC+  实用指南"}
LEGACY = {"welcome":"0600","works":"0100","minerals":"0200","steel":"0300","stock":"0400","spirit":"0500"}


def read_pages():
    rows = []
    def add(part,title,data,path,stage):
        for q in data:
            key = q["id"]
            if "reward_stage" in q and (path.stem != "energy_map" or not key.startswith("grid_")):
                raise ValueError("Only the energy overview spans stages: "+key)
            prefix = "47C102" if key in MOVED else "47C10"+str(q.get("reward_stage",stage))
            q.update(_source=path.relative_to(HERE.parents[1]).as_posix(), _stage=stage,
                     _uid=q.get("code") or uid(prefix,key))
            if key in EXITS and EXITS[key]!=q["_uid"]:
                raise ValueError("Wrong ID "+key)
            rows.append((part,title,q))

    foundation = HERE / "foundation.json"
    for name,data in json.loads(foundation.read_text("utf8")).items():
        add(name,name,data,foundation,1)
    for source,prefix in SOURCES:
        path = HERE/(source+".json")
        for i,p in enumerate(json.loads(path.read_text("utf8")),1):
            add(f"{source}_{i}",p["title"],p["quests"],path,int(prefix[-1]))
    for path in sorted((HERE/"lines").glob("*.json")):
        for i,p in enumerate(json.loads(path.read_text("utf8")),1):
            add(f"{path.stem}_{i}",p["title"],p["quests"],path,p["stage"])
    pages = atlas.arrange(rows)
    nodes = {}
    for page in pages.values():
        for q in page["quests"]:
            key = q["id"]
            q.setdefault("_uid",uid("47C101",key))
            if key in nodes or not re.fullmatch(r"[a-z][a-z0-9_]*",key):
                raise ValueError("Duplicate or invalid name "+key)
            nodes[key]=q
    for key,deps in json.loads((HERE/"joins.json").read_text("utf8")).items():
        for d in deps:
            if d not in nodes[key]["needs"]:
                nodes[key]["needs"].append(d)
    seen,stack=set(),[]
    def walk(k):
        if k not in nodes or k in stack:
            raise ValueError(f"Unknown quest or cycle: {stack+[k]}")
        if k in seen:
            return
        stack.append(k)
        for d in nodes[k]["needs"]:
            walk(d)
        stack.pop()
        seen.add(k)
    walk("deep_exit")
    main = seen.copy()
    for k in nodes:
        walk(k)
    for k in ("g_0600","ground_exit","launch_exit","stellar_exit","cosmos_exit","orbital_exit"):
        if k not in main:
            raise ValueError("Missing milestone "+k)
    result=[]
    for key,page in pages.items():
        prefix = "47C10"+str(atlas.file_stage(key,page["stage"]) or 1)
        page["chapter"] = ("47C101000000"+LEGACY[key] if key in LEGACY else uid(prefix,"page/"+key))
        for q in page["quests"]:
            q["optional"]=q["id"] not in main
            if page["stage"] == atlas.GUIDES:
                if not q["optional"]:
                    raise ValueError("Mandatory quest in practical guides: "+q["id"])
                q.setdefault("reward_stage", q["_stage"])
            if not q.get("title") and (len(q["items"])>1 or isinstance(q["items"][0],dict) and "blueprint" not in q["items"][0]):
                raise ValueError("Missing title "+q["id"])
        icon = nodes[page["icon_key"]]
        page["icon"] = icon.get("icon") or objective(icon["items"][0])[0]
        result.append((key,prefix,page))
    return result


def pictures(key,page,pages,prefix,text,en_text=None,en_bundle=None,claim=None):
    lines = ["\timages: ["]
    for i,(asset,x,y,w,h,title,dest) in enumerate(atlas.decorations(key,page,pages), start=1):
        ident = uid(prefix,f"{key}/image/{i}")
        if claim is not None:
            claim(ident, "image")
        texture = "crust_to_cosmos:textures/quests/orbit/"+asset+".png"
        fields = [f'id: "{ident}"',f'image: "{texture}"',"position_locked: 1b",
                  f"x: {x}d",f"y: {y}d",f"width: {w}d",f"height: {h}d"]
        if title:
            fields.extend(["text_on_image: 1b","text_shadow: 1b","text_inset: 8"])
            text[f"image.{ident}.title"]=title
            if en_text is not None and en_bundle is not None:
                en_text[f"image.{ident}.title"] = en_bundle.image_title(key, title, dest, page["title"])
        if dest:
            fields.append('click_action: "open_quest:'+pages[dest]["chapter"]+'"')
        lines.append("\t\t{ "+", ".join(fields)+" }")
    return lines+["\t]"]


def render():
    en_bundle = i18n.load()
    orders = dict.fromkeys(GROUPS,0)
    text = {f"chapter_group.{p}0000000000.title":n for p,n in GROUPS.items()}
    en_text = {f"chapter_group.{p}0000000000.title": en_bundle.group_title(p) for p in GROUPS}
    output = {}
    pages = read_pages()
    payouts, tables = rewards.audit(pages)
    book = {k:p for k,_,p in pages}
    ids = {q["id"]:q["_uid"] for _,_,p in pages for q in p["quests"]}
    needs = {q["id"]:q["needs"] for _,_,p in pages for q in p["quests"]}
    seen_ids = {}
    def claim(code, kind):
        if not re.fullmatch(r"[0-9A-F]{16}", code) or int(code, 16) >= 2**63:
            raise ValueError(f"Invalid {kind} ID {code}")
        if code in seen_ids:
            raise ValueError(f"Duplicate book ID {code}: {seen_ids[code]} and {kind}")
        seen_ids[code] = kind
    for group in atlas.GROUP_ORDER:
        claim(f"47C10{group}0000000000", "chapter group")
    for code, rows in tables.items():
        claim(code, "supply table")
        for slot in range(1, len(rows) + 1):
            claim(rewards.slot_code(code, slot), "supply entry")
    food.validate()
    claim(food.TABLE_ID, "food table")
    for slot in range(1, len(food.FOODS) + 1):
        claim(food.slot_code(slot), "food entry")
    for key,prefix,page in pages:
        home = key=="welcome"
        filename = atlas.filename(key,page["stage"])
        chapter = page["chapter"]
        claim(chapter, "chapter")
        group_prefix = "47C10"+str(page["stage"] or 1)
        group = "" if home else group_prefix+"0000000000"
        text[f"chapter.{chapter}.title"] = page["title"]
        text[f"chapter.{chapter}.chapter_subtitle"] = [page["subtitle"]]
        en_text[f"chapter.{chapter}.title"] = en_bundle.page_title(key)
        en_text[f"chapter.{chapter}.chapter_subtitle"] = [en_bundle.page_subtitle(key)]
        links,hidden = atlas.layout(page)
        page["links"]=links
        focus = page.get('focus') or min(page["quests"],key=lambda q:abs(q["y"]-2)+abs(5.25-q["x"]))["id"]
        badge = "crust_to_cosmos:textures/quests/sidebar/"+key+".png"
        rows = ["{", f'\tid: "{chapter}"', f'\tfilename: "{filename}"',
                f'\tgroup: "{group}"', f'\torder_index: {orders[group_prefix]}',
                '\ticon: { id: ' + encode(page["icon"]) + ', count: 1, components: { "ftbquests:icon": ' + encode(badge) + ' } }',
                '\tdefault_hide_dependency_lines: false',
                '\tquest_enhance_chapter_background: "crust_to_cosmos:textures/quests/orbit/canvas.png"',
                '\tdefault_min_width: 360', '\tautofocus_id: ' + encode("" if home else ids[focus])]
        orders[group_prefix] += int(not home)
        local = {q["id"] for q in page["quests"]}
        rows.extend(pictures(key,page,book,prefix,text,en_text,en_bundle,claim))
        refids = {dep:uid(prefix, key + "/link/" + dep) for dep in links}
        for ref in refids.values():
            claim(ref, "quest link")
        # FTBQ also draws the linked quest's *own* incoming edges if their
        # endpoints are on this page. Keep those on hover, never alter the DAG.
        hidden = list(hidden) + [(d,n) for n in links for d in needs[n] if d in links or d in local]
        def node_ref(name):
            return ("q:" + ids[name] if name in local else "l:" + refids[name]).lower()
        if hidden:
            rows.append("\tquest_enhance_hidden_dependency_lines: [")
            for dep,name in hidden:
                rows.append('\t\t{ dependency: "%s", source: "%s", reveal_on_hover: 1b }' % (node_ref(dep), node_ref(name)))
            rows.append("\t]")
        rows.append("\tquest_links: [")
        for dep, (x, y) in links.items():
            ref = uid(prefix, key + "/link/" + dep)
            rows.append('\t\t{ id: "%s", linked_quest: "%s", x: %.2fd, y: %.2fd }' % (ref, ids[dep], x, y))
        rows.extend(["\t]", "\tquests: ["])
        for q in page["quests"]:
            name = q["id"]
            code = ids[name]
            claim(code, f"quest {name}")
            if q.get("title"):
                text[f"quest.{code}.title"] = q["title"]
                en_text[f"quest.{code}.title"] = en_bundle.quest_title(name)
            if q.get("text"):
                text[f"quest.{code}.quest_desc"] = q["text"]
                en_text[f"quest.{code}.quest_desc"] = en_bundle.quest_text(name, q["text"])
            tasks = [objective(i) for i in q["items"]]
            icon = q.get("icon") or tasks[0][0] or page["icon"]
            deps = [ids[dep] for dep in q["needs"]]
            opt = q.get("optional", False)
            milestone = name.endswith("_exit")
            shape = q.get("shape") or ("diamond" if milestone else "rsquare" if opt else "gear" if len(deps) > 1 else "circle")
            owner = code[:6]
            reward = code[:-2]+"91" if q.get("code") and not q["_source"].endswith("/beam.json") else uid(owner, name + "/xp")
            display = "{ id: " + encode(icon) + " }"
            if icon == "immersiveengineering:blueprint" and "blueprint" in q["items"][0]:
                display = blueprint(q["items"][0]["blueprint"])
            if home:
                shape="hexagon" if name=="g_0600" else "rsquare"
            fields = [f'id: "{code}"', 'icon: ' + display, f'shape: "{shape}"',
                      "dependencies: " + encode(deps), f'x: {q["x"]:.2f}d', f'y: {q["y"]:.2f}d']
            if name in payouts:
                for rid in rewards.reward_ids(q, payouts[name], reward):
                    claim(rid, f"reward {name}")
                fields.append(rewards.quest_rewards(q, payouts[name], reward))
            if opt:
                fields.append("optional: true")
            if milestone or name=="g_0600":
                fields.append("size: 1.35d")
            elif q.get("size"):
                fields.append(f"size: {float(q['size']):.2f}d")
            if q.get("min"):
                fields.append("quest_enhance_minimum_tasks: "+str(q["min"]))
            rows.append("\t\t{")
            rows.extend("\t\t\t" + entry for entry in fields)
            rows.append("\t\t\ttasks: [")
            for i, (_,data) in enumerate(tasks):
                old = q.get("taskcodes",[])
                ident = old[i] if i < len(old) else uid(owner,f"{name}/task/{i}")
                claim(ident, f"task {name}/{i}")
                if isinstance(q["items"][i],dict) and "observe" in q["items"][i]:
                    text[f"task.{ident}.title"] = "观察"+re.sub(r'^(组装|观察|搭建|建造)',"",q["title"])
                    en_text[f"task.{ident}.title"] = en_bundle.observe_title(name)
                rows.append('\t\t\t\t{ id: "' + ident + '", ' + ", ".join(data) + " }")
            en_hint = en_bundle.model_hint_title(name) if any(isinstance(it, dict) and "observe" in it for it in q["items"]) else None
            rows.extend(observe_models.task_rows(q, uid, text, en_text, en_hint))
            rows.extend(["\t\t\t]", "\t\t}"])
        output[BOOK / "chapters" / (filename + ".snbt")] = "\n".join(rows + ["\t]", "}", ""])
    entries = [f'\t\t{{ id: "47C10{group}0000000000" }}' for group in atlas.GROUP_ORDER]
    output[BOOK / "chapter_groups.snbt"] = "\n".join(["{", "\tchapter_groups: [", *entries, "\t]", "}", ""])
    output.update(rewards.reward_files(BOOK, text, tables))
    for k in list(text):
        if k.startswith("reward_table.") and k.endswith(".title"):
            en_text[k] = en_bundle.reward_table_title(k.split(".")[1])
    en_text = {k: i18n.escape_ftbq(v) for k, v in en_text.items()}
    i18n.validate_pair(text, en_text)
    output[BOOK / "lang/zh_cn.snbt"] = "\n".join(["{", *(f"\t{k}: {encode(v)}" for k,v in text.items()), "}", ""])
    output[BOOK / "lang/en_us.snbt"] = "\n".join(["{", *(f"\t{k}: {encode(en_text[k])}" for k in text), "}", ""])
    return output


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="Update generated chapters and locale files")
    cli.add_argument("--book", type=Path, help="Alternate quest directory. With --write, seed missing data.snbt from the main book")
    args = cli.parse_args()
    defaults = BOOK / "data.snbt"
    if args.book:
        BOOK = args.book.resolve()
    files = render()
    if args.book and not (BOOK / "data.snbt").exists():
        files[BOOK / "data.snbt"] = defaults.read_text("utf8")
    stale = [p for p, content in files.items() if not p.exists() or p.read_text("utf8") != content]
    if args.write:
        for path in stale:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(files[path], encoding="utf8", newline="\n")
    else:
        for path in stale:
            print("stale", path.relative_to(BOOK))
    extra = sorted({p for folder in ("chapters", "reward_tables")
                    for p in (BOOK / folder).rglob("*.snbt")} - files.keys())
    for path in extra:
        print("Unmanaged file, inspect manually:", path.relative_to(BOOK))
    print(f"{len(files)} files, {len(stale)} differences, {len(extra)} unmanaged files")
    raise SystemExit(1 if extra or (stale and not args.write) else 0)
