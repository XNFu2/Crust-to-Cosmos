"""Look up incoming and outgoing recipes for a device, including explicit item tags.
Run from this instance with Python 3.11+ and Node. --summary compares project recipes
to original JAR data and checks workbench patterns, including mirrored patterns.
"""
import argparse
from local_mc import client_jar
from collections import defaultdict
import json
import re
from zipfile import ZipFile

from ground_check import FALSE, ROOT, generated


def index_jars():
    rows, tags, sources, skipped = {}, defaultdict(set), defaultdict(list), []
    vanilla = client_jar()
    for path in [vanilla, *sorted((ROOT / "mods").glob("*.jar"))]:
        with ZipFile(path) as z:
            for name in z.namelist():
                if not name.startswith("data/") or not name.endswith(".json"):
                    continue
                match = re.fullmatch(r"data/([^/]+)/(recipe|tags/item)/(.+)\.json", name)
                if not match:
                    continue
                key = match[1] + ":" + match[3]
                try:
                    row = json.loads(z.read(name))
                except (ValueError, UnicodeError):
                    skipped.append((path.name, name))
                    continue
                if match[2] == "recipe":
                    sources[key].append(path.name)
                    rows[key] = row
                else:
                    for value in row.get("values", []):
                        token = value.get("id") if isinstance(value, dict) else value
                        if isinstance(token, str):
                            tags[token].add("#" + key)
    return rows, tags, sources, skipped


def references(node):
    if isinstance(node, list):
        for n in node:
            yield from references(n)
    elif isinstance(node, dict):
        for key, n in node.items():
            if key in ("neoforge:conditions", "components", "type"):
                continue
            if key == "tag" and isinstance(n, str):
                yield "#" + n
            elif isinstance(n, str) and key in ("id", "item", "items", "mold", "ingredient", "chemical", "fluid"):
                yield n
            elif isinstance(n, (dict, list)):
                yield from references(n)


def ends(recipe):
    row = recipe.get("recipe", recipe.get("baseRecipe", recipe))
    if not isinstance(row, dict):
        return set(), set()
    outputs = {"result", "results", "output", "outputs", "output_items", "item_output",
               "guaranteed_outputs", "byproduct", "byproducts", "secondary_result",
               "chemical_output", "fluid_output", "output_fluid", "output0", "output1", "fluidResult", "fluidOutputs", "fluid_outputs"}
    incoming, outgoing = set(), set()
    if row.get("type") == "envirotech:void_miner_drops":
        return incoming, {row["item"]["raw:item"]} if "raw:item" in row.get("item", {}) else set()
    if row.get("type") == "immersiveengineering:mineral_mix":
        outputs.update(("ores", "spoils"))
    for k, v in row.items():
        if k in ("type", "neoforge:conditions"):
            continue
        if k in ("inputTag", "input0Tag", "input1Tag", "fluidTag") and isinstance(v, str):
            incoming.add("#" + v)
            continue
        bucket = outgoing if k in outputs else incoming
        if (k in outputs or k == "mold") and isinstance(v, str):
            bucket.add(v)
        else:
            bucket.update(references(v))
    return incoming, outgoing


def shape(recipe):
    row = recipe.get("recipe", recipe)
    if isinstance(row, dict) and row.get("type") == "minecraft:crafting_shapeless":
        return ("shapeless", tuple(sorted(json.dumps(x, sort_keys=True) for x in row["ingredients"])))
    if not isinstance(row, dict) or row.get("type") != "minecraft:crafting_shaped":
        return None
    matrix = [list(line) for line in row["pattern"] if line.strip()]
    if not matrix:
        return None
    cols = [i for i in range(len(matrix[0])) if any(line[i] != " " for line in matrix)]
    cells = tuple(tuple(json.dumps(row["key"].get(line[i]), sort_keys=True) for i in cols) for line in matrix)
    return min(cells, tuple(tuple(reversed(line)) for line in cells))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("items", nargs="*", help="Exact IDs, e.g. cyclic:wireless_item")
    p.add_argument("--summary", action="store_true")
    p.add_argument("--verbose", action="store_true", help="Print full JSON for matching recipes")
    args = p.parse_args()
    rows, tags, sources, skipped = index_jars()
    changed, groups = generated()
    active = {k: v for k, v in (rows | changed).items() if v.get("neoforge:conditions") != FALSE}
    print(f"JAR recipe IDs {len(rows)}, duplicate sources {sum(len(v)>1 for v in sources.values())}, "
          f"skipped JSON {len(skipped)}, scripted IDs {len(changed)}")
    if args.summary or not args.items:
        missing = [k for k in changed if not k.startswith("crust_to_cosmos:") and k not in rows]
        if missing:
            raise ValueError("No matching recipe for replacement: " + str(missing))
        patterns = defaultdict(list)
        for key, row in active.items():
            signature = shape(row)
            if signature:
                patterns[signature].append(key)
        hits = [keys for keys in patterns.values() if len(keys) > 1 and any(k in changed for k in keys)]
        print("Matching shaped or shapeless inputs involving customizations:", len(hits))
        for keys in hits:
            print("Review", " ".join(keys))
        if args.verbose and skipped:
            print("Unparsed", skipped)
    for item in args.items:
        ids = {item}
        pending = [item]
        while pending:
            for tag in tags.get(pending.pop(), ()):
                if tag not in ids:
                    ids.add(tag)
                    pending.append(tag)
        print("\n", item, "and", len(ids) - 1, "parent tags")
        for k, row in sorted(active.items()):
            inputs, outputs = ends(row)
            if not (inputs | outputs) & ids:
                continue
            flow = "reuse" if outputs & ids and inputs & ids else "make" if outputs & ids else "use"
            provenance = groups.get(k, "jar")
            print(flow, k, provenance, ",".join(sorted(inputs)), "->", ",".join(sorted(outputs)))
            if args.verbose:
                print(json.dumps(row, ensure_ascii=False))
    print("Static candidates only. Conditional data, tag overrides, nonstandard serializers, "
          "dynamic sources, loot and component matching need separate checks.")


if __name__ == "__main__":
    main()
