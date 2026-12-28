"""Read-only checks for IG saltpeter and Cyclic carbon paper after industry_build.

python -B tools/recipe_load_check.py [--history] [--check-log minecraft/logs/latest.log]
History is evidence only. An explicit log must include all current server script
names, a completed server reload and no project recipe parsing errors. Neither
file names nor the absence of logged errors proves in-game registration.
"""
import argparse
from collections import Counter
import gzip
from pathlib import Path
import re
import sys

from ground_check import FALSE, ROOT, SCRIPTS, generated, require
from route_scan import references


def check_recipes(rows):
    prefix = "crust_to_cosmos:"
    dust = {"item": "immersiveengineering:dust_saltpeter"}
    mill = rows[prefix + "geo/salt/saltpeter"]
    brine = rows[prefix + "geo/mixer/brine_saltpeter"]
    require(mill["type"] == "immersivegeology:ballmill"
            and mill["input"] == {"item": "immersivegeology:grit_saltpeter"}
            and mill["result"] == dust, "Saltpeter mill must yield IE dust via TagOutput")
    require(brine["type"] == "immersiveengineering:mixer"
            and brine["inputs"] == [{"basePredicate": dust, "count": 2}, {"item": "minecraft:clay_ball"}]
            and brine["fluid"] == {"tag": "minecraft:water", "amount": 250}
            and brine["result"] == {"id": "immersivegeology:slurry_brine_saltpeter", "amount": 250},
            "Review the two-dust brine batch")
    paper = "cyclic:carbon_paper"
    paper_ids = set()
    for key, row in rows.items():
        if row.get("neoforge:conditions") == FALSE:
            continue
        require("immersivegeology:powder_saltpeter" not in references(row),
                f"{key}: IG b5526 delegates saltpeter powder to IE")
        result = row.get("result")
        if isinstance(result, dict) and result.get("id") == paper:
            require(result.get("count", 1) == 1, f"{key}: CarbonPaperItem stacks to one")
            paper_ids.add(key)
    for name in ("charcoal_paper", "set/graphite_paper", "set/coated_paper"):
        key = prefix + "roots/" + name
        serializer = "cyclic:solidifier" if "/" in name else "minecraft:crafting_shapeless"
        require(key in paper_ids and rows[key]["type"] == serializer, "Missing paper route " + key)


def inspect_log(path, rows):
    loaded, pending, errors, complete = set(), set(), Counter(), False
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf8", errors="replace") as stream:
        for line in stream:
            if "Loaded script server_scripts:" in line:
                pending.add(line.split("Loaded script server_scripts:", 1)[1].split()[0])
                complete = False
            if "KubeJS server scripts in " in line:
                loaded, pending, complete = pending, set(), False
                if "with 0 errors" not in line:
                    errors["KubeJS server scripts"] += 1
            if "Server resource reload complete!" in line and loaded and not pending:
                complete = True
            match = re.search(r"Parsing error loading recipe ([\w.-]+:[\w./-]+):", line)
            if match and (match[1].startswith("crust_to_cosmos:") or match[1] in rows):
                errors[match[1]] += 1
    return loaded, errors, complete


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--history", action="store_true", help="Summarize dated archives and latest.log")
    cli.add_argument("--check-log", type=Path, help="Require script coverage and check this log for errors")
    args = cli.parse_args()
    rows, _ = generated()
    if args.history:
        logs = ROOT / "logs"
        paths = sorted(logs.glob("20*.log.gz")) + list(logs.glob("latest.log"))
        counts = Counter()
        for path in paths:
            _, errors, _ = inspect_log(path, rows)
            if errors:
                print(path.name, dict(errors))
            counts.update(errors)
        print(f"History: {len(paths)} log files, {len(counts)} project IDs with parsing errors")
    check_recipes(rows)
    print("Static: saltpeter mill and brine, three single-sheet recipes checked")
    if args.check_log:
        loaded, errors, complete = inspect_log(args.check_log, rows)
        server = SCRIPTS.parents[1]
        missing = {p.relative_to(server).as_posix() for p in server.rglob("*.js")} - loaded
        print(args.check_log.name, "server reload:", complete, "missing:", sorted(missing),
              "project errors:", dict(errors))
        require(complete and not missing and not errors, "Log does not establish a clean project load")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError) as exc:
        sys.exit(f"Recipe check failed: {exc}")
