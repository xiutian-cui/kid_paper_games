"""Color-by-number: read each region's color from the color reference, map it to
the book's palette, and place numbers."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from . import fonts, i18n
from .lineart import disk

NUM_GRAY = (120, 120, 120)


def _lab(rgb):
    """sRGB (0-255) to CIE Lab, where distance is close to how different colors look."""
    c = np.array(rgb, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = np.dot([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]], c)
    xyz = xyz / [0.9505, 1.0, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116.0)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def _distance(a, b):
    """Color difference that cares most about hue, then saturation, then lightness.

    Image models paint "blue" anywhere from sky to royal blue; the name has to survive that.
    """
    ca, cb = np.hypot(a[1], a[2]), np.hypot(b[1], b[2])
    hue2 = max((a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2 - (ca - cb) ** 2, 0)
    return 2 * hue2 + 0.5 * (ca - cb) ** 2 + 0.5 * (a[0] - b[0]) ** 2


# Image models often paint "light blue" as a strong blue, which sits next to purple.
_ALSO = {"blue": [(0, 110, 250), (20, 60, 200)]}


def nearest(rgb, allowed):
    rgb = np.array(rgb, float)
    if rgb.min() > 225 and rgb.max() - rgb.min() < 30:
        return None  # white: leave uncolored
    lab = _lab(rgb)
    best, bd = None, 1e18
    for key in allowed:
        d = min(_distance(lab, _lab(c)) for c in [i18n.RGB[key]] + _ALSO.get(key, []))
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
        if not i or (i in border and name != "none"):
            print("WARNING: fix %.2f,%.2f=%s points at %s and was ignored; pick a spot inside the area"
                  % (fx, fy, name, "the background" if i else "a line"))
            continue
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
