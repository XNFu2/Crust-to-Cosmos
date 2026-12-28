"""Validate the FTB shop sidebar assets. --write regenerates only the storefront PNG."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from orbital_sprites import render


MC = Path(__file__).resolve().parents[1] / "minecraft"
ROOT = MC / "kubejs/assets/ctc_shop"
ICON = ROOT / "textures/icons/shop.png"
STORE = """
................
..kkkkkkkkkkkk..
.kxxwwwxxwwwxxk.
.kggwwwggwwwggk.
kgggwwwggwwwgggk
kggglllgglllgggk
.krkklkrrklkkrk.
.kbkkkkkkkkkkbk.
.koicckttttkbok.
.kocttktcttkbok.
.kottcktttykbok.
.kyyyykttttkbok.
.kobbokttttkbok.
.kbbbbkllllkbbk.
.kkkkkkkkkkkkkk.
................
"""


def sort_index(mod, entry):
    jars = list((MC / "mods").glob(f"ftb-{mod}-*.jar"))
    if len(jars) != 1:
        raise SystemExit(f"Expected one enabled FTB {mod} JAR, found {len(jars)}")
    with ZipFile(jars[0]) as jar:
        return json.loads(jar.read(f"assets/ftb{mod}/sidebar_buttons/{entry}.json"))["sort_index"]


def check_button():
    button = json.loads((ROOT / "sidebar_buttons/shop.json").read_text(encoding="utf-8"))
    if not sort_index("quests", "quests") < button["sort_index"] < sort_index("chunks", "chunks"):
        raise SystemExit("Expected shop between quests and chunks in the initial sidebar order")
    if button["click"] != ["command:/shop"] or button["shift_click"] != ["command:/shop sell"]:
        raise SystemExit("Shop commands have changed")
    if button["icon"] != "ctc_shop:" + ICON.relative_to(ROOT).as_posix():
        raise SystemExit("Shop icon path mismatch")
    if button.get("requires_op") or not button.get("default_enabled", True):
        raise SystemExit("Shop must be available to ordinary players by default")

    keys = {"sidebar_button.ctc_shop.shop", "sidebar_button.ctc_shop.shop.tooltip"}
    keys.update(line["translate"] for field in ("tooltip", "shift_tooltip") for line in button[field])
    for locale in ("zh_cn", "en_us"):
        lang = json.loads((ROOT / f"lang/{locale}.json").read_text(encoding="utf-8"))
        if keys != lang.keys() or not all(s.strip() for s in lang.values()):
            raise SystemExit(f"Inconsistent shop translations in {locale}")
        if "/shop cells" not in lang["sidebar_button.ctc_shop.shop.cells"]:
            raise SystemExit(f"Missing cell shop command in {locale}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="write the 16x16 storefront icon")
    args = cli.parse_args()
    check_button()
    expected = render("shop", STORE)
    if args.write:
        ICON.parent.mkdir(parents=True, exist_ok=True)
        expected.save(ICON)
    with Image.open(ICON) as saved:
        if saved.mode != "RGBA" or saved.size != expected.size or saved.tobytes() != expected.tobytes():
            raise SystemExit("Outdated shop icon. Run with --write to regenerate.")
    print("ctc_shop:shop OK | quests < shop < chunks | /shop, /shop sell | zh_cn, en_us | 16x16")


if __name__ == "__main__":
    main()
