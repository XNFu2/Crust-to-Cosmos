"""Generate or audit the CTC Drippy 3.2.1 early window. See docs/EARLY_LOADING.md."""

import argparse
import hashlib
import re
import tomllib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "outputs/early-v4"
OPTIONS = Path("config/drippyloadingscreen/options.txt")
ART = Path("config/fancymenu/assets/ctc")
SETTINGS = {
    "window_title": "Crust to Cosmos",
    "background_color": "#081728",
    "background_preserve_aspect_ratio": "true",
    "background_texture_path": f"/{ART.as_posix()}/loading.png",
    "hide_logo": "false",
    "logo_texture_path": f"/{ART.as_posix()}/title.png",
    "logo_width": "300", "logo_height": "84",
    "logo_position_offset_x": "0", "logo_position_offset_y": "-22",
    "hide_bar": "false",
    "bar_width": "244", "bar_height": "8",
    "bar_position_offset_x": "0", "bar_position_offset_y": "-43",
    "bar_background_texture_path": "", "bar_progress_texture_path": "",
    "bar_frame_color": "#72E7EF", "bar_fill_color": "#FFB55D",
    "bar_show_text": "true", "bar_text": "{progress}%",
    "bar_text_color": "#DCF9FF", "bar_text_scale": "1.0",
    "hide_logger": "false", "logger_text_color": "#BBD8E6",
    "logger_text_scale": "0.5",
    "logger_position_offset_x": "0", "logger_position_offset_y": "0",
}


def themed(source):
    """Keep all unrelated options and refuse to guess missing/duplicated keys."""
    if re.findall(r"(?m)^I:early_loading_layout_version[ \t]*=[ \t]*'([^']*)';[ \t]*$", source) != ["2"]:
        raise ValueError("Expected Drippy early layout version 2")
    for key, value in SETTINGS.items():
        pattern = rf"(?m)^([BISF]:early_loading_{key}[ \t]*=[ \t]*')[^'\r\n]*(';[ \t]*)$"
        source, count = re.subn(pattern, lambda m: m[1] + value + m[2], source)
        if count != 1:
            raise ValueError(f"Expected one early_loading_{key}, got {count}")
    return source.rstrip() + "\n"


def validate_layout():
    # Drippy 3.2.1 EarlyLoadingLayout, EarlyLoadingRenderer and EarlyWindowCanvas.
    # A 1x GUI yields the tallest logger (six lines, each 9 + 1 units high).
    for width, height in ((320, 240), (427, 240), (534, 300), (800, 450), (960, 540)):
        logo_bottom = height // 2 + int(SETTINGS["logo_position_offset_y"]) + int(SETTINGS["logo_height"]) // 2
        bar_center = int(height * 0.8325) + int(SETTINGS["bar_position_offset_y"])
        bar_top = bar_center - int(SETTINGS["bar_height"]) // 2
        text_bottom = bar_top + int(SETTINGS["bar_height"]) + 2 + 9
        log_top = height - 4 - 6 * 10
        if (max(int(SETTINGS["logo_width"]), int(SETTINGS["bar_width"])) > width
                or logo_bottom >= bar_top or text_bottom >= log_top):
            raise ValueError(f"Overlapping early loading elements at {width}x{height}")


def validate_art(directory):
    for name, size in (("loading.png", (1920, 1080)), ("title.png", (1200, 336))):
        path = directory / name
        with Image.open(path) as image:
            if image.format != "PNG" or image.size != size:
                raise ValueError(f"Expected {size} PNG: {path}")
            image.load()
            if name == "title.png" and image.convert("RGBA").getchannel("A").getextrema() != (0, 255):
                raise ValueError(f"Expected transparent title with opaque pixels: {path}")


def preview(directory):
    """Illustrative 800x450 GUI at scale 2; no game or mod code is executed."""
    with Image.open(directory / "loading.png") as background:
        view = ImageOps.fit(background.convert("RGB"), (1600, 900))
    with Image.open(directory / "title.png") as title:
        logo = title.convert("RGBA").resize((2 * int(SETTINGS["logo_width"]), 2 * int(SETTINGS["logo_height"])))
        position = (800 - logo.width // 2, 450 + 2 * int(SETTINGS["logo_position_offset_y"]) - logo.height // 2)
        view.paste(logo, position, logo)
    draw = ImageDraw.Draw(view)
    w, h = int(SETTINGS["bar_width"]), int(SETTINGS["bar_height"])
    x, y = 800 - w, 2 * (int(0.8325 * 450) + int(SETTINGS["bar_position_offset_y"])) - h
    draw.rectangle((x, y, x + 2 * w - 1, y + 2 * h - 1), outline=SETTINGS["bar_frame_color"], width=2)
    draw.rectangle((x + 4, y + 4, x + 3 + 2 * round((w - 4) * 0.58), y + 2 * h - 5), fill=SETTINGS["bar_fill_color"])
    draw.text((800, y + 2 * h + 4), "58%", font=ImageFont.load_default(size=20),
              anchor="mt", fill=SETTINGS["bar_text_color"])
    draw.text((8, 892), "Startup messages / static preview", anchor="lb",
              font=ImageFont.load_default(size=11), fill=SETTINGS["logger_text_color"])
    view.save(STAGE / "early-preview.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, default=ROOT / "minecraft", help="read-only game directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="generate only outputs/early-v4 configuration")
    mode.add_argument("--staged", action="store_true", help="check staged config and outputs/brand-v4 art")
    mode.add_argument("--preview", action="store_true", help="check staged files and render an illustrative PNG")
    args = parser.parse_args()
    validate_layout()
    fml = tomllib.loads((args.game / "config/fml.toml").read_text(encoding="utf-8-sig"))
    if fml.get("earlyWindowControl") is not True or fml.get("earlyWindowProvider") != "drippy_early_window":
        raise ValueError("Drippy early window not selected in fml.toml")
    original = (args.game / OPTIONS).read_text(encoding="utf-8-sig")
    result = themed(original)
    staged = args.staged or args.preview
    target = (STAGE if args.write or staged else args.game) / OPTIONS
    if args.write:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(result, encoding="utf-8", newline="\n")
    else:
        if target.read_text(encoding="utf-8-sig").rstrip() != result.rstrip():
            raise ValueError(f"Early loading settings differ: {target}")
        directory = ROOT / "outputs/brand-v4" if staged else args.game / ART
        validate_art(directory)
        if args.preview:
            preview(directory)
    print(f"{'Generated' if args.write else 'Checked'} {target} SHA-256 {hashlib.sha256(target.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
