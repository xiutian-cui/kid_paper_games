"""Build small books from a drawn test picture: python3 tests/smoke.py

Covers both modes, every page language and paper size, and the Chinese font lookup.
Needs a Chinese font on the machine. Writes only to a temporary folder.
"""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLES = {"zh": "圣诞快乐", "en": "Merry Christmas", "fr": "Joyeux Noël, Léa !",
          "bilingual": "Merry Christmas 圣诞快乐"}


def picture(path, colored):
    im = Image.new("RGB", (1024, 1280), "white")
    d = ImageDraw.Draw(im)
    for shape, box, fill in (("ellipse", (250, 120, 770, 560), "#dc2828"),
                             ("rectangle", (200, 640, 500, 1100), "#289646"),
                             ("rectangle", (560, 640, 860, 1100), "#0058f0")):
        getattr(d, shape)(box, fill=fill if colored else "white", outline="black", width=12)
    im.save(path)


def run(*args):
    p = subprocess.run([sys.executable, "-m", "kpg"] + list(args), cwd=REPO,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = p.stdout.decode("utf-8", "replace")
    print(out)
    if p.returncode:
        sys.exit("FAILED: kpg %s" % " ".join(args))
    return out


def game(tmp):
    """A drawing game from a made-up drawing: a tilted photo of a blue page with a red
    fish and a green leaf."""
    import numpy as np
    from PIL import Image, ImageDraw
    d = os.path.join(tmp, "game")
    os.makedirs(d)
    rng = np.random.default_rng(0)
    paper = np.full((800, 600, 3), (40, 70, 170), float) + rng.normal(0, 12, (800, 600, 3))
    page = Image.fromarray(np.clip(paper, 0, 255).astype("uint8"))
    dr = ImageDraw.Draw(page)
    dr.ellipse((100, 150, 330, 300), fill=(220, 80, 40), outline=(30, 20, 10), width=4)
    dr.polygon([(330, 225), (400, 170), (400, 280)], fill=(220, 80, 40))
    dr.ellipse((350, 520, 500, 640), fill=(80, 170, 60), outline=(30, 60, 20), width=4)
    photo = Image.new("RGB", (1000, 1000), (200, 190, 170))
    tilted = page.rotate(4, expand=True, fillcolor=(200, 190, 170))
    photo.paste(tilted, (150, 80))
    photo.save(os.path.join(d, "photo.jpg"), quality=92)
    c, s_ = np.cos(np.radians(4)), np.sin(np.radians(4))
    corners = []
    for x, y in ((0, 0), (600, 0), (600, 800), (0, 800)):       # where the paper corners went
        x, y = x - 300, y - 400
        corners.append([round((150 + tilted.width / 2.0 + x * c + y * s_) * 1.2),
                        round((80 + tilted.height / 2.0 - x * s_ + y * c) * 1.2)])   # photo_view is 1200 px
    g = {"id": "smoke", "photo": "photo.jpg", "title": "Test", "language": "en", "corners": corners}
    path = os.path.join(d, "game.json")

    def save():
        with open(path, "w", encoding="utf-8") as f:
            json.dump(g, f)
    save()
    run("game", "page", path)
    w, h = Image.open(os.path.join(d, "page.png")).size
    if abs(w / float(h) - 0.75) > 0.03:
        sys.exit("FAILED: page.png is %dx%d, expected 3:4" % (w, h))
    k = h / 800.0
    g["parts"] = [
        {"id": "fish", "box": [int(70 * k), int(120 * k), int(430 * k), int(330 * k)], "anim": "swim"},
        {"id": "leaf", "box": [int(320 * k), int(490 * k), int(530 * k), int(670 * k)], "anim": "float"},
    ]
    save()
    out = run("game", "cut", path)
    if "WARNING" in out:
        sys.exit("FAILED: cut warned:\n" + out)
    fish = np.asarray(Image.open(os.path.join(d, "parts", "fish.png")))[..., 3] > 128
    want = (230 * 150 * 3.1416 / 4 + 70 * 110 / 2) * k * k
    if not 0.8 < fish.sum() / want < 1.25:
        sys.exit("FAILED: fish cut-out has %d px, expected about %d" % (fish.sum(), want))
    bg = np.asarray(Image.open(os.path.join(d, "background.png"))).astype(int)
    hole = bg[int(225 * k) - 20:int(225 * k) + 20, int(215 * k) - 20:int(215 * k) + 20]
    if hole[..., 0].mean() > 120:
        sys.exit("FAILED: the fish is still in background.png")
    with open(os.path.join(d, "game.js"), "w") as f:
        f.write('const f = G.part("fish");\nG.start(async () => { await f.moveTo(100, 100); });\n')
    run("game", "build", path)
    html = open(os.path.join(d, "game.html"), encoding="utf-8").read()
    for needle in ("data:image/webp;base64,", 'G.part("fish")', '"language": "en"'):
        if needle not in html:
            sys.exit("FAILED: game.html lacks %s" % needle)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    run("doctor", "--language", "zh")
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ("free", "numbers"):
            for lang in sorted(TITLES):
                for paper in ("letter", "a4"):
                    d = os.path.join(tmp, "%s-%s-%s" % (mode, lang, paper))
                    os.makedirs(os.path.join(d, "raw"))
                    picture(os.path.join(d, "raw", "line.png"), False)
                    picture(os.path.join(d, "raw", "color.png"), True)
                    page = {"id": "p01", "scene": "test", "line": "raw/line.png", "fixes": []}
                    if mode == "numbers":
                        page["color"] = "raw/color.png"
                    book = {"mode": mode, "language": lang, "paper": paper, "age": 5,
                            "theme": "test", "titles": [TITLES[lang]], "pages": [page]}
                    path = os.path.join(d, "book.json")
                    with open(path, "w", encoding="utf-8") as f:
                        json.dump(book, f, ensure_ascii=False)
                    run("layout", path)
                    out = run("book", path)
                    if not os.path.isfile(os.path.join(d, "book.pdf")):
                        sys.exit("FAILED: no book.pdf for %s" % d)
                    if mode == "numbers" and "{'red': 1, 'green': 1, 'blue': 1}" not in out:
                        sys.exit("FAILED: wrong colors or areas in %s" % d)
        game(tmp)
    print("ALL OK")


if __name__ == "__main__":
    main()
