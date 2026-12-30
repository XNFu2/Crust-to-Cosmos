"""Generate the CTC FancyMenu skin and check it without launching Minecraft.

--write stages only outputs/menu-v4/. --staged checks those files. No flag
checks the installed files. --preview-title writes two previews of the
installed menu under outputs/pack-version/. See docs/MENU_V4.md.
"""
import argparse
import io
import json
import math
import re
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont, ImageOps

if __package__:
    from . import menu_journey as journey, menu_lists
    from .ctc_paths import outputs
    from .ctc_early_loading import SETTINGS as EARLY, native_bar_bounds, preview_native_bar, read_motion
    from .pack_version import read_version, title_version
else:
    import menu_journey as journey
    import menu_lists
    from ctc_paths import outputs
    from ctc_early_loading import SETTINGS as EARLY, native_bar_bounds, preview_native_bar, read_motion
    from pack_version import read_version, title_version

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "minecraft"
STAGE = outputs(ROOT) / "menu-v4"
FM = Path("config/fancymenu")
ASSETS = "assets/ctc"
LOCAL = f"[source:local]/{FM.as_posix()}/{ASSETS}/"
CHIME = "menu_enter_chime.wav"
TITLE = "title_screen"
JOURNEY = "ctc_journey"
LOADING = "drippy_loading_overlay"
PANEL_SIZE = (390, 286)
PAGE_SIZE = (600, 420)
SIZES = [(320,240), (427,240), (480,270), (534,300), (640,360), (800,450),
         (854,480), (960,540), (1147,480), (1280,720), (1920,1080), (2560,1080)]
for width, height in (PANEL_SIZE, PAGE_SIZE):
    SIZES.extend((width+dx, height+dy) for dx in (-1,0,1) for dy in (-1,0,1))
VERSION = "Minecraft 1.21.1   /   NeoForge"
PACK_COLOR = "#FFDA93"
EMPTY = "[groups:][instances:]"
# Only used in previews. The layout keeps each original translated widget label.
LABELS = {"singleplayer": "单人游戏", "multiplayer": "多人游戏", "mods": "模组",
          "options": "选项…", "realms": "Minecraft Realms", "quit": "退出游戏",
          "language": "", "accessibility": "", "config": "", "dungeonconfig": ""}
# Name, horizontal offset, y relative to center, width, height, button style
ROWS = [
    ("singleplayer", 0, -31, 175, 25, "solo"),
    ("multiplayer", 0, -2, 175, 25, "multi"),
    ("mods", 0, 28, 85, 21, "utility"),
    ("options", 90, 28, 85, 21, "utility"),
    ("realms", 0, 53, 100, 21, "online"),
    ("quit", 105, 53, 70, 21, "leave"),
]
# Both gear buttons paint their own icons and retain their original actions.
GEARS = {"dungeonconfig": "604282", "config": "604354"}
TOOLS = (*GEARS, "language", "accessibility")
IDS = {k: f"mc_titlescreen_{k}_button" for k in LABELS}
# At 1000x1000 DungeonConfig sits four units right of Singleplayer (400,282),
# and Supplementaries sits four units right of the Mods button (400,354).
IDS.update(mods="titlescreen_mods_button", **GEARS)
HIDDEN = ("minecraft_logo_widget", "minecraft_splash_widget",
          "minecraft_realms_notification_icons_widget", "minecraft_branding_widget")
STATES = {"backgroundnormal": "normal", "backgroundhovered": "hover",
          "background_texture_inactive": "inactive"}
ART = {"main.png": (1920, 1080), "loading.png": (1920, 1080), "title.png": (1200, 336),
       "icon_16.png": (16, 16), "icon_32.png": (32, 32)}


def block(kind, **kw):
    def value(v):
        return str(v).lower() if isinstance(v, bool) else str(v)
    return kind + " {\n" + "".join(f"  {k} = {value(v)}".rstrip()+"\n" for k, v in kw.items()) + "}\n\n"


def calc(expression):
    # FancyMenu substitutes nested placeholders before parsing the outer one.
    return '{"placeholder":"calc","values":{"expression":"' + expression + '","decimal":"false"}}'


def left(offset=0):
    return calc('{"placeholder":"guiwidth"} * 0.18 - 48' +
                (" - " if offset < 0 else " + ") + str(abs(offset)))


def geometry(anchor, x, y, w, h):
    return dict(anchor_point=anchor, sticky_anchor=False, x=x, y=y, width=w, height=h,
                stretch_x=False, stretch_y=False, auto_sizing=False, stay_on_screen=True)


def size_test(size):
    # One IsNumberRequirement containing two comparisons. The inverse covers
    # both a short window and a narrow one, without duplicate clickable widgets.
    return "".join('["mode":"bigger-than-or-equals","number":"{"placeholder":"gui' +
                   axis + '"}","compare_with":"' + str(limit) + '"]$'
                   for axis,limit in zip(("width","height"),size))


def element(kind, name, condition=None, **kw):
    req = f"ctc-req-{name}"
    group = "vanilla_button" if kind == "vanilla_button" else "element"
    meta = f"[loading_requirement_container_meta:{req}]"
    requirements = {meta: EMPTY}
    if condition == "gears":
        requirements[meta] = "[groups:][instances:" + "".join("has-"+n+";" for n in GEARS) + "]"
        for n, widget in GEARS.items():
            rule = "fancymenu_visibility_requirement_is_button_active"
            requirements[f"[loading_requirement:{rule}][requirement_mode:if][req_id:has-{n}]"] = widget
    elif condition:
        test, positive = condition
        rule, value = ("drippy_is_game_startup_loading", "") if test == "startup" else (
            "fancymenu_visibility_requirement_is_number", size_test(test))
        mode = "if" if positive else "if_not"
        item = "show-" + name
        requirements = {meta: f"[groups:][instances:{item};]",
                        f"[loading_requirement:{rule}][requirement_mode:{mode}][req_id:{item}]": value}
    return block(group, element_type=kind, instance_identifier=name,
                 appearance_delay="no_delay", disappearance_delay="no_delay",
                 fade_in_v2="no_fading", fade_out="no_fading", base_opacity="1.0",
                 element_loading_requirement_container_identifier=req,
                 **requirements, **kw)


def header(screen, background):
    animated = screen in (TITLE, LOADING)
    image = LOCAL + background
    return ("type = fancymenu_layout\n\n" +
            block("layout-meta", identifier=screen, is_enabled=True, widget_identifier_revision=2,
                  render_custom_elements_behind_vanilla=screen == TITLE, randommode=False, layout_index=0,
                  last_edited_time=1798416000000,
                  **{f"[loading_requirement_container_meta:ctc-{screen}]": EMPTY}) +
            block("menu_background", instance_identifier=f"ctc-{screen}-sky",
                  background_type="image", show_background=True,
                  image_path=image+(".apng" if animated else ".png"), fallback_path=image+".png",
                  slide=False, repeat_texture=False, parallax=False, restart_animated_on_menu_load=False) +
            block("customization", action="backgroundoptions", keepaspectratio=True) +
            block("scroll_list_customization", show_screen_background_overlay_on_custom_background=False,
                  apply_vanilla_background_blur=False))


def hide(*names):
    return "".join(block("vanilla_button", element_type="vanilla_button", instance_identifier=name,
                         is_hidden=True, automated_button_clicks=0) for name in names)


def button(name, style, **pos):
    action = "ctc-action-" + name
    bg = {key: LOCAL + f"{style}_{state}.png" for key, state in STATES.items()} if style else {}
    return element("vanilla_button", IDS[name], button_element_executable_block_identifier=action,
                   **{f"[executable_block:{action}][type:generic]": "[executables:]"},
                   is_hidden=False, navigatable=True, automated_button_clicks=0,
                   transparent_background=False, nine_slice_custom_background=False,
                   underline_label_on_hover=False, label_shadow=True,
                   label_hover_color="#FFFFFFFF", **bg, **pos)


def local(key):
    return '{"placeholder":"local","values":{"key":"ctc.menu.' + key + '"}}'


def custom_button(name, key, style, action, argument, **pos):
    group = "ctc-block-" + name
    item = "ctc-click-" + name
    return element("custom_button", name, label=local(key), label_scale="1.0",
                   button_element_executable_block_identifier=group,
                   **{f"[executable_block:{group}][type:generic]": f"[executables:{item}]",
                      f"[executable_action_instance:{item}][action_type:{action}]": argument},
                   is_hidden=False, navigatable=True, automated_button_clicks=0,
                   transparent_background=False, nine_slice_custom_background=False,
                   underline_label_on_hover=False, label_shadow=True, label_hover_color="#FFFFFFFF",
                   **{k:LOCAL+f"{style}_{v}.png" for k,v in STATES.items()}, **pos)


def caption(name, text, color, scale="1.0", **pos):
    return element("text_v2", name, source=f"^^^%n%{text}%n%^^^", source_mode="direct",
                   shadow=True, scale=scale, base_color=color+"FF", text_border=0, line_spacing=2,
                   enable_scrolling=False, auto_line_wrapping=False, remove_html_breaks=True,
                   parse_markdown=True, interactable=False, **pos)


def title_layout():
    layout = header(TITLE, "main")
    # FancyMenu keys its session cache by this stable ticker instance ID.
    cue = json.dumps(dict(audioSource=LOCAL + CHIME, soundChannel="master", baseVolume=0.55),
                     separators=(",", ":"))
    layout += element("fancymenu_customization_item_ticker", "ctc-startup-chime",
                      tick_mode="once_per_session", is_async=False, tick_delay=0,
                      ticker_element_executable_block_identifier="ctc-chime",
                      **{"[executable_block:ctc-chime][type:generic]": "[executables:ctc-play]",
                         "[executable_action_instance:ctc-play][action_type:play_audio]": cue})
    # A 320x240 GUI still fits every action, including Journey. Large chrome
    # and secondary version info are optional. No duplicate native controls.
    for name, file, expanded, dx, y, w, h in [
        ("panel", "panel", True, -21, -137, 217, 274),
        ("title", "title", True, -11, -121, 197, 55),
        ("title-small", "title", False, 0, -112, 175, 49),
        ("version-rule", "version_rule", True, 0, -55, 175, 9),
    ]:
        layout += element("image", "ctc-"+name, source=LOCAL+file+".png",
                          condition=(PANEL_SIZE, expanded), advanced_posx=left(dx),
                          **geometry("mid-left", 24+dx, y, w, h))
    layout += caption("ctc-pack-version", f"CTC v{read_version(ROOT)}", PACK_COLOR,
                      advanced_posx=left(), **geometry("mid-left", 24, -57, 175, 12))
    layout += element("image", "ctc-toolbar", source=LOCAL+"toolbar.png", condition="gears",
                      **geometry("top-right", -107, 5, 102, 30))
    for name, offset, y, w, h, skin in ROWS:
        layout += button(name, skin, advanced_posx=left(offset), **geometry("mid-left", 24+offset, y, w, h))
    for i, name in enumerate(TOOLS):
        x = -30 - 24 * (len(TOOLS) - 1 - i)
        layout += button(name, None if name in GEARS else "square",
                         **geometry("top-right", x, 10, 20, 20))
    layout += custom_button("ctc-route", "journey", "route", "opengui", JOURNEY,
                            advanced_posx=left(), **geometry("mid-left", 24, 81, 175, 24))
    layout += caption("ctc-version", VERSION, "#C2E2EC", advanced_posx=left(),
                      condition=(PANEL_SIZE, True), **geometry("mid-left", 24, 111, 175, 14))
    return layout + hide(*HIDDEN)


def loading_layout():
    w, h = (int(EARLY["logo_"+k]) for k in ("width", "height"))
    layout = header(LOADING, "loading")
    layout += element("image", "ctc-loading-title", source=LOCAL+"title.png",
                      **geometry("mid-centered", -w//2, int(EARLY["logo_position_offset_y"])-h//2, w, h))
    # No screen dimensions are required during startup. Fit a 14px caption
    # 50px below center even at the vanilla 240px minimum GUI height.
    layout += element("image", "ctc-loading-rule", source=LOCAL+"loading_rule.png",
                      **geometry("mid-centered", -102, 51, 204, 9))
    for key in ("startup", "reload"):
        layout += caption("ctc-"+key, local(key), journey.PEARL, condition=("startup", key=="startup"),
                          **geometry("mid-centered", -75, 48, 150, 14))
    return layout + hide("mojang_logo")


def journey_layout():
    layout = header(JOURNEY, "journey")
    for compact in (False, True):
        suffix = "-small" if compact else ""
        def pos(x, y, w, h):
            return dict(condition=(PAGE_SIZE, not compact), **geometry("mid-centered", x, y, w, h))

        if not compact:
            layout += element("image", "ctc-journey-rule", source=LOCAL+"journey_rule.png",
                              **pos(-153,-196,306,9))
            layout += caption("ctc-intro", local("intro"), "#B3D4E2", **pos(-160,-170,320,14))
        layout += caption("ctc-guide"+suffix, local("journey"), journey.PEARL,
                          scale="1.5" if compact else "2.0",
                          **(pos(-108,-114,216,20) if compact else pos(-145,-204,290,26)))
        for i, (theme, _, color) in enumerate(journey.CHAPTERS):
            name = "ctc-" + theme
            y = -85 + 56*i if compact else -138 + 96*i
            art = theme + ("_small" if compact else "") + ".png"
            layout += element("image", name+"-art"+suffix, source=LOCAL+art,
                              **(pos(-150,y,300,52) if compact else pos(-288,y,576,84)))
            layout += caption(name+suffix, local(theme), color, scale="1.0" if compact else "1.5",
                              **(pos(-120,y+6,150,12) if compact else pos(-236,y+10,163,19)))
            for row in (1, 2):
                key = theme + str(row)
                text_box = (pos(-142,y+7+row*13,196,12) if compact
                            else pos(-276,y+20+row*18,242,14))
                layout += caption("ctc-"+key+suffix, local(key), journey.PEARL, **text_box)
        layout += custom_button("ctc-back"+suffix, "back", "return", "back_to_last_screen", "",
                                **pos(-64, 90 if compact else 160, 128, 24))
    return layout.rstrip("\n") + "\n"


def button_image(style, w, h, state):
    """Draw a pixel bevel with clipped corners, a status rail and a play mark."""
    play = style in ("solo", "multi")
    accent = {"solo": "#FFB55D", "leave": "#FF926B"}.get(style, "#72E7EF")
    hover = state == "hover"
    edge = accent if hover else ("#6896A7" if play else "#4A697F")
    face = "#164760" if hover else ("#102C42" if play else "#0D2134")
    if style in ("solo", "leave") and hover:
        face = "#73412C"
    if state == "inactive":
        face, edge, accent = "#121A26", "#364054", "#65707C"
    image = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(image)

    def plate(i, c):
        r, b = w-1-i, h-1-i
        d.polygon([(i+2,i), (r-2,i), (r,i+2), (r,b-2), (r-2,b), (i+2,b), (i,b-2), (i,i+2)], c)
    plate(0, "#050C19")
    plate(1, edge)
    plate(2, face)
    d.line((3, h-3, w-4, h-3), "#081626")
    if play:
        d.rectangle((3, 4, 4, h-5), accent)
        mid = h//2
        if style == "solo":
            d.polygon(((12, mid-4), (18, mid), (12, mid+4)), accent)
        else:
            for y in (mid-4, mid+1):
                d.rectangle((11, y, 19, y+3), accent)
                d.point((13, y+1), face)
        for k in range(3):
            x = w - 18 + 4*k
            d.line((x, mid+2, x+2, mid-2), accent if hover else edge)
    elif hover:
        d.line((5, h-3, w-6, h-3), accent)
    return image


def png(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def options():
    source = (GAME / FM / "options.txt").read_text(encoding="utf-8-sig")
    settings = dict(modpack_mode="true", show_customization_overlay="false",
                    custom_window_title=EARLY["window_title"], show_custom_window_icon="true",
                    custom_window_icon_macos=f"/{FM.as_posix()}/{ASSETS}/icon.icns",
                    custom_window_icon_16=f"/{FM.as_posix()}/{ASSETS}/icon_16.png",
                    custom_window_icon_32=f"/{FM.as_posix()}/{ASSETS}/icon_32.png")
    for key, value in settings.items():
        source, n = re.subn(rf"(?m)^([BS]:{key} = ')[^'\n]*(';)$", rf"\g<1>{value}\2", source)
        if n != 1:
            raise ValueError(f"Expected one option {key}, got {n}")
    return source


def files(brand):
    menus = (GAME / FM / "customizablemenus.txt").read_text(encoding="utf-8-sig").rstrip()
    for screen in ("de.keksuccino.drippyloadingscreen.customization.DrippyOverlayScreen",
                   "net.minecraft.client.gui.screens.TitleScreen", *menu_lists.SCREENS):
        if screen+" {" not in menus:
            menus += "\n\n" + screen + " {\n}"
    # CustomGuiBaseScreen draws its title separately at y=8, above our localized heading.
    registration = ("type = custom_gui_screens\n\noverridden_screens {\n}\n\n" +
                    block("custom_gui", identifier=JOURNEY, title="", allow_esc=True,
                          popup_mode=False)).rstrip() + "\n"
    result = {"customizablemenus.txt": (menus+"\n").encode(), "options.txt": options().encode(),
              "custom_gui_screens.txt": registration.encode(),
              "customization/ctc_journey.txt": journey_layout().encode(),
              "customization/ctc_title.txt": title_layout().encode(),
              "customization/ctc_resources.txt": loading_layout().encode()}
    result.update(menu_lists.files(GAME))
    # The selected recording lives with the other installed assets, independent of brand artwork.
    result[f"{ASSETS}/{CHIME}"] = (GAME / FM / ASSETS / CHIME).read_bytes()
    for i, lang in enumerate(journey.LOCALES):
        data = {"ctc.menu."+key: pair[i] for key, pair in journey.COPY.items()}
        result[f"custom_locals/{lang}.json"] = (json.dumps(data, indent=2, ensure_ascii=False)+"\n").encode()
    for name, art in journey.art(GAME):
        result[f"{ASSETS}/{name}.png"] = png(art)
    for name, dims in ART.items():
        with Image.open(brand / name) as im:
            if im.format != "PNG" or im.is_animated or im.size != dims:
                raise ValueError(f"Expected {name} PNG {dims}, got {im.size}")
            im.verify()
        result[f"{ASSETS}/{name}"] = (brand / name).read_bytes()
    for name in ("main.apng", "loading.apng"):
        # An incomplete candidate must not silently borrow a previous animation.
        result[f"{ASSETS}/{name}"] = read_motion(brand, name, brand)
    source_icon = brand / ("icon.icns" if brand == GAME/FM/ASSETS else "icon_1024.png")
    with Image.open(source_icon) as icon:
        if icon.size != (1024, 1024):
            raise ValueError(f"Expected a 1024px icon in {source_icon}")
        stream = io.BytesIO()
        icon.convert("RGBA").save(stream, format="ICNS")
        result[f"{ASSETS}/icon.icns"] = stream.getvalue()
    for *_, w, h, style in ROWS + [(20, 20, "square"), (175, 24, "route"), (128, 24, "return")]:
        for state in STATES.values():
            image = button_image(style, w, h, state)
            if style == "route":
                image = journey.journey_button(GAME/journey.QUEST, image, state)
            result[f"{ASSETS}/{style}_{state}.png"] = png(image)
    return result


def check_bindings():
    """Look for the configured identifiers in the actual enabled JARs."""
    prefix = "de/keksuccino/"
    fm = prefix + "fancymenu/"
    drippy = prefix + "drippyloadingscreen/customization/"
    for pattern, checks in [
        ("fancymenu_neoforge_3.11.2_MC_1.21.1.jar", {
            fm+"customization/widget/identification/identificationcontext/contexts/TitleScreenWidgetIdentificationContext":
                [v for k, v in IDS.items() if k not in GEARS],
            fm+"mixin/mixins/common/client/MixinTitleScreen": HIDDEN,
            fm+"customization/background/backgrounds/image/ImageMenuBackground": ["image_path", "fallback_path"],
            fm+"util/file/type/types/FileTypes": ["APNG_IMAGE", "image/apng"],
            fm+"customization/element/elements/button/custombutton/ButtonElementBuilder": STATES,
            fm+"customization/element/elements/ticker/TickerElementBuilder":
                ["fancymenu_customization_item_ticker", "ticker_element_executable_block_identifier", "tick_mode"],
            fm+"customization/element/elements/ticker/TickerElement$TickMode": ["once_per_session"],
            fm+"customization/action/actions/audio/PlayAudioAction": ["play_audio"],
            fm+"customization/action/actions/audio/PlayAudioAction$PlayAudioConfig":
                ["audioSource", "soundChannel", "baseVolume"],
            fm+"customization/action/actions/screen/OpenScreenAction": ["opengui"],
            fm+"customization/action/actions/screen/BackToLastScreenAction": ["back_to_last_screen"],
            fm+"customization/customgui/CustomGui": ["allow_esc"],
            fm+"customization/customgui/CustomGuiHandler": ["custom_gui_screens"],
            fm+"customization/placeholder/placeholders/advanced/LocalizationPlaceholder": ["local", "key"],
            fm+"customization/requirement/requirements/IsNumberRequirement":
                ["fancymenu_visibility_requirement_is_number", "bigger-than-or-equals"],
            fm+"customization/requirement/requirements/gui/IsButtonActiveRequirement":
                ["fancymenu_visibility_requirement_is_button_active"],
            fm+"customization/screen/identifier/UniversalScreenIdentifierRegistry":
                [screen for screen, *_ in menu_lists.PAGES],
        }),
        ("drippyloadingscreen_neoforge_3.2.1_MC_1.21.1.jar", {
            drippy+"requirements/IsGameStartupLoadingRequirement": ["drippy_is_game_startup_loading"],
            drippy+"DrippyOverlayScreen": ["mojang_logo", "progress_bar", "buildProgressBarWidget",
                                          "getCurrentProgressDrippy"],
        }),
        ("drippyloadingscreen-earlywindow_neoforge_3.2.1_MC_1.21.1.jar", {
            prefix+"drippyloadingscreen/earlywindow/window/texture/EarlyWindowTextureLoader":
                ["isAnimatedPng", "decodeApng", "uploadAnimation"],
        }),
    ]:
        with ZipFile(GAME/"mods"/pattern) as jar:
            for cls, expected in checks.items():
                data = jar.read(cls+".class")
                for k in expected:
                    if k.encode() not in data:
                        raise ValueError(f"Missing identifier {k} in {cls}")


def elements(layout):
    for body in re.findall(r"^(?:element|vanilla_button) \{\n(.*?)^\}", layout, re.M|re.S):
        yield {key:value.strip() for key, _, value in
               (row.strip().partition(" =") for row in body.splitlines())}


def active(props, w, h, startup, gears):
    for key, value in props.items():
        if not key.startswith("[loading_requirement:"):
            continue
        if ":drippy_is_game_startup_loading]" in key:
            match = startup
        elif ":fancymenu_visibility_requirement_is_button_active]" in key:
            match = value in gears
        elif ":fancymenu_visibility_requirement_is_number]" in key:
            minimum = next(s for s in (PANEL_SIZE, PAGE_SIZE) if value == size_test(s))
            match = w >= minimum[0] and h >= minimum[1]
        else:
            raise ValueError(f"Unknown visibility condition {key}")
        if match != ("[requirement_mode:if]" in key):
            return False
    return props.get("is_hidden") != "true"


def boxes(layout, w, h, startup=True, gears=tuple(GEARS.values())):
    """Check custom elements against each other and the native loading bar."""
    boxes_by_id = {}
    if LOADING in layout:
        if any(token in layout for token in ("progress_bar", "game_loading_progress", "frame.png")):
            raise ValueError("Loading layout must leave the native progress bar untouched")
        boxes_by_id["progress_bar"] = native_bar_bounds(w, h)
    occupied = dict(boxes_by_id)
    for props in elements(layout):
        if props["element_type"] == "fancymenu_customization_item_ticker" or not active(props, w, h, startup, gears):
            continue
        name = props["instance_identifier"]
        anchor = props["anchor_point"]
        x = int(props["x"]) + {"mid-centered": w//2, "top-right": w, "mid-left": 0}[anchor]
        y = int(props["y"]) + (h//2 if anchor.startswith("mid-") else 0)
        if "advanced_posx" in props:
            off = next(n for n in (-21,-11,0,90,105) if left(n) == props["advanced_posx"])
            x = math.floor(w*0.18 - 48 + off + 0.5)
        r, b = x + int(props["width"]), y + int(props["height"])
        if name in boxes_by_id or not (0 <= x < r <= w and 0 <= y < b <= h):
            raise ValueError(f"Duplicate or clipped element {name} at {w}x{h}")
        boxes_by_id[name] = (x,y,r,b)
        if props["element_type"] == "image" and name not in ("ctc-title","ctc-title-small","ctc-loading-title"):
            continue  # Bounded non-interactive decorative layer beneath labels and controls.
        for other, (l2,t2,r2,b2) in occupied.items():
            if max(x,l2) < min(r,r2) and max(y,t2) < min(b,b2):
                raise ValueError(f"{name} overlaps {other} at {w}x{h}")
        occupied[name] = (x,y,r,b)
    if f"identifier = {TITLE}\n" in layout:
        if ("ctc-toolbar" in boxes_by_id) != set(GEARS.values()).issubset(gears):
            raise ValueError("Unexpected toolbar background")
        if not set(IDS.values()) | {"ctc-route", "ctc-pack-version"} <= occupied.keys():
            raise ValueError("Missing title action or version")
        if sum(k in occupied for k in ("ctc-title","ctc-title-small")) != 1:
            raise ValueError("Expected one logo")
        if occupied["ctc-route"][3] > h-12:
            raise ValueError("Journey action too close to copyright")
    elif LOADING in layout:
        if ("ctc-startup" in occupied, "ctc-reload" in occupied) != (startup, not startup):
            raise ValueError("Loading phase visibility")
    elif f"identifier = {JOURNEY}\n" in layout:
        if len(occupied) != (12 if w >= PAGE_SIZE[0] and h >= PAGE_SIZE[1] else 11):
            raise ValueError("Unexpected number of visible journey elements")
    return boxes_by_id


def preview(target, layout, w, h, scale, hover=False, lang="zh_cn", startup=True):
    """Offline approximation. Use a local CJK font and stand-ins for game-owned icons."""
    loading = "drippy_loading_overlay" in layout
    assets = target / ASSETS
    guide = f"identifier = {JOURNEY}\n" in layout
    bg_file = "journey.png" if guide else ("loading.apng" if loading else "main.apng")
    props = {p["instance_identifier"]: p for p in elements(layout)}
    with Image.open(assets / bg_file) as bg:
        out = ImageOps.fit(bg.convert("RGBA"), (w*scale, h*scale), method=Image.Resampling.NEAREST)
    labels = {v: LABELS[k] for k, v in IDS.items()}
    styles = {IDS[k]: skin for k, *_, skin in ROWS}
    draw = ImageDraw.Draw(out)

    def text(x, y, value, color="#FFFFFF", anchor="mm", size=1.0):
        font = ImageFont.truetype("msyh.ttc", size=round(scale*9*size))
        draw.text((x+scale, y+scale), value, anchor=anchor, font=font, fill="#091827")
        draw.text((x, y), value, anchor=anchor, font=font, fill=color)

    def place(file, box):
        x,y,r,b = box
        with Image.open(assets/file) as im:
            img = im.convert("RGBA").resize((r-x,b-y), Image.Resampling.NEAREST)
            out.alpha_composite(img, (x,y))

    def glyph(key, cx, cy):
        # Illustrative only. The mod draws the actual toolbar icons.
        c = "#FFFFFF" if key == IDS["dungeonconfig"] else "#D5EFF4"
        def oval(rx, ry):
            draw.ellipse((cx-rx*scale, cy-ry*scale, cx+rx*scale, cy+ry*scale),
                         width=scale, outline=c)
        def line(*points):
            draw.line([(cx+x*scale, cy+y*scale) for x,y in points], c, scale)
        if key == IDS["language"]:
            oval(6,6)
            oval(3,6)
            for y in (-2,2):
                line((-5,y),(5,y))
        elif key == IDS["accessibility"]:
            draw.ellipse((cx-scale,cy-6*scale,cx+scale,cy-4*scale), fill=c)
            line((-5,-2),(0,-1),(5,-2))
            line((0,-1),(0,2))
            line((-3,6),(0,2),(3,6))
        else:
            oval(4,4)
            oval(2,2)
            for i in range(8):
                t = i*math.pi/4
                line(*[(round(r*math.cos(t)),round(r*math.sin(t))) for r in (4,6)])

    for k, rect in boxes(layout,w,h,startup).items():
        x,y,r,b = box = tuple(v*scale for v in rect)
        cx,cy = (x+r)//2,(y+b)//2
        if k in labels:
            state = "hover" if hover and k == IDS["singleplayer"] else "normal"
            place(styles.get(k, "square")+"_"+state+".png", box)
            if labels[k]:
                text(cx, cy, labels[k])
            else:
                glyph(k, cx, cy)
        elif k == "progress_bar":
            preview_native_bar(draw, w, h, scale, 0.73)
        elif k == "ctc-pack-version":
            text(cx, cy, f"CTC v{title_version(layout)}", PACK_COLOR)
        elif k == "ctc-version":
            text(cx, cy, VERSION, "#C2E2EC")
        elif props[k]["element_type"] == "image":
            place(props[k]["source"].removeprefix(LOCAL), box)
        else:
            fields = props[k]
            if "label" in fields:
                place(fields["backgroundnormal"].removeprefix(LOCAL), box)
            content = fields.get("label") or fields["source"].removeprefix("^^^%n%").removesuffix("%n%^^^")
            key = json.loads(content)["values"]["key"].removeprefix("ctc.menu.")
            text(cx, cy, journey.COPY[key][journey.LOCALES.index(lang)],
                 fields.get("base_color","#FFFFFF")[:7], size=float(fields.get("scale",1)))
    if not loading and not guide:
        text(w*scale-3*scale, (h-3)*scale, "Copyright Mojang AB", anchor="rb")
    return out.convert("RGB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="stage files and previews in outputs/menu-v4")
    mode.add_argument("--staged", action="store_true", help="check staged configuration instead of installed")
    mode.add_argument("--preview-title", action="store_true", help="check installed files and preview only the main menu")
    parser.add_argument("--stage", type=Path, default=STAGE, help="isolated candidate game directory")
    parser.add_argument("--brand", type=Path, default=outputs(ROOT)/"brand-v4", help="staged brand directory")
    args = parser.parse_args()
    check_bindings()
    staged = args.write or args.staged
    target = (args.stage if staged else GAME) / FM
    if args.write and any(target.resolve().is_relative_to(p.resolve()) for p in (GAME,ROOT/"pack")):
        parser.error("Stage outside the live game and pack")
    generated = files(args.brand if staged else target/ASSETS)
    layouts = (title_layout(), loading_layout(), journey_layout())
    for layout in layouts:
        for item in re.findall(r'\[source:local\]/config/fancymenu/([^"\s\]]+)', layout):
            if item not in generated:
                raise ValueError(f"Missing asset {item}")
        for size in SIZES:
            boxes(layout, *size)
            if LOADING in layout:
                boxes(layout, *size, startup=False)
            if f"identifier = {TITLE}\n" in layout:
                for gear in GEARS.values():
                    boxes(layout, *size, gears=(gear,))
    for rel, data in generated.items():
        dst = target/rel
        if args.write:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
        actual = dst.read_bytes()
        if rel.endswith((".txt",".json")):
            actual = actual.replace(b"\r\n", b"\n")
        if actual != data:
            raise ValueError(f"Configuration drift in {dst}")
    menu_lists.check(target.parent.parent)
    if args.write or args.preview_title:
        dest = args.stage if args.write else outputs(ROOT) / "pack-version"
        dest.mkdir(parents=True, exist_ok=True)
        names = ("title", "loading", "journey") if args.write else ("title",)
        for name, layout in zip(names, layouts):
            preview(target, layout, 800, 450, 2).save(dest/f"{name}-preview.png")
            preview(target, layout, 320, 240, 3, hover=args.write).save(dest/f"{name}-small.png")
        if args.write:
            preview(target, layouts[2], 320, 240, 3, lang="en_us").save(dest/"journey-en.png")
            preview(target, layouts[1], 800, 450, 2, startup=False).save(dest/"reload-preview.png")
    print(f"OK {len(generated)} files, {len(layouts)} layouts x {len(SIZES)} sizes, both loading phases, 2 list trims, JAR identifiers, {target}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, EOFError, SyntaxError) as exc:
        raise SystemExit(str(exc))
