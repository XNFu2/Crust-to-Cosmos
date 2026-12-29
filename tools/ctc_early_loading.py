"""Generate or audit the CTC Drippy 3.2.1 early window. See docs/EARLY_LOADING.md."""

import argparse
import hashlib
import io
import re
import tomllib
from pathlib import Path
from ctc_paths import outputs

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
STAGE = outputs(ROOT) / "early-v4"
OPTIONS = Path("config/drippyloadingscreen/options.txt")
ART = Path("config/fancymenu/assets/ctc")
SETTINGS = {
    "window_title": "Crust to Cosmos",
    "background_color": "#081728",
    "background_preserve_aspect_ratio": "true",
    "background_texture_path": f"/{ART.as_posix()}/loading.apng",
    "hide_logo": "false",
    "logo_texture_path": f"/{ART.as_posix()}/title.png",
    "logo_width": "300", "logo_height": "84",
    "logo_position_offset_x": "0", "logo_position_offset_y": "-22",
    "hide_bar": "false",
    "bar_width": "-1", "bar_height": "-1",
    "bar_position_offset_x": "0", "bar_position_offset_y": "0",
    "bar_background_texture_path": "", "bar_progress_texture_path": "",
    "bar_frame_color": "#FFFFFF", "bar_fill_color": "#FFFFFF",
    "bar_show_text": "false",
    # Six startup lines can cover the native bar in a short window.
    "hide_logger": "true",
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
    return source


def native_bar_bounds(width, height):
    """Offline only. Drippy 3.2.1 computeBar and buildProgressBarWidget agree."""
    half = int(min(width * 0.75, height) * 0.5)
    y = int(height * 0.8325)
    return width // 2 - half, y - 5, width // 2 + half, y + 5


def preview_native_bar(draw, width, height, scale, progress):
    """Illustrate native placement on a preview PNG only."""
    x, y, r, b = native_bar_bounds(width, height)
    draw.rectangle((x*scale, y*scale, r*scale-1, b*scale-1), outline="white", width=scale)
    end = x + 2 + round((r - x - 4) * progress)
    draw.rectangle(((x+2)*scale, (y+2)*scale, end*scale-1, (b-2)*scale-1), fill="white")


def validate_layout():
    for width, height in ((320, 240), (427, 240), (534, 300), (800, 450), (960, 540), (997, 751)):
        logo_bottom = height // 2 + int(SETTINGS["logo_position_offset_y"]) + int(SETTINGS["logo_height"]) // 2
        x, top, right, bottom = native_bar_bounds(width, height)
        if (int(SETTINGS["logo_width"]) > width or not (0 <= x < right <= width)
                or not (logo_bottom < top < bottom <= height)):
            raise ValueError(f"Overlapping early loading elements at {width}x{height}")


def read_motion(directory, name, installed):
    """Read an already generated background and validate all frames before staging."""
    path = directory / name
    if not path.exists():
        path = installed / name
    data = path.read_bytes()
    with Image.open(io.BytesIO(data)) as image:
        if (image.format != "PNG" or image.mode != "RGBA" or image.size != (640, 360)
                or not image.is_animated or image.info.get("loop") != 0
                or image.info.get("default_image") or image.info.get("bbox") != (0, 0, 640, 360)):
            raise ValueError(f"Expected looping 640x360 RGBA APNG with a full first frame: {path}")
        duration = 0
        for index in range(image.n_frames):
            image.seek(index)
            image.load()
            delay = image.info.get("duration", 0)
            if delay <= 0 or image.getchannel("A").getextrema() != (255, 255):
                raise ValueError(f"Invalid delay or transparent background in {path} frame {index}")
            duration += delay
        if not 4000 <= round(duration) <= 6000:
            raise ValueError(f"Expected a 4-6 second loop in {path}, got {duration:g} ms")
    return data


def art_files(directory, installed):
    files = {"loading.apng": read_motion(directory, "loading.apng", installed)}
    for name, size in (("loading.png", (1920, 1080)), ("title.png", (1200, 336))):
        path = directory / name
        files[name] = path.read_bytes()
        with Image.open(io.BytesIO(files[name])) as image:
            if image.format != "PNG" or image.is_animated or image.size != size:
                raise ValueError(f"Expected {size} PNG: {path}")
            image.load()
            if name == "title.png" and image.convert("RGBA").getchannel("A").getextrema() != (0, 255):
                raise ValueError(f"Expected transparent title with opaque pixels: {path}")
    return files


def preview(directory):
    """Illustrative 800x450 GUI at scale 2; no game or mod code is executed."""
    with Image.open(directory / "loading.apng") as background:
        view = ImageOps.fit(background.convert("RGB"), (1600, 900), method=Image.Resampling.NEAREST)
    with Image.open(directory / "title.png") as title:
        logo = title.convert("RGBA").resize((2 * int(SETTINGS["logo_width"]), 2 * int(SETTINGS["logo_height"])))
        position = (800 - logo.width // 2, 450 + 2 * int(SETTINGS["logo_position_offset_y"]) - logo.height // 2)
        view.paste(logo, position, logo)
    preview_native_bar(ImageDraw.Draw(view), 800, 450, 2, 0.58)
    view.save(STAGE / "early-preview.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, default=ROOT / "minecraft", help="read-only game directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="stage configuration and art in outputs/early-v4")
    mode.add_argument("--staged", action="store_true", help="check staged config and art against their sources")
    mode.add_argument("--preview", action="store_true", help="check staged files and render an illustrative PNG")
    args = parser.parse_args()
    validate_layout()
    fml = tomllib.loads((args.game / "config/fml.toml").read_text(encoding="utf-8-sig"))
    if fml.get("earlyWindowControl") is not True or fml.get("earlyWindowProvider") != "drippy_early_window":
        raise ValueError("Drippy early window not selected in fml.toml")
    original = (args.game / OPTIONS).read_text(encoding="utf-8-sig")
    result = themed(original)
    staged = args.write or args.staged or args.preview
    target = (STAGE if staged else args.game) / OPTIONS
    installed = args.game / ART
    art = art_files(outputs(ROOT) / "brand-v4" if staged else installed, installed)
    if staged:
        for name, data in art.items():
            asset = STAGE / ART / name
            if args.write:
                asset.parent.mkdir(parents=True, exist_ok=True)
                asset.write_bytes(data)
            if asset.read_bytes() != data:
                raise ValueError(f"Staged asset differs: {asset}")
    if args.write:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(result, encoding="utf-8", newline="\n")
    else:
        if target.read_text(encoding="utf-8-sig").rstrip() != result.rstrip():
            raise ValueError(f"Early loading settings differ: {target}")
        if args.preview:
            preview(STAGE / ART)
    print(f"{'Generated' if args.write else 'Checked'} {target} SHA-256 {hashlib.sha256(target.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, EOFError, SyntaxError) as error:
        raise SystemExit(str(error))
