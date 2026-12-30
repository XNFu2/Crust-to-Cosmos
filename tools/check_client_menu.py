"""Offline CTC menu check (Python 3.10+, Git). Run python -B tools/check_client_menu.py
or add --game PATH for a staged game and/or --archive FILE for a CurseForge ZIP.
Exit 0 for agreement, 1 for mismatches, 2 for usage or input errors. Checks
layouts, asset references and the approved chime digest without rendering or playback.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FM = "fancymenu/"
DRIP = "drippyloadingscreen/options.txt"
LANG = [FM + f"custom_locals/{code}.json" for code in ("en_us", "zh_cn")]
REGISTER = FM + "custom_gui_screens.txt"
TITLE = FM + "customization/ctc_title.txt"
CHIME = FM + "assets/ctc/menu_enter_chime.wav"
CHIME_SHA256 = "5477cfd9835742542cd1ea6eceafda24415ec4ae1aabb76f249a2d29fb52f8fc"
JOURNEY = FM + "customization/ctc_journey.txt"
LAYOUTS = {
    TITLE: "title_screen", JOURNEY: "ctc_journey",
    FM + "customization/ctc_resources.txt": "drippy_loading_overlay",
    FM + "customization/ctc_select_world_screen.txt": "select_world_screen",
    FM + "customization/ctc_join_multiplayer_screen.txt": "join_multiplayer_screen",
}
FIXED = {DRIP, REGISTER, *LANG, FM + "options.txt", FM + "customizablemenus.txt"}
TREES = (FM + "assets/", FM + "customization/")
SCOPES = (FM, "drippyloadingscreen/")


def paths(config, scopes=SCOPES):
    return {p.relative_to(config).as_posix() for scope in scopes
            for p in (config / scope).rglob("*") if p.is_file()}


def policy(names, errors):
    manifest = json.loads((ROOT / "pack/sync-manifest.json").read_text(encoding="utf-8-sig"))
    allowed = FIXED | {d + "**" for d in TREES}
    rules = {s.replace("\\", "/") for s in manifest["configInclude"]}
    for rule in rules - allowed:
        first = rule.lower().removeprefix("./").partition("/")[0]
        if any(fnmatchcase(scope[:-1], first) for scope in SCOPES):
            errors.append("unsafe configInclude " + rule)
    for name in names:
        if name not in rules and not any(r.endswith("/**") and name.startswith(r[:-2]) for r in rules & allowed):
            errors.append("missing configInclude " + name)
        if any(fnmatchcase(name.lower(), pat.lower()) for pat in manifest.get("configExclude", ())):
            errors.append("blocked by configExclude " + name)
    entries = [f"{base}/config/{n}" for base in ("minecraft", "pack") for n in sorted(names)]
    check = subprocess.run(["git", "check-ignore", "--no-index", "-z", "--stdin"],
                           input="\0".join(entries) + "\0", cwd=ROOT, text=True, capture_output=True)
    if check.returncode not in (0, 1):
        raise ValueError(check.stderr)
    errors.extend("git ignored " + p for p in check.stdout.split("\0") if p)


def compare(label, game, expected, actual, read, errors):
    for name in sorted(expected | actual):
        if name not in actual:
            errors.append(f"{label} missing {name}")
        elif name not in expected:
            errors.append(f"{label} unexpected {name}")
        elif (game / name).read_bytes() != read(name):
            errors.append(f"{label} differs {name}")


def blocks(layout, kind):
    for body in re.findall(rf"(?ms)^{kind} *\{{\r?\n(.*?)^\}}", layout):
        yield dict(re.findall(r"(?m)^ +([^\s=]+) *= *([^\r\n]*)", body))


def button_ok(layout, identifier, action, target):
    buttons = [b for b in blocks(layout, "element") if b.get("instance_identifier") == identifier]
    if len(buttons) != 1:
        return False
    button = buttons[0]
    block = button.get("button_element_executable_block_identifier")
    if not block or button.get("element_type") != "custom_button" or button.get("is_hidden") == "true":
        return False
    link = button.get(f"[executable_block:{block}][type:generic]", "")
    match = re.fullmatch(r"\[executables:([\w.-]+)\]", link)
    if not match:
        return False
    prefix = f"[executable_action_instance:{match[1]}]"
    return {k: v.strip() for k, v in button.items() if k.startswith(prefix)} == {
        prefix + f"[action_type:{action}]": target}


def references(game, names, errors):
    def read(name):
        return (game / name).read_text(encoding="utf-8-sig") if name in names else ""

    pages = [b for b in blocks(read(REGISTER), "custom_gui") if b.get("identifier") == "ctc_journey"]
    if (len(pages) != 1 or pages[0].get("allow_esc") != "true"
            or pages[0].get("popup_mode") != "false" or pages[0].get("title") != ""):
        errors.append("expected one ctc_journey page with Esc, no popup and no duplicate title")
    title = read(TITLE)
    tickers = [b for b in blocks(title, "element") if b.get("instance_identifier") == "ctc-startup-chime"]
    ticker = tickers[0] if len(tickers) == 1 else {}
    action = "[executable_action_instance:ctc-play][action_type:play_audio]"
    source = "[source:local]/config/" + CHIME
    if (ticker.get("element_type") != "fancymenu_customization_item_ticker"
            or ticker.get("tick_mode") != "once_per_session" or ticker.get("is_async") != "false"
            or ticker.get("tick_delay") != "0" or ticker.get("is_hidden") == "true"
            or ticker.get("ticker_element_executable_block_identifier") != "ctc-chime"
            or ticker.get("[executable_block:ctc-chime][type:generic]") != "[executables:ctc-play]"
            or json.loads(ticker.get(action, "null")) != dict(audioSource=source, soundChannel="master", baseVolume=0.55)
            or title.count("[action_type:play_audio]") != 1 or "setopenaudio" in title or "audio_v2" in title
            or sum(read(n).count(source) for n in names if n.endswith(".txt")) != 1):
        errors.append("expected one session-only title chime at 55% on master")
    if CHIME in names and hashlib.sha256((game / CHIME).read_bytes()).hexdigest() != CHIME_SHA256:
        errors.append("unexpected title chime content " + CHIME)
    for name, screen in LAYOUTS.items():
        layout = read(name)
        meta = list(blocks(layout, "layout-meta"))
        if (not layout.startswith("type = fancymenu_layout\n") or len(meta) != 1
                or meta[0].get("identifier") != screen or meta[0].get("is_enabled") != "true"):
            errors.append("missing enabled layout " + screen)
    for name, identifier, action, target in [
        (TITLE, "ctc-route", "opengui", "ctc_journey"),
        (JOURNEY, "ctc-back", "back_to_last_screen", ""),
        (JOURNEY, "ctc-back-small", "back_to_last_screen", ""),
    ]:
        if not button_ok(read(name), identifier, action, target):
            errors.append(f"{name} invalid custom_button {identifier} -> {action} {target}")

    keys = []
    fm_tables = {}
    for name in LANG:
        data = json.loads(read(name)) if name in names else {}
        if not isinstance(data, dict) or not data or not all(isinstance(v, str) and v.strip() for v in data.values()):
            errors.append("invalid translations " + name)
            data = {}
        keys.append(set(data))
        code = Path(name).stem
        fm_tables[code] = data
        kjs_lang = game.parent / f"kubejs/assets/crust_to_cosmos/lang/{code}.json"
        if kjs_lang.is_file():
            kjs_data = json.loads(kjs_lang.read_text(encoding="utf-8-sig"))
            for k, v in data.items():
                if kjs_data.get(k) != v:
                    errors.append(f"kubejs lang drift {code} {k}: {kjs_data.get(k)!r} != {v!r}")
    if keys[0] != keys[1]:
        errors.append(f"locale key mismatch {sorted(keys[0] ^ keys[1])}")
    used = set()
    for name in sorted(names):
        if not name.endswith(".txt"):
            continue
        layout = read(name)
        for match in re.finditer(r'\{\s*"placeholder"\s*:\s*"local"', layout):
            placeholder, _ = json.JSONDecoder().raw_decode(layout, match.start())
            used.add(placeholder["values"]["key"])
        for ref in re.findall(r'\[source:local\]([^"\s\]]*)', layout):
            if not ref.startswith("/config/fancymenu/assets/") or ref[8:] not in names:
                errors.append(f"{name} missing asset {ref}")
    if not used or used - (keys[0] & keys[1]):
        errors.append(f"missing local references or translations {sorted(used - (keys[0] & keys[1]))}")
    print(f"[references] local keys={len(used)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, help="staged game root, skips pack mirror, Drippy optional")
    parser.add_argument("--archive", type=Path, help="existing ZIP, read only")
    args = parser.parse_args()
    game = (args.game or ROOT / "minecraft").resolve() / "config"
    if not game.is_dir():
        parser.error(f"missing {game}")
    errors = []
    names = paths(game, TREES) | {p for p in FIXED if (game / p).is_file()}
    required = FIXED | set(LAYOUTS) | {CHIME}
    if args.game:
        required.discard(DRIP)
    print(f"[game] {game} files={len(names)}")
    errors.extend("missing game " + n for n in sorted(required - names))
    policy(names | required, errors)
    references(game, names, errors)
    if not args.game:
        pack = ROOT / "pack/config"
        print(f"[pack] {pack}")
        compare("pack", game, names, paths(pack), lambda n: (pack / n).read_bytes(), errors)
    if args.archive:
        print(f"[archive] {args.archive}")
        with ZipFile(args.archive) as z:
            prefix = "overrides/config/"
            files = [n[len(prefix):] for n in z.namelist() if not n.endswith("/")
                     and n.startswith(tuple(prefix + s for s in SCOPES))]
            if len(files) != len(set(files)):
                errors.append("duplicate archive paths")
            actual = set(files)
            if args.game and DRIP not in names:
                actual.discard(DRIP)
            compare("archive", game, names, actual, lambda n: z.read(prefix + n), errors)
    for error in errors:
        print("FAIL", error)
    print(f"[result] errors={len(errors)}")
    return int(bool(errors))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, BadZipFile) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        sys.exit(2)
