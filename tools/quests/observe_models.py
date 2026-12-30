"""JEI Multiblocks links for observations. Read-only audit: python -B tools/quests/observe_models.py"""
from collections import Counter
from pathlib import Path
import re
from zipfile import ZipFile


JARS = {
    "immersiveengineering": "ImmersiveEngineering",
    "immersivegeology": "ImmersiveGeology",
    "immersivepetroleum": "ImmersivePetroleum",
    "immersivetechnology": "MCT-ImmersiveTechnology",
    "crust_to_cosmos": "crust_to_cosmos",
}
# The recipe output is the formed block. Only the NBT filename can differ.
TEMPLATES = {
    "immersiveengineering:advanced_blast_furnace": "improved_blast_furnace",
    "immersiveengineering:arc_furnace": "arcfurnace",
    "immersiveengineering:tank": "sheetmetal_tank",
    "immersivepetroleum:distillation_tower": "distillationtower",
}
# These do not register IE TemplateMultiblocks, even when a structure NBT exists.
EXCLUDED = {
    "immersiveengineering:dynamo",
    "crust_to_cosmos:electromagnetic_separator",
    "crust_to_cosmos:plasma_refining_tower",
}


def models(q):
    for obj in q["items"]:
        if isinstance(obj, dict) and "observe" in obj:
            block = obj["observe"]
            if block.partition(":")[0] in JARS and block not in EXCLUDED:
                yield block


def task_rows(q, uid, text, en_text=None, en_hint=None):
    """Append after all real objectives. Do not renumber them or affect reward tiers."""
    rows = []
    for block in dict.fromkeys(models(q)):
        # QE counts even optional items toward the configured minimum.
        if q.get("min") or not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_./-]+", block):
            raise ValueError(f"Unsafe model target in {q['id']}: {block}")
        ident = uid(q["_uid"][:6], f"{q['id']}/model/{block}")
        name = re.sub(r"^(组装|观察|搭建|建造)", "", q["title"])
        text[f"task.{ident}.title"] = f"点击查看{name}搭建图（无需获取）"
        if en_text is not None:
            en_text[f"task.{ident}.title"] = en_hint
        rows.append(f'\t\t\t\t{{ id: "{ident}", type: "item", optional_task: true, '
                    f'consume_items: false, item: {{ id: "{block}", count: 1 }} }}')
    return rows


def mod_jar(mods, prefix):
    jars = list(mods.glob(prefix + "-*.jar"))
    if len(jars) != 1:
        raise ValueError(f"Expected one {prefix} jar, found {jars}")
    return ZipFile(jars[0])


def check_resources(mods, blocks):
    # A template file alone doesn't provide an output-focused JEI page.
    integrations = {
        "jeimultiblocks": "sguest/jeimultiblocks/jei/MultiblockRecipeCategory.class",
        "ftb-xmod-compat": "dev/ftb/mods/ftbxmodcompat/ftbquests/jei/helper/JEIRecipeHelper.class",
        "ImmersiveConvergence": "com/immersiveconvergence/core/integration/immersiveengineering/"
                                "IEMultiblockBridge$TemplateAdapter.class",
    }
    for prefix, resource in integrations.items():
        with mod_jar(mods, prefix) as jar:
            jar.getinfo(resource)
    for namespace, prefix in JARS.items():
        with mod_jar(mods, prefix) as jar:
            for block in sorted(blocks):
                mod, path = block.split(":")
                if mod != namespace:
                    continue
                template = TEMPLATES.get(block, path)
                for resource in (f"assets/{mod}/blockstates/{path}.json",
                                 f"assets/{mod}/models/item/{path}.json",
                                 f"data/{mod}/structure/multiblocks/{template}.nbt"):
                    jar.getinfo(resource)


def main():
    if __package__:
        from . import campaign
    else:
        import campaign
    blocks = Counter()
    rendered = campaign.render()
    chapters = "\n".join(data for path, data in rendered.items() if path.parent.name == "chapters")
    locale = rendered[campaign.BOOK / "lang/zh_cn.snbt"]
    for _, _, page in campaign.read_pages():
        for q in page["quests"]:
            expected = list(dict.fromkeys(models(q)))
            if not expected:
                continue
            _, _, tail = chapters.partition(f'\n\t\t\tid: "{q["_uid"]}"')
            node = tail.partition("\n\t\t}")[0]
            titles = {}
            rows = task_rows(q, campaign.uid, titles)
            if (len(rows) != len(expected) or any(node.count(row) != 1 for row in rows)
                    or "quest_enhance_minimum_tasks" in node
                    or any(f'to_observe: "{block}{{}}"' not in node for block in expected)
                    or any(f"{key}: {campaign.encode(title)}" not in locale for key, title in titles.items())):
                raise ValueError(f"{q['id']}: missing or unsafe model tasks for {expected}")
            blocks.update(expected)
    if not blocks or chapters.count("optional_task: true") != blocks.total():
        raise ValueError("Unexpected optional task count")
    check_resources(Path(__file__).resolve().parents[2] / "minecraft/mods", blocks)
    totals = Counter(block.partition(":")[0] for block in blocks.elements())
    print(f"JEI structure links: {blocks.total()} in {len(blocks)} models, {dict(totals)}")


if __name__ == "__main__":
    main()
