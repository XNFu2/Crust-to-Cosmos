"""Import a separately reviewed FTB Quests snapshot. No SNBT equivalence is inferred."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pack/server"))
import update

TABLE = Path(update.__file__).with_name(update.QUEST_REVIEW)


def encode(entries):
    rows = [json.dumps(list(row), ensure_ascii=False) for row in sorted(entries)]
    return ('{\n  "format": 1,\n  "entries": [\n    ' + ',\n    '.join(rows) + '\n  ]\n}\n').encode()


def collect(previous, reviewed):
    old = update.validate(json.loads(previous.read_bytes()))["files"]
    rows = set()
    if reviewed.is_symlink() or not reviewed.is_dir():
        raise update.Error("Select the quests directory from a separate reviewed snapshot")
    root = reviewed.resolve()
    for file in sorted(root.rglob("*")):
        relative = file.relative_to(root).as_posix()
        update.safe_path(root, relative)
        if file.is_dir():
            continue
        name = update.QUEST_PREFIX + relative
        update.check_path(name)
        if not file.is_file() or not name.endswith(".snbt") or name not in old:
            raise update.Error(f"The review directory contains an unregistered file: {name}")
        original = old[name]["sha256"]
        saved = update.local_hash(file)
        if saved != original:
            rows.add((name, original, saved))
    if not rows:
        raise update.Error("No quest files differ from the previous manifest")
    return rows


def import_batch(rows, table, approval):
    if not approval or approval != update.digest(encode(rows)):
        raise update.Error("Review each difference and pass its batch digest with --approve. Review again if the snapshot changes.")
    prior = update.quest_reviews(table) if table.exists() else set()
    merged = prior | rows
    if merged != prior:
        with tempfile.TemporaryDirectory(dir=table.parent) as tmp:
            pending = Path(tmp) / table.name
            pending.write_bytes(encode(merged))
            if update.quest_reviews(pending) != merged:
                raise update.Error("Quest writeback table verification failed")
            pending.replace(table)
    return len(merged - prior)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, required=True, help="server-manifest.json from the release before the writebacks")
    parser.add_argument("--reviewed", type=Path, required=True, help="snapshot directory containing only SNBT files reviewed for semantic equivalence")
    parser.add_argument("--approve", help="SHA-256 digest of the manually reviewed batch")
    parser.add_argument("--write", action="store_true", help="append entries to pack/server/quest-writebacks.json")
    args = parser.parse_args()
    try:
        rows = collect(args.previous, args.reviewed)
        for name, original, saved in sorted(rows):
            print(f"{name}  {original[:12]} -> {saved[:12]}")
        print(f"Entries for review: {len(rows)}. Batch SHA-256: {update.digest(encode(rows))}")
        if args.write:
            print(f"Added {import_batch(rows, TABLE, args.approve)} entries. Release and server files unchanged.")
        else:
            print("Preview only. No semantic checks performed or files written.")
    except (OSError, ValueError, update.Error) as exc:
        sys.exit(f"Review import aborted: {exc}")


if __name__ == "__main__":
    main()
