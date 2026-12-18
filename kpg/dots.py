"""Dot-to-dot: replace the outer outline of a line drawing with numbered dots.

The silhouette's outline is traced, simplified to about the requested number of
points (sharp corners survive the simplification), and every point gets a dot and a
number placed where it does not cover another number, a dot, the line to be drawn
or the inner details. Inner details such as eyes and mouth stay as lines.
"""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from . import fonts
from .lineart import LINE_TARGET, disk

DOT_R = 11         # dot radius in px at 300 dpi
NUM_SIZE = 40      # number font size in px
MIN_GAP = 55       # dots closer than this are merged (px)
TOLERANCE = 10     # the dot count may be off by this much

# Clockwise neighbours (dy, dx) for contour tracing, y pointing down.
_DIRS = [(0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1)]


class Dots(object):
    pass


def silhouette(art):
    """The largest shape not reached from the page edge, filled solid. Other separate
    shapes (snowflakes, stars around the subject) stay lines and get no dots."""
    lab = art.lab
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    sil = ndi.binary_fill_holes(~np.isin(lab, list(border)))
    parts, n = ndi.label(sil)
    if n > 1:
        sizes = ndi.sum(sil, parts, index=np.arange(1, n + 1))
        sil = parts == int(np.argmax(sizes)) + 1
    return sil


def trace(mask):
    """Outer boundary of a solid shape, clockwise, as an (n, 2) array of (y, x)."""
    m = np.pad(mask, 1)
    ys, xs = np.nonzero(m)
    k = np.lexsort((xs, ys))[0]
    start = (ys[k], xs[k])
    p, back = start, 0  # we came from the west
    out = [start]
    for _ in range(4 * m.size):
        for j in range(8):
            d = (back + j) % 8
            q = (p[0] + _DIRS[d][0], p[1] + _DIRS[d][1])
            if m[q]:
                prev = (back + j - 1) % 8
                bp = (p[0] + _DIRS[prev][0], p[1] + _DIRS[prev][1])
                p = q
                back = _DIRS.index((bp[0] - p[0], bp[1] - p[1]))
                break
        else:
            break  # a single pixel
        if p == start:
            break
        out.append(p)
    return np.array(out, float) - 1


def _dp(pts, eps):
    """Douglas-Peucker on an open polyline; returns kept indices."""
    keep = [0, len(pts) - 1]
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        seg = pts[b] - pts[a]
        L = math.hypot(seg[0], seg[1])
        rel = pts[a + 1:b] - pts[a]
        if L == 0:
            d = np.hypot(rel[:, 0], rel[:, 1])
        else:
            d = np.abs(rel[:, 0] * seg[1] - rel[:, 1] * seg[0]) / L
        i = int(np.argmax(d))
        if d[i] > eps:
            m = a + 1 + i
            keep.append(m)
            stack += [(a, m), (m, b)]
    return sorted(set(keep))


def simplify(contour, eps):
    """Closed-curve Douglas-Peucker, split at the start and the point farthest from it."""
    far = int(np.argmax(np.hypot(*(contour - contour[0]).T)))
    a = _dp(contour[:far + 1], eps)
    b = _dp(np.vstack([contour[far:], contour[:1]]), eps)
    idx = a + [far + i for i in b[1:-1]]
    return contour[sorted(set(idx))]


def _turn(pts, i):
    """How sharply the outline turns at point i (0 straight, pi reversal)."""
    a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
    u, v = b - a, c - b
    return abs(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]))


def _merge_close(pts):
    pts = list(pts)
    while len(pts) > 3:
        d = [math.hypot(*(pts[(i + 1) % len(pts)] - pts[i])) for i in range(len(pts))]
        i = int(np.argmin(d))
        if d[i] >= MIN_GAP:
            break
        j = (i + 1) % len(pts)
        arr = np.array(pts)
        pts.pop(i if _turn(arr, i) < _turn(arr, j) else j)  # keep the sharper corner
    return np.array(pts)


def _fill_to(pts, contour, n):
    """Add points on the longest stretches of outline until there are n."""
    # Map points back to contour positions so new ones lie on the real outline.
    idx = sorted(int(np.argmin(np.hypot(*(contour - p).T))) for p in pts)
    while len(idx) < n:
        gaps = [(idx[(k + 1) % len(idx)] - idx[k]) % len(contour) for k in range(len(idx))]
        k = int(np.argmax(gaps))
        if gaps[k] < 2 * MIN_GAP:
            break
        idx.insert(k + 1, (idx[k] + gaps[k] // 2) % len(contour))
        idx = sorted(idx)
    return contour[idx]


def choose_points(contour, n):
    lo, hi = 0.5, 400.0
    best = None
    for _ in range(40):
        eps = (lo + hi) / 2
        pts = _merge_close(simplify(contour, eps))
        if best is None or abs(len(pts) - n) < abs(len(best) - n):
            best = pts
        if len(pts) > n:
            lo = eps
        else:
            hi = eps
        if len(pts) == n:
            break
    if len(best) < n - TOLERANCE // 2:
        best = _fill_to(best, contour, n)
    # Start at the top, going clockwise (the trace already runs clockwise).
    s = int(np.argmin(best[:, 0] * 10000 + best[:, 1]))
    return np.roll(best, -s, axis=0)


def _rect_free(occ, box):
    x0, y0, x1, y1 = box
    h, w = occ.shape
    if x0 < 0 or y0 < 0 or x1 >= w or y1 >= h:
        return False
    return not occ[y0:y1, x0:x1].any()


def loop_links(n):
    return [(i, (i + 1) % n) for i in range(n)]


def place_numbers(pts, links, sil, inner, font):
    """Pick a spot for each number next to its dot. Returns [(x, y)] and the miss count."""
    h, w = sil.shape
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    for i, j in links:  # the lines the child will draw
        a, b = pts[i], pts[j]
        d.line((a[1], a[0], b[1], b[0]), fill=255, width=12)
    for y, x in pts:
        d.ellipse((x - DOT_R - 6, y - DOT_R - 6, x + DOT_R + 6, y + DOT_R + 6), fill=255)
    occ = (np.array(im) > 0) | ndi.binary_dilation(inner, iterations=6)
    out, misses = [], 0
    dist_in = ndi.distance_transform_edt(sil)
    for i, (y, x) in enumerate(pts):
        label = str(i + 1)
        tw = int(d.textlength(label, font=font)) + 8
        th = NUM_SIZE + 4
        best, bscore = None, None
        for r in (36, 50, 66, 84):
            for k in range(16):
                ang = 2 * math.pi * k / 16
                cx, cy = x + r * math.cos(ang), y + r * math.sin(ang)
                box = (int(cx - tw / 2), int(cy - th / 2), int(cx + tw / 2), int(cy + th / 2))
                free = _rect_free(occ, box)
                yy, xx = min(max(int(cy), 0), h - 1), min(max(int(cx), 0), w - 1)
                inside = dist_in[yy, xx] > 0
                score = (0 if free else 1000) + (30 if inside else 0) + r
                if bscore is None or score < bscore:
                    best, bscore = (cx, cy, box), score
            if bscore is not None and bscore < 1000 and r >= 50:
                break
        cx, cy, box = best
        if bscore >= 1000:
            misses += 1
        x0, y0, x1, y1 = box
        occ[max(y0, 0):max(y1, 0), max(x0, 0):max(x1, 0)] = True
        out.append((cx, cy))
    return out, misses


def _stroke_width(lines):
    """Typical outline width: in a stroke of width w, edge distances spread evenly up to w/2."""
    return 4 * np.median(ndi.distance_transform_edt(lines)[lines])


def from_mask(art, path, width):
    """The subject as a solid shape, chosen by a silhouette mask (subject black).

    The mask is redrawn by an image model and never lines up exactly, so it only
    votes: every white area of the line drawing that lies mostly inside the mask
    belongs to the subject, and the shape is grown from those areas over their
    outline. The dots then follow the drawing's own lines, not the mask's edge.
    """
    from .numbers import aligned_reference
    m = aligned_reference(path, art).mean(axis=2) < 128
    lab, n = art.lab, art.n
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    idx = np.arange(1, n + 1)
    inside = ndi.mean(m, lab, index=idx)
    keep = [i for i, f in zip(idx, inside) if f > 0.5 and i not in border]
    if not keep:
        raise ValueError("the mask %s covers no area of the drawing" % path)
    sil = ndi.distance_transform_edt(~np.isin(lab, keep)) <= width * 1.1
    sil = ndi.binary_fill_holes(sil)
    parts, k = ndi.label(sil)
    if k > 1:
        sizes = ndi.sum(sil, parts, index=np.arange(1, k + 1))
        sil = parts == int(np.argmax(sizes)) + 1
    return sil, m


def from_path(art, path, width, count):
    """Dots from a "connect line" image: the drawing with only the lines to connect."""
    from . import dotpath
    from .numbers import aligned_reference
    p = aligned_reference(path, art).mean(axis=2) < 128
    if not p.any():
        raise ValueError("the connect-line image %s has no lines" % path)
    p = ndi.binary_closing(p, structure=disk(3))
    sk = dotpath.thin(p)
    nodes, edges = dotpath.graph(sk)
    edges = dotpath.prune(nodes, edges, 2 * width)
    ws = dotpath.walks(nodes, edges)
    chosen = dotpath.choose(ws, count, MIN_GAP, TOLERANCE)
    # The image model redraws the lines; put each dot back on the drawing's own line.
    half = dotpath.thin(art.lines[::2, ::2])
    dist, (iy, ix) = ndi.distance_transform_edt(~half, return_indices=True)
    pts, links, starts = [], [], []
    for wp, closed in chosen:
        base = len(pts)
        starts.append(base)
        for y, x in wp:
            yy, xx = int(round(y)) // 2, int(round(x)) // 2
            if dist[yy, xx] < 0.75 * width:
                y, x = 2 * iy[yy, xx], 2 * ix[yy, xx]
            pts.append((float(y), float(x)))
        k = len(wp)
        links += [(base + i, base + i + 1) for i in range(k - 1)]
        if closed and k > 2:
            links.append((base + k - 1, base))
    pts = np.array(pts)
    near = ndi.distance_transform_edt(~sk) <= width
    erase = art.lines & near
    sil = ndi.binary_fill_holes(near)
    trail = np.vstack([w[0] for w in ws])
    return pts, links, starts, erase, sil, trail


def build(art, count, mask=None, path=None):
    """Work out dots, numbers and inner lines for a fitted line drawing.

    With a connect-line image (path), its lines become the dots. Otherwise the outline
    of the subject does: chosen by the mask, or the largest separate shape.
    """
    width = _stroke_width(art.lines)
    m = None
    starts = [0]
    if path:
        pts, links, starts, erase, sil, contour = from_path(art, path, width, count)
    else:
        if mask:
            sil, m = from_mask(art, mask, width)
        else:
            sil = silhouette(art)
        # Dots sit on the middle of the outline stroke, not its outer edge.
        core = ndi.distance_transform_edt(sil) > max(1, int(width / 2))
        contour = trace(core if core.any() else sil)
        pts = choose_points(contour, count)
        links = loop_links(len(pts))
        erase = sil & (ndi.distance_transform_edt(sil) <= width * 1.15)
    inner = art.lines & ~erase
    inner = ndi.binary_opening(inner, structure=disk(3))
    # Corners of the erased outline leave small wedges behind; drop those, keep real
    # details even when they touch the outline (a chin line, an inner ear).
    lab, n = ndi.label(inner)
    if n:
        touch = ndi.binary_dilation(erase, iterations=3)
        sizes = ndi.sum(inner, lab, index=np.arange(1, n + 1))
        hits = ndi.maximum(touch, lab, index=np.arange(1, n + 1))
        drop = [k + 1 for k in range(n) if hits[k] and sizes[k] < 4 * width * width]
        inner &= ~np.isin(lab, drop)
    # Erasing the outline also cuts lines that ran into it (snow under the hooves, a
    # gift touching a leg) and leaves short stubs. Drop small pieces cut from a much
    # larger line; small details that were drawn on their own (pupils) stay.
    orig, _ = ndi.label(art.lines)
    lab, n = ndi.label(inner)
    if n:
        idx = np.arange(1, n + 1)
        sizes = ndi.sum(inner, lab, index=idx)
        src = ndi.maximum(orig, lab, index=idx).astype(int)
        src_sizes = np.bincount(orig.ravel())
        drop = [i for i, sz, o in zip(idx, sizes, src)
                if sz < 3 * width * width and src_sizes[o] > 10 * sz]
        inner &= ~np.isin(lab, drop)
    font = fonts.get(NUM_SIZE)
    spots, misses = place_numbers(pts, links, sil, inner, font)
    r = Dots()
    r.pts, r.links, r.starts, r.spots, r.inner, r.font, r.misses = pts, links, starts, spots, inner, font, misses
    r.measures = measure(art, sil, m, contour, pts, links)
    return r


def _deviation(contour, pts, links):
    """How far, on average, the outline strays from the straight lines between the dots (px)."""
    worst = np.zeros(len(contour))
    worst[:] = np.inf
    for a, b in ((pts[i], pts[j]) for i, j in links):
        ab = b - a
        L2 = max(float(ab.dot(ab)), 1e-9)
        t = np.clip(((contour - a) * ab).sum(axis=1) / L2, 0, 1)
        d = np.hypot(*(contour - (a + t[:, None] * ab)).T)
        worst = np.minimum(worst, d)
    return float(worst.mean())


# Limits for check(), as fractions of the drawing's size. Measured on test pages:
# good pages have deviation 0.004-0.007 and gaps of 0.028 or more.
MAX_DEVIATION = 0.009   # above: too few dots for this outline (30 dots on a reindeer: 0.012)
DECO_GAP = 0.02         # decorations closer than this may be read as part of the outline
MIN_MASK_OVERLAP = 0.9  # below: the mask was redrawn and does not line up


def check(dots, asked):
    """Problems a new image would fix; empty if the page is fine."""
    out = []
    m = dots.measures
    if abs(len(dots.pts) - asked) > TOLERANCE:
        out.append("got %d dots for about %d: the outline has too few corners; ask for a "
                   "simpler or more angular outline" % (len(dots.pts), asked))
    if m["deviation"] > MAX_DEVIATION:
        out.append("connecting the dots strays from the outline (%.3f): the outline has too many "
                   "corners or curves for %d dots; ask for a simpler outline" % (m["deviation"], asked))
    if m["gap"] and m["gap"][0] < DECO_GAP:
        g = m["gap"]
        out.append("a decoration at %.2f,%.2f %s the subject; ask for more white space around it"
                   % (g[1], g[2], "touches" if g[0] < 0.002 else "is too close to"))
    if m.get("mask_overlap") is not None and m["mask_overlap"] < MIN_MASK_OVERLAP:
        out.append("the mask does not line up with the drawing (%.2f); make the mask again"
                   % m["mask_overlap"])
    if len(dots.starts) > 1:
        out.append("the lines to connect cannot be drawn in one go (%d pieces): ask for a "
                   "connect-line image where they all join up" % len(dots.starts))
    if dots.misses:
        out.append("%d numbers found no free spot; ask for more space around thin parts" % dots.misses)
    return out


def measure(art, sil, mask, contour, pts, links):
    """Numbers the checks look at, in fractions of the drawing's size."""
    size = float(max(art.w, art.h))
    out = {"deviation": _deviation(contour, pts, links) / size}
    # Closest decoration: real line pieces outside the subject. Short stubs of the
    # erased outline do not count; a decoration touching the subject gives gap 0.
    width = _stroke_width(art.lines)
    deco = art.lines & ~sil
    lab, n = ndi.label(deco)
    gap = None
    if n:
        sizes = ndi.sum(deco, lab, index=np.arange(1, n + 1))
        real = np.isin(lab, [k + 1 for k in range(n) if sizes[k] >= 3 * width * width])
        if real.any():
            dist = ndi.distance_transform_edt(~sil)
            ys, xs = np.nonzero(real)
            k = int(np.argmin(dist[ys, xs]))
            gap = (float(dist[ys[k], xs[k]]) / size, xs[k] / float(art.w), ys[k] / float(art.h))
    out["gap"] = gap
    if mask is not None:
        out["mask_overlap"] = float((mask & sil).sum()) / max(float((mask | sil).sum()), 1.0)
    return out


def draw_puzzle(draw, dots, ox, oy):
    for (y, x), (cx, cy), i in zip(dots.pts, dots.spots, range(len(dots.pts))):
        draw.ellipse((ox + x - DOT_R, oy + y - DOT_R, ox + x + DOT_R, oy + y + DOT_R), fill=0)
        draw.text((ox + cx, oy + cy), str(i + 1), fill=0, font=dots.font, anchor="mm")


def answer_image(art, dots):
    from .lineart import render
    im = render(dots.inner).convert("RGB")
    d = ImageDraw.Draw(im)
    p = [(x, y) for y, x in dots.pts]
    for i, j in dots.links:
        d.line((p[i], p[j]), fill=(0, 0, 0), width=LINE_TARGET)
    for x, y in p:
        d.ellipse((x - DOT_R, y - DOT_R, x + DOT_R, y + DOT_R), fill=(220, 40, 40))
    return im
