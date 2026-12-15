"""Drawing games: turn a photo of a child's drawing into a small web game.

  python3 -m kpg game page GAME     flatten the photo, write page.png and page_grid.png
  python3 -m kpg game cut GAME      cut out the parts, write parts/, cuts.png, scene.png
  python3 -m kpg game build GAME    bundle everything into one game.html

GAME is work/<id>/game.json. See docs/game/.
"""
import base64
import io
import json
import os
import shutil
import subprocess

import numpy as np
import scipy.ndimage as nd
from PIL import Image, ImageDraw, ImageOps

from . import fonts

HERE = os.path.dirname(os.path.abspath(__file__))
LONG_SIDE = 1600          # page.png long side, in pixels; all coordinates use this page
ANIMS = ("swim", "walk", "hop", "sway", "float", "none")
HEADS = ("left", "right", "up", "down")


class GameError(ValueError):
    pass


def load(path):
    path = os.path.abspath(path)
    try:
        with open(path, encoding="utf-8") as f:
            g = json.load(f)
    except (OSError, ValueError) as e:
        raise GameError("cannot read %s: %s" % (path, e))
    g["_dir"] = os.path.dirname(path)
    g["_path"] = path
    for key in ("id", "photo"):
        if not g.get(key):
            raise GameError('game.json needs "%s"' % key)
    if g.get("language", "zh") not in ("zh", "en", "fr"):
        raise GameError('"language" must be zh, en or fr')
    ids = set()
    for p in g.get("parts", []):
        if not p.get("id") or p["id"] in ids:
            raise GameError("every part needs a unique id")
        ids.add(p["id"])
        if len(p.get("box", [])) != 4:
            raise GameError('part %s needs "box": [x0, y0, x1, y1] on page.png' % p["id"])
        if p.get("anim", "none") not in ANIMS:
            raise GameError("part %s: anim must be one of %s" % (p["id"], ", ".join(ANIMS)))
        if p.get("head", "right") not in HEADS:
            raise GameError("part %s: head must be one of %s" % (p["id"], ", ".join(HEADS)))
    return g


def _file(g, name):
    return os.path.join(g["_dir"], name)


# ---------------------------------------------------------------- page

def _homography(src, dst):
    a = []
    for (x, y), (u, v) in zip(src, dst):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    h = np.linalg.svd(np.array(a, float))[2][-1].reshape(3, 3)
    return h / h[2, 2]


def make_page(g):
    """Straighten the paper (if "corners" are given) and scale to LONG_SIDE."""
    photo = _file(g, g["photo"])
    if not os.path.isfile(photo):
        raise GameError("photo not found: %s" % photo)
    im = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
    corners = g.get("corners")
    if corners:
        if len(corners) != 4:
            raise GameError('"corners" must be 4 points on photo_view.png: top-left, top-right, bottom-right, bottom-left')
        k = im.width / _view_size(im)[0]
        c = np.array(corners, float) * k
        w = (np.hypot(*(c[1] - c[0])) + np.hypot(*(c[2] - c[3]))) / 2
        h = (np.hypot(*(c[3] - c[0])) + np.hypot(*(c[2] - c[1]))) / 2
        s = LONG_SIDE / max(w, h)
        W, H = int(round(w * s)), int(round(h * s))
        hm = _homography([(0, 0), (W, 0), (W, H), (0, H)], c)   # page -> photo
        coeffs = (hm / hm[2, 2]).flatten()[:8]
        page = im.transform((W, H), Image.PERSPECTIVE, tuple(coeffs), Image.BICUBIC)
    else:
        s = LONG_SIDE / max(im.size)
        page = im.resize((int(round(im.width * s)), int(round(im.height * s))), Image.LANCZOS)
    page.save(_file(g, "page.png"))
    _grid(page).save(_file(g, "page_grid.png"))
    return page


def _view_size(im):
    s = 1200 / max(im.size)
    return int(round(im.width * s)), int(round(im.height * s))


def photo_view(g):
    """A smaller copy of the photo with a grid, to read paper corners from."""
    im = ImageOps.exif_transpose(Image.open(_file(g, g["photo"]))).convert("RGB")
    v = im.resize(_view_size(im), Image.LANCZOS)
    _grid(v, 100).save(_file(g, "photo_view.png"))
    return v.size


def _grid(im, step=100):
    """Coordinate grid so a model can read positions off the picture."""
    out = im.convert("RGB").copy()
    d = ImageDraw.Draw(out, "RGBA")
    f = fonts.get(max(14, step // 5), "0123456789")
    for x in range(0, out.width, step):
        d.line([(x, 0), (x, out.height)], fill=(255, 0, 255, 110), width=1)
        d.text((x + 3, 3), str(x), fill=(200, 0, 200, 255), font=f)
    for y in range(0, out.height, step):
        d.line([(0, y), (out.width, y)], fill=(255, 0, 255, 110), width=1)
        d.text((3, y + 3), str(y), fill=(200, 0, 200, 255), font=f)
    return out


# ---------------------------------------------------------------- cut

def _clip_box(box, w, h, margin=0.0):
    x0, y0, x1, y1 = [float(v) for v in box]
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    mx, my = (x1 - x0) * margin, (y1 - y0) * margin
    return (int(max(0, x0 - mx)), int(max(0, y0 - my)), int(min(w, x1 + mx)), int(min(h, y1 + my)))


def _lab(rgb):
    """Rough CIE Lab, enough to compare crayon colors."""
    with np.errstate(all="ignore"):
        return _lab_(rgb)


def _lab_(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _kmeans(x, k, n=12):
    rng = np.random.default_rng(0)
    c = x[rng.choice(len(x), min(k, len(x)), replace=False)]
    for _ in range(n):
        lab = ((x[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.array([x[lab == i].mean(0) if (lab == i).any() else c[i] for i in range(len(c))])
    return c


def cut_part(page, part, others=()):
    """Mask of one part. The background is learned from the edge of its box, so the box
    should be a little larger than the part and the edge should touch only background.
    Where the edge runs through another part's box, it is not used."""
    a = np.asarray(page).astype(float)
    H, W = a.shape[:2]
    x0, y0, x1, y1 = _clip_box(part["box"], W, H)
    if x1 - x0 < 8 or y1 - y0 < 8:
        raise GameError("part %s: box is too small" % part["id"])
    crop = nd.gaussian_filter(a[y0:y1, x0:x1], (1.0, 1.0, 0))
    lab = _lab(crop)
    h, w = lab.shape[:2]
    ring = np.zeros((h, w), bool)
    b = max(2, min(h, w) // 40)
    ring[:b] = ring[-b:] = True
    ring[:, :b] = ring[:, -b:] = True
    sample = ring.copy()
    for o in others:
        ox0, oy0, ox1, oy1 = _clip_box(o, W, H)
        sample[max(0, oy0 - y0):max(0, oy1 - y0), max(0, ox0 - x0):max(0, ox1 - x0)] = False
    if sample.sum() < ring.sum() * 0.25:
        sample = ring
    for sx, sy in part.get("background", []):  # points that show the background for sure
        sx, sy = int(sx) - x0, int(sy) - y0
        if 0 <= sx < w and 0 <= sy < h:
            sample[max(0, sy - 3):sy + 4, max(0, sx - 3):sx + 4] = True
    px = lab[sample]
    bg = _kmeans(px, 5)
    near = ((px[:, None] - bg[None]) ** 2).sum(-1).argmin(1)
    share = np.bincount(near, minlength=len(bg)) / float(len(px))
    bg = bg[share >= 0.06]                    # a stray stroke on the edge is not background
    dist = np.sqrt(((lab[..., None, :] - bg[None, None]) ** 2).sum(-1)).min(-1)
    spread = np.percentile(dist[sample], 75)
    tol = float(part.get("tolerance", max(10.0, spread * 1.8)))
    like_bg = dist < tol
    for d in part.get("drop", []):            # boxes that are background for sure
        dx0, dy0, dx1, dy1 = _clip_box(d, W, H)
        like_bg[max(0, dy0 - y0):max(0, dy1 - y0), max(0, dx0 - x0):max(0, dx1 - x0)] = True
    seeds = like_bg & ring
    lab_bg, _ = nd.label(like_bg)
    outside = np.isin(lab_bg, np.unique(lab_bg[seeds])) & (lab_bg > 0)
    fg = ~outside
    fg = nd.binary_opening(fg, iterations=1)
    lab_fg, n = nd.label(fg)
    if n == 0:
        return np.zeros((H, W), bool), {"area": 0, "pieces": 0, "tol": tol}
    sizes = nd.sum(fg, lab_fg, range(1, n + 1))
    keep = set(np.flatnonzero(sizes >= sizes.max() * float(part.get("min_piece", 0.15))) + 1)
    for kx, ky in part.get("keep", []):       # points that belong to the part for sure
        kx, ky = int(kx) - x0, int(ky) - y0
        if 0 <= kx < w and 0 <= ky < h and lab_fg[ky, kx]:
            keep.add(lab_fg[ky, kx])
    m = np.isin(lab_fg, list(keep))
    m = nd.binary_closing(m, iterations=2)
    m = nd.binary_fill_holes(m)
    full = np.zeros((H, W), bool)
    full[y0:y1, x0:x1] = m
    edge = m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()
    return full, {"area": int(m.sum()), "pieces": len(keep), "tol": round(tol, 1),
                  "fill": round(float(m.mean()), 2), "touches_edge": bool(edge)}


def _moves(p):
    """A part leaves a hole in the background if it may move or is animated."""
    return bool(p.get("moves", True)) or p.get("anim", "none") != "none"


def _settle(page, masks, boxes):
    """Two parts cut where their boxes overlap can grab each other's pixels. Give each
    shared pixel to the part whose own colors it matches best, then keep the main piece."""
    lab = _lab(nd.gaussian_filter(np.asarray(page).astype(float), (1.0, 1.0, 0)))
    H, W = lab.shape[:2]
    inbox = []
    for b in boxes:
        m = np.zeros((H, W), bool)
        x0, y0, x1, y1 = _clip_box(b, W, H)
        m[y0:y1, x0:x1] = True
        inbox.append(m)
    n = len(masks)
    for i in range(n):
        for j in range(i + 1, n):
            both = masks[i] & masks[j]
            if not both.any():
                continue
            own = []
            for k, o in ((i, j), (j, i)):
                core = masks[k] & ~inbox[o]
                if core.sum() < 50:
                    core = masks[k] & ~masks[o]
                px = lab[core]
                own.append(_kmeans(px[:: max(1, len(px) // 20000)], 6) if len(px) else None)
            q = lab[both]
            d = [np.full(len(q), 1e9) if c is None else
                 np.sqrt(((q[:, None] - c[None]) ** 2).sum(-1)).min(1) for c in own]
            to_i = d[0] <= d[1]
            ys, xs = np.where(both)
            masks[j][ys[to_i], xs[to_i]] = False
            masks[i][ys[~to_i], xs[~to_i]] = False
    for k in range(n):
        lab_k, c = nd.label(nd.binary_opening(masks[k], iterations=1))
        if c:
            sizes = nd.sum(masks[k], lab_k, range(1, c + 1))
            masks[k] = nd.binary_fill_holes(np.isin(lab_k, np.flatnonzero(sizes >= sizes.max() * 0.15) + 1))
    return masks


def _rgba(page, mask):
    a = np.asarray(page).astype(float)
    inner = nd.binary_erosion(mask, iterations=1)
    if not inner.any():
        inner = mask
    idx = nd.distance_transform_edt(~inner, return_distances=False, return_indices=True)
    rgb = a[idx[0], idx[1]]                    # bleed color outward so edges carry no background
    alpha = np.clip(nd.gaussian_filter(mask.astype(float), 0.9) * 1.5 - 0.25, 0, 1) * 255
    ys, xs = np.where(mask)
    y0, y1 = max(ys.min() - 3, 0), min(ys.max() + 4, mask.shape[0])
    x0, x1 = max(xs.min() - 3, 0), min(xs.max() + 4, mask.shape[1])
    out = np.dstack([rgb, alpha])[y0:y1, x0:x1]
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"), "RGBA"), (int(x0), int(y0))


def _fill(page, holes, tile=40, tries=300):
    """Fill the places the moving parts leave with the drawing's own texture: tile by tile
    from the border inward, each tile copied from the spot that best continues what is
    already there. Source spots never overlap a part."""
    a = np.asarray(page).astype(float)
    out = a.copy()
    H, W = holes.shape
    filled = ~holes
    ii = np.pad(holes.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))

    def clean(y0, x0, y1, x1):
        return ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0] == 0

    depth = nd.distance_transform_edt(holes)
    tiles = []
    for y in range(0, H, tile):
        for x in range(0, W, tile):
            d = depth[y:y + tile, x:x + tile]
            if d.max() > 0:
                tiles.append((d[d > 0].min(), y, x))
    tiles.sort()
    rng = np.random.default_rng(1)
    pad = 8
    for _, y, x in tiles:
        y0, x0, y1, x1 = y, x, min(H, y + tile), min(W, x + tile)
        cy0, cx0, cy1, cx1 = max(0, y0 - pad), max(0, x0 - pad), min(H, y1 + pad), min(W, x1 + pad)
        need = ~filled[y0:y1, x0:x1]
        ctx = filled[cy0:cy1, cx0:cx1]
        py, px = np.where(ctx)
        hy, hx = cy1 - cy0, cx1 - cx0
        sy = rng.integers(0, H - hy + 1, tries)
        sx = rng.integers(0, W - hx + 1, tries)
        ok = np.array([clean(a_, b_, a_ + hy, b_ + hx) for a_, b_ in zip(sy, sx)])
        if not ok.any():
            continue
        sy, sx = sy[ok], sx[ok]
        if len(py):
            cur = out[cy0 + py, cx0 + px]
            cand = a[sy[:, None] + py[None], sx[:, None] + px[None]]
            cost = ((cand - cur[None]) ** 2).sum((1, 2))
            k = int(cost.argmin())
        else:
            k = 0
        oy, ox = sy[k] + (y0 - cy0), sx[k] + (x0 - cx0)
        blk = a[oy:oy + (y1 - y0), ox:ox + (x1 - x0)]
        reg = out[y0:y1, x0:x1]
        reg[need] = blk[need]
        filled[y0:y1, x0:x1] |= need
    seam = nd.binary_dilation(holes, iterations=2) & ~nd.binary_erosion(holes, iterations=2)
    soft = nd.gaussian_filter(out, (1.2, 1.2, 0))
    out[seam] = soft[seam]
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"))


def _checker(w, h, cell=16):
    yy, xx = np.mgrid[:h, :w]
    g = np.where(((yy // cell + xx // cell) % 2) == 0, 235, 200).astype("uint8")
    return Image.fromarray(np.dstack([g, g, g]))


def cut(g):
    page_path = _file(g, "page.png")
    if not os.path.isfile(page_path):
        raise GameError("run `python3 -m kpg game page` first")
    page = Image.open(page_path).convert("RGB")
    parts = g.get("parts", [])
    if not parts:
        raise GameError('game.json has no "parts"')
    out_dir = _file(g, "parts")
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    scene = {"page": list(page.size), "parts": []}
    background = page
    report = []
    sheet = []
    cuts = [cut_part(page, p, [q["box"] for q in parts if q is not p]) for p in parts]
    masks = _settle(page, [m for m, _ in cuts], [p["box"] for p in parts])
    for p, mask, (_, info) in zip(parts, masks, cuts):
        if not mask.any():
            report.append("%s: NOTHING FOUND - check the box" % p["id"])
            continue
        img, (x, y) = _rgba(page, mask)
        img.save(os.path.join(out_dir, p["id"] + ".png"))
        scene["parts"].append({"id": p["id"], "x": x, "y": y, "w": img.width, "h": img.height,
                               "anim": p.get("anim", "none"), "head": p.get("head", "right"),
                               "moves": _moves(p)})
        warn = []
        if info["touches_edge"]:
            warn.append("touches the box edge, may be cut off: make the box larger")
        if info["fill"] > 0.85:
            warn.append("fills almost the whole box: background may be included")
        if info["pieces"] > 3:
            warn.append("%d separate pieces" % info["pieces"])
        report.append("%s: %dx%d at (%d,%d), %d pieces, tolerance %s%s" % (
            p["id"], img.width, img.height, x, y, info["pieces"], info["tol"],
            ("  WARNING: " + "; ".join(warn)) if warn else ""))
        sheet.append((p["id"], img))
    holes = np.zeros(masks[0].shape, bool)
    for p, mask in zip(parts, masks):
        if _moves(p) and mask.any():
            holes |= nd.binary_dilation(mask, iterations=7)
    if holes.any():
        background = _fill(page, holes)
    background.save(_file(g, "background.png"))
    with open(_file(g, "scene.json"), "w", encoding="utf-8") as f:
        json.dump(scene, f, indent=1)
    _sheet(sheet).save(_file(g, "cuts.png"))
    prev = background.convert("RGBA")
    for sp in scene["parts"]:
        prev.alpha_composite(Image.open(os.path.join(out_dir, sp["id"] + ".png")), (sp["x"], sp["y"]))
    prev.convert("RGB").save(_file(g, "scene_check.png"))
    return report


def _sheet(items):
    if not items:
        return Image.new("RGB", (400, 100), "white")
    cell = 320
    cols = min(4, len(items))
    rows = (len(items) + cols - 1) // cols
    out = Image.new("RGB", (cols * (cell + 10) + 10, rows * (cell + 50) + 10), "white")
    d = ImageDraw.Draw(out)
    f = fonts.get(26, "".join(i for i, _ in items) or "a")
    for n, (pid, img) in enumerate(items):
        x, y = 10 + n % cols * (cell + 10), 10 + n // cols * (cell + 50)
        d.text((x, y), pid, fill=(0, 0, 0), font=f)
        bg = _checker(cell, cell)
        im = img.copy()
        im.thumbnail((cell - 10, cell - 10))
        bg.paste(im, ((cell - im.width) // 2, (cell - im.height) // 2), im)
        out.paste(bg, (x, y + 36))
    return out


# ---------------------------------------------------------------- build

def _data_url(path, fmt="WEBP"):
    im = Image.open(path)
    buf = io.BytesIO()
    if fmt == "WEBP":
        im.save(buf, "WEBP", quality=88, method=4)
        mime = "image/webp"
    else:
        im.save(buf, "PNG")
        mime = "image/png"
    return "data:%s;base64,%s" % (mime, base64.b64encode(buf.getvalue()).decode())


def build(g):
    scene_path = _file(g, "scene.json")
    if not os.path.isfile(scene_path):
        raise GameError("run `python3 -m kpg game cut` first")
    script = _file(g, g.get("script", "game.js"))
    if not os.path.isfile(script):
        raise GameError("game script not found: %s" % script)
    with open(scene_path, encoding="utf-8") as f:
        scene = json.load(f)
    images = {"background": _data_url(_file(g, "background.png"))}
    fixed = dict((p["id"], p["image"]) for p in g.get("parts", []) if p.get("image"))
    for sp in scene["parts"]:
        # "image": a repaired copy of the cut-out (transparent PNG), centred where the part was
        src = _file(g, fixed[sp["id"]]) if sp["id"] in fixed else os.path.join(_file(g, "parts"), sp["id"] + ".png")
        if not os.path.isfile(src):
            raise GameError("image not found: %s" % src)
        images[sp["id"]] = _data_url(src)
    for name in g.get("images", []):           # extra pictures, e.g. a second drawing
        images[os.path.splitext(os.path.basename(name))[0]] = _data_url(_file(g, name))
    with open(script, encoding="utf-8") as f:
        code = f.read()
    with open(os.path.join(HERE, "game_runtime.js"), encoding="utf-8") as f:
        runtime = f.read()
    with open(os.path.join(HERE, "game_shell.html"), encoding="utf-8") as f:
        shell = f.read()
    config = {"id": g["id"], "title": g.get("title", ""), "language": g.get("language", "zh"),
              "scene": scene, "images": images}
    warnings = []
    node = shutil.which("node")
    if node:
        for name, src in (("runtime", runtime), ("game script", code)):
            p = subprocess.run([node, "--check", "-"], input=src.encode("utf-8"),
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if p.returncode:
                raise GameError("%s has a syntax error:\n%s" % (name, p.stdout.decode("utf-8", "replace")))
    else:
        warnings.append("node not found: the game script was not syntax-checked")
    html = (shell.replace("/*TITLE*/", _html(g.get("title", "")))
                 .replace("/*LANG*/", g.get("language", "zh"))
                 .replace("/*CONFIG*/", json.dumps(config, ensure_ascii=False).replace("</", "<\\/"))
                 .replace("/*RUNTIME*/", runtime.replace("</script", "<\\/script"))
                 .replace("/*GAME*/", code.replace("</script", "<\\/script")))
    out = _file(g, "game.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return out, len(html), warnings


def _html(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------- command line

def main(a):
    g = load(a.game)
    if a.step == "page":
        size = photo_view(g)
        page = make_page(g)
        print("photo view (read paper corners here if the photo is tilted):", _file(g, "photo_view.png"), "%dx%d" % size)
        print("page:", _file(g, "page.png"), "%dx%d" % page.size)
        print("page with grid (read part boxes here):", _file(g, "page_grid.png"))
    elif a.step == "cut":
        for line in cut(g):
            print(line)
        print("cut-outs:", _file(g, "cuts.png"))
        print("scene with parts in place (should look like the drawing):", _file(g, "scene_check.png"))
        print("background with moving parts removed:", _file(g, "background.png"))
    elif a.step == "build":
        out, size, warnings = build(g)
        for w in warnings:
            print("WARNING:", w)
        print("game:", out, "(%d KB)" % (size // 1024))
    return 0
