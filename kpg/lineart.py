"""Turn a generated line drawing into clean, print-ready outlines and regions."""
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

LINE_TARGET = 16   # final outline width in px at 300 dpi (about 1.35 mm)
GAP_CLOSE = 5      # radius used to close small gaps in the outlines
MIN_SPECK = 150    # white specks smaller than this (px) are filled black


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


class Art(object):
    """Outlines fitted into the art box, plus the crop/scale used, so a color
    reference of the same drawing can be aligned the same way."""
    pass


def load(path, box_w, box_h):
    im = Image.open(path).convert("L")
    arr = np.array(im)
    ys, xs = np.where(arr < 128)
    if len(xs) == 0:
        raise ValueError("%s has no dark lines" % path)
    x0, y0 = max(xs.min() - 10, 0), max(ys.min() - 10, 0)
    x1, y1 = min(xs.max() + 10, im.width), min(ys.max() + 10, im.height)
    crop = im.crop((x0, y0, x1, y1))
    s = min(box_w / float(crop.width), box_h / float(crop.height))
    big = crop.resize((int(round(crop.width * s)), int(round(crop.height * s))), Image.LANCZOS)
    lines = np.array(big) < 140

    dt = ndi.distance_transform_edt(lines)
    width = 2 * np.percentile(dt[dt > 0], 95)
    grow = max(0, int(round((LINE_TARGET - width) / 2)))
    if grow:
        lines = ndi.binary_dilation(lines, structure=disk(grow))
    lines = ndi.binary_closing(lines, structure=disk(GAP_CLOSE))

    lab, n = ndi.label(~lines)
    sizes = ndi.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
    lines = lines | np.isin(lab, np.where(sizes < MIN_SPECK)[0] + 1)
    lab, n = ndi.label(~lines)

    a = Art()
    a.lines, a.lab, a.n = lines, lab, n
    a.h, a.w = lines.shape
    a.src_size, a.crop, a.scale = im.size, (x0, y0, x1, y1), s
    return a


def render(lines):
    """Outlines as a grayscale image with slightly soft edges."""
    im = Image.fromarray(np.where(lines, 0, 255).astype(np.uint8))
    return im.filter(ImageFilter.GaussianBlur(1.0)).point(lambda v: 0 if v < 100 else (255 if v > 200 else v))
