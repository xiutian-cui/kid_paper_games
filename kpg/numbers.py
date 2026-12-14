"""Color-by-number: read each region's color from the color reference, map it to
the book's palette, and place numbers."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from . import fonts, i18n
from .lineart import disk

NUM_GRAY = (120, 120, 120)
W = np.array([0.3, 0.59, 0.11])


def nearest(rgb, allowed):
    rgb = np.array(rgb, float)
    if rgb.min() > 225 and rgb.max() - rgb.min() < 30:
        return None  # white: leave uncolored
    best, bd = None, 1e18
    for key in allowed:
        d = np.sum((np.array(i18n.RGB[key]) - rgb) ** 2 * W)
        if d < bd:
            best, bd = key, d
    return best


def aligned_reference(path, art):
    """Color reference cropped and scaled exactly like the line art."""
    ref = Image.open(path).convert("RGB").resize(art.src_size, Image.LANCZOS)
    ref = ref.crop(art.crop).resize((art.w, art.h), Image.LANCZOS)
    return np.array(ref)


def parse_fixes(fixes):
    """"x,y=color" with x,y as fractions (0-1) of the answer image; color may be "none"."""
    out = []
    for f in fixes:
        try:
            xy, name = f.split("=")
            fx, fy = (float(v) for v in xy.split(","))
        except ValueError:
            raise ValueError('bad fix %r, expected "x,y=color" like "0.42,0.31=red"' % f)
        name = name.strip()
        if name != "none" and name not in i18n.COLOR_KEYS:
            raise ValueError("bad fix color %r" % name)
        if not (0 <= fx <= 1 and 0 <= fy <= 1):
            raise ValueError("fix coordinates must be fractions between 0 and 1: %r" % f)
        out.append((fx, fy, name))
    return out


def assign(art, ref_path, allowed, fixes):
    ref = aligned_reference(ref_path, art)
    lab, n = art.lab, art.n
    colors = {}
    for i, sl in enumerate(ndi.find_objects(lab), start=1):
        m = lab[sl] == i
        core = ndi.binary_erosion(m, structure=disk(6))
        if core.sum() < 20:
            core = m
        px = ref[sl][core]
        q = (px // 16).astype(np.int32)  # mode of quantized colors is steadier than the median
        key = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
        colors[i] = nearest(px[key == np.bincount(key).argmax()].mean(axis=0), allowed)
    # Background stays white: regions touching the edge, and anything of the same color.
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = {colors[i] for i in border if colors[i]}
    for i in range(1, n + 1):
        if i in border or colors[i] in bg:
            colors[i] = None
    for fx, fy, name in parse_fixes(fixes):
        y, x = min(int(fy * art.h), art.h - 1), min(int(fx * art.w), art.w - 1)
        i = lab[y, x]
        if i:
            colors[i] = None if name == "none" else name
    return colors


def place(draw, art, colors, numbers, ox, oy):
    lab = art.lab
    for i, sl in enumerate(ndi.find_objects(lab), start=1):
        name = colors.get(i)
        if not name:
            continue
        m = np.pad(lab[sl] == i, 1)
        dt = ndi.distance_transform_edt(m)
        r = dt.max()
        if r < 11:
            continue  # too small to hold a number
        spots = [np.unravel_index(dt.argmax(), dt.shape)]
        for _ in range(min(int(m.sum() // 500000), 3)):  # very large regions get extra numbers
            yy, xx = np.ogrid[:m.shape[0], :m.shape[1]]
            for y, x in spots:
                dt = np.where((yy - y) ** 2 + (xx - x) ** 2 < (r * 4) ** 2, 0, dt)
            if dt.max() < 30:
                break
            spots.append(np.unravel_index(dt.argmax(), dt.shape))
        f = fonts.get(int(np.clip(r, 26, 64)))
        for y, x in spots:
            draw.text((ox + sl[1].start + x - 1, oy + sl[0].start + y - 1), str(numbers[name]),
                      fill=NUM_GRAY, font=f, anchor="mm")


def answer_image(art, colors, grid=False):
    ans = np.full((art.h, art.w, 3), 255, np.uint8)
    for i, c in colors.items():
        if c:
            ans[art.lab == i] = i18n.RGB[c]
    ans[art.lines] = 0
    im = Image.fromarray(ans)
    if grid:  # 0.1 grid so fixes can be read off as fractions
        d = ImageDraw.Draw(im)
        f = fonts.get(36)
        for k in range(1, 10):
            x, y = int(art.w * k / 10), int(art.h * k / 10)
            d.line((x, 0, x, art.h), fill=(0, 160, 255), width=2)
            d.line((0, y, art.w, y), fill=(0, 160, 255), width=2)
            d.text((x + 4, 4), "%.1f" % (k / 10.0), fill=(0, 120, 220), font=f)
            d.text((4, y + 4), "%.1f" % (k / 10.0), fill=(0, 120, 220), font=f)
    return im
