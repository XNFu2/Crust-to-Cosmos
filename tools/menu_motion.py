"""Build looping pixel-art backgrounds without moving any menu widgets.

python -B tools/menu_motion.py --write   # stage in outputs/brand-v4
python -B tools/menu_motion.py           # check installed assets
Use --out DIR with brand_art.py and this script to stage or audit a separate set.
"""
import argparse
from io import BytesIO
from pathlib import Path
from ctc_paths import outputs

import numpy as np
from PIL import Image, ImageChops, ImageDraw
from brand_art import landscape, shade_loading
from ctc_early_loading import native_bar_bounds

ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "minecraft/config/fancymenu/assets/ctc"
STAGE = outputs(ROOT) / "brand-v4"
SIZE = (640, 360)
STEP = 170
ICE = (161, 237, 255)
EMBER = (255, 137, 52)


def glint(frame, x, y, color, strength, size):
    """Screen-blended stepped halo around a light in the original pixel grid."""
    radius = size + 3
    spot = Image.new("RGB", (2 * radius + 1,) * 2)
    pixels = spot.load()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            r = max(abs(dx), abs(dy))
            intensity = .28 * max(0, 1 - (dx * dx + dy * dy) / (radius * radius)) ** 2
            if not dx or not dy:
                intensity += 1.2 * max(0, 1 - (r / (size + 1)) ** 2)
            if r == 1:
                intensity += .24
            pixels[dx + radius, dy + radius] = tuple(min(255, round(c * strength * intensity)) for c in color)
    box = x - radius, y - radius, x + radius + 1, y + radius + 1
    frame.paste(ImageChops.screen(frame.crop(box), spot), box)


def frames(base):
    # Separate short gestures with the untouched background. This also keeps
    # consecutive APNG delta rectangles small and the loop seam invisible.
    yield base.copy(), 320
    for v in (.28, .68, 1, .56, .17):
        im = base.copy()
        glint(im, 245, 28, ICE, v, 5)
        yield im, STEP
    yield base.copy(), 180
    for v in (.35, .9, 1, .62, .25):
        im = base.copy()
        glint(im, 511, 50, (255, 80, 29), v, 5)
        glint(im, 529, 83, EMBER, v * .68, 3)
        yield im, STEP
    yield base.copy(), 240
    # A glimmer follows the existing diagonal star trail, fading at its ends.
    for i, v in enumerate((.19, .53, .91, 1, .6, .23)):
        im = base.copy()
        x = 270 - 6 * i
        y = 80 - round((x - 238) * .49)
        d = ImageDraw.Draw(im)
        for j in range(12):
            px, py = x + j, 80 - round((x + j - 238) * .49)
            power = v * (1 - j / 12) ** 2
            d.point((px, py), tuple(min(255, round(c + k * power)) for c, k in zip(base.getpixel((px, py)), ICE)))
        glint(im, x, y, ICE, v, 2)
        yield im, 120
    yield base.copy(), 220
    for i, v in enumerate((.15, .4, .76, 1, .82, .53, .35, .12)):
        im = base.copy()
        glint(im, 340, 298, EMBER, v * .48, 9)
        for x, y, dx, dy, offset in ((325, 302, -1, 3, 0), (352, 301, 1, 2, 1), (331, 295, 1, 3, 2)):
            t = i - offset
            if t >= 0:
                glint(im, x + dx * t, round(y - dy * t + .15 * t * t), EMBER, v, 1)
        yield im, 150
    yield base.copy(), 280
    for v in (.25, .7, .92, .44, .12):
        im = base.copy()
        glint(im, 284, 82, ICE, v, 4)
        yield im, STEP


def check_contrast(apng):
    """Sample nearest cover-cropped pixels under the full white bar in GUI space."""
    sizes = [(320,240), (427,240), (480,270), (534,300), (640,360), (800,450),
             (854,480), (960,540), (1147,480), (1280,720), (1920,1080), (2560,1080)]
    samples = []
    for w, h in sizes:
        l, t, r, b = native_bar_bounds(w, h)
        scale = max(w/apng.width, h/apng.height)
        x = np.floor((np.arange(l,r)+.5-w/2)/scale+apng.width/2).astype(int)
        y = np.floor((np.arange(t,b)+.5-h/2)/scale+apng.height/2).astype(int)
        samples.append((y[:,None], x[None,:]))
    srgb = np.arange(256)/255
    linear = np.where(srgb <= .04045, srgb/12.92, ((srgb+.055)/1.055)**2.4)
    ratios = np.empty((apng.n_frames, len(samples)))
    for i in range(apng.n_frames):
        apng.seek(i)
        pixels = np.asarray(apng.convert("RGB"))
        for j, sample in enumerate(samples):
            luminance = linear[pixels[sample]] @ [.2126,.7152,.0722]
            ratios[i,j] = 1.05 / (.05 + luminance.max())
    i, j = np.unravel_index(ratios.argmin(), ratios.shape)
    print(f"White bar: {ratios.size} checks, minimum {ratios[i,j]:.4f}:1 at {sizes[j]} "
          f"frame {i} (zero-based), 800x450 minimum {ratios[:,sizes.index((800,450))].min():.4f}:1")
    if ratios.min() < 4.5:
        raise ValueError("Loading contrast below 4.5:1")


def render(base, loading=False):
    sequence = list(frames(base))
    images = [(shade_loading(frame) if loading else frame).convert("RGBA") for frame, _ in sequence]
    delays = [ms for _, ms in sequence]
    output = BytesIO()
    images[0].save(output, "PNG", save_all=True, append_images=images[1:], duration=delays,
                   loop=0, disposal=0, blend=0, optimize=True)
    return output.getvalue(), images, delays


def run(name, write, out=None):
    original = Image.open((out or LIVE) / (name + ".png")).convert("RGB")
    base = original.resize(SIZE, Image.Resampling.NEAREST)
    if ImageChops.difference(original, base.resize(original.size, Image.Resampling.NEAREST)).getbbox():
        raise ValueError(f"{name}: source is no longer aligned with the pixel grid")
    loading = name == "loading"
    # Reconstruct the unshaded layer so sparks and scenery receive the same pass.
    expected, images, delays = render(landscape()[1] if loading else base, loading)
    if images[0].convert("RGB").tobytes() != base.tobytes():
        raise ValueError(f"{name}: static PNG differs from frame zero, regenerate with brand_art.py")
    path = (out or (STAGE if write else LIVE)) / (name + ".apng")
    data = expected if write else path.read_bytes()
    with Image.open(BytesIO(data)) as apng:
        if apng.size != SIZE or apng.n_frames != len(images) or apng.info.get("loop") != 0:
            raise ValueError(f"{name}: incorrect frame count or loop")
        for i, ref in enumerate(images):
            apng.seek(i)
            if apng.tobytes() != ref.tobytes() or apng.info["duration"] != delays[i]:
                raise ValueError(f"{name}: frame {i} differs from the generator")
        if loading:
            check_contrast(apng)
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"{name}: {len(images)} frames, {sum(delays)} ms, {len(data)} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="read PNGs and write/check animations in this folder")
    parser.add_argument("--write", action="store_true", help="stage the two animations only")
    args = parser.parse_args()
    for name in ("main", "loading"):
        run(name, args.write, args.out)
