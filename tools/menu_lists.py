"""FancyMenu 3.11.2 list trim. Run python -B tools/menu_lists.py to verify installation."""
from io import BytesIO
from pathlib import Path
import re

from PIL import Image, ImageDraw

SCREENS = (
    "net.minecraft.client.gui.screens.worldselection.SelectWorldScreen",
    "net.minecraft.client.gui.screens.multiplayer.JoinMultiplayerScreen",
)
PAGES = (("select_world_screen", "mine", 48), ("join_multiplayer_screen", "launch", 32))


def _strip(theme: str, height: int) -> bytes:
    # ScreenCustomizationLayer stretches to list width. At 320 GUI pixels the
    # central 416 source pixels leave 208 clear for the 200-wide world search.
    im = Image.new("RGB", (640, height), "#101824")
    draw = ImageDraw.Draw(im)
    copper, steel, ink = "#cf814d", "#446078", "#0a101a"
    if theme == "foot":
        draw.line((0, 0, 639, 0), steel)
        draw.line((0, 1, 639, 1), ink)
        draw.line((0, 3, 639, 3), "#26394b")
    else:
        for x in range(640):
            edge = min(x, 639 - x)
            if edge < 112:
                ridge = (edge // 14) + (0, 2, 1, 4, 3, 2, 1)[edge // 6 % 7]
                draw.line((x, height - 13 + ridge, x, height - 1), "#22364a")
        for x, y in ((9, 7), (24, 11), (63, 5), (89, 13), (538, 7), (607, 6), (627, 12)):
            draw.line((x, y, x + 1, y), steel)
        if theme == "mine":
            # Headframe, winding wheel and cable to the hoist house.
            draw.line((46, 8, 14, 31), steel)
            for x in (33, 57):
                draw.line((45, 9, x, 43), steel, 3)
            for y, span in ((18, 5), (25, 7), (32, 9)):
                draw.line((45 - span, y, 45 + span, y), steel, 2)
                draw.line((45 - span, y, 46 + span, y + 7), steel)
            draw.ellipse((39, 4, 51, 16), ink, copper, 2)
            draw.rectangle((44, 9, 46, 11), copper)
            for x, y, w in ((6, 29, 22), (64, 35, 16), (554, 32, 28), (594, 25, 40)):
                draw.rectangle((x, y, x + w, 45), ink)
                draw.line((x, y, x + w, y), steel)
                for window in range(x + 4, x + w - 2, 6):
                    draw.rectangle((window, y + 4, window + 2, y + 6), copper)
            for x, y in ((603, 8), (615, 14)):
                draw.rectangle((x, y, x + 5, 24), "#344456")
                draw.line((x, y, x + 5, y), copper)
        else:
            # Pad gantry and launch vehicle at right, tracking dish at left.
            draw.polygon([(20, 9), (48, 21), (39, 24), (26, 20)], steel)
            draw.line((34, 15, 40, 8), steel, 2)
            draw.rectangle((39, 7, 41, 9), copper)
            draw.rectangle((30, 21, 35, 29), steel)
            draw.rectangle((583, 4, 592, 29), outline=steel, width=2)
            for y in (5, 12, 19):
                draw.line((584, y, 591, y + 7, 584, y + 7), steel)
                draw.line((592, y + 5, 603, y + 5), copper, 2)
            draw.polygon([(608, 2), (613, 9), (613, 19), (620, 27),
                          (596, 27), (603, 19), (603, 9)], "#97acb8")
            draw.rectangle((603, 12, 613, 14), copper)
            draw.rectangle((578, 27, 625, 29), ink)
        draw.line((0, height - 2, 639, height - 2), "#34495c")
        draw.line((0, height - 1, 639, height - 1), ink)
    buf = BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def files(game: Path) -> dict[str, bytes]:
    """Return relative paths below config/fancymenu. No filesystem changes."""
    base = "assets/ctc/list"
    data = {f"{base}_foot.png": _strip("foot", 64)}
    for screen, theme, height in PAGES:
        data[f"{base}_{theme}.png"] = _strip(theme, height)
        data[f"customization/ctc_{screen}.txt"] = f"""type = fancymenu_layout

layout-meta {{
  identifier = {screen}
  is_enabled = true
  widget_identifier_revision = 2
  render_custom_elements_behind_vanilla = true
  randommode = false
  layout_index = 0
  last_edited_time = 1798416000000
  [loading_requirement_container_meta:ctc-{screen}] = [groups:][instances:]
}}

scroll_list_customization {{
  preserve_scroll_list_header_footer_aspect_ratio = false
  scroll_list_header_texture = [source:local]/config/fancymenu/{base}_{theme}.png
  scroll_list_footer_texture = [source:local]/config/fancymenu/{base}_foot.png
  repeat_scroll_list_header_texture = false
  repeat_scroll_list_footer_texture = false
  render_scroll_list_header_shadow = true
  render_scroll_list_footer_shadow = true
}}
""".encode()
    return data


def check(game: Path) -> None:
    root = game / "config/fancymenu"
    registry = (root / "customizablemenus.txt").read_text("utf-8")
    for cls in SCREENS:
        if len(re.findall(rf"(?m)^[ \t]*{re.escape(cls)}\s*\{{", registry)) != 1:
            raise ValueError(f"Expected a single registration for {cls}")
    for name, expected in files(game).items():
        path = root / name
        if name.endswith(".png"):
            with Image.open(path) as found, Image.open(BytesIO(expected)) as reference:
                if found.size != reference.size or found.convert("RGBA").tobytes() != reference.convert("RGBA").tobytes():
                    raise ValueError(f"Unexpected list texture: {path}")
        elif path.read_text("utf-8") != expected.decode():
            raise ValueError(f"Unexpected list layout: {path}")


if __name__ == "__main__":
    check(Path(__file__).resolve().parents[1] / "minecraft")
    print("List layouts, textures and screen registrations OK")
