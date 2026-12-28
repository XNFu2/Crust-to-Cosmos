"""Opt-in release preflight: check remote size only, never install or store a JAR."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pack/server"))
import update


def probe(item):
    path, spec = item
    name = Path(path).name
    reason = ""
    if "curseforge" in spec:
        try:
            update.get(update.cdn_url(name, spec), spec["size"], os.getenv("CURSEFORGE_API_KEY"), head=True)
            return "CDN", ""
        except update.Error as exc:
            reason = f"CDN {exc}. "
    try:
        update.get(update.modrinth_url(spec), spec["size"], head=True)
        return "Modrinth", name + " " + reason + "Modrinth file size matches"
    except update.Error as exc:
        return "Unverified", f"{name} {reason}Modrinth {exc}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        m = update.validate(json.loads(args.manifest.read_bytes()))
        mods = [(p, s) for p, s in m["files"].items() if p.startswith("mods/") and not s.get("companion")]
        counts = Counter()
        with ThreadPoolExecutor(max_workers=4) as workers:
            for status, message in workers.map(probe, mods):
                counts[status] += 1
                if message:
                    print(status, message, flush=True)
        print(f"Third-party JARs: {len(mods)}. HEAD checks file size only. Contents unverified. {dict(counts)}")
        return int(counts["Unverified"] > 0)
    except (OSError, ValueError, update.Error) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    sys.exit(main())
