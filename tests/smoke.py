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


def dots_picture(line_path, mask_path):
    """An angular house (the subject, with a door and a window inside) and a separate star."""
    house = [(250, 1150), (250, 600), (512, 300), (774, 600), (774, 1150)]
    for path, mask in ((line_path, False), (mask_path, True)):
        im = Image.new("RGB", (1024, 1280), "white")
        d = ImageDraw.Draw(im)
        if mask:
            d.polygon(house, fill="black")
        else:
            d.polygon(house, outline="black", width=12)
            d.rectangle((430, 900, 594, 1150), outline="black", width=12)
            d.rectangle((330, 680, 450, 800), outline="black", width=12)
            d.polygon([(880, 150), (910, 240), (1000, 240), (930, 290), (955, 380), (880, 325),
                       (805, 380), (830, 290), (760, 240), (850, 240)], outline="black", width=10)
        im.save(path)


def dots(tmp):
    """Dot-to-dot: the five corners become dots, the door and the star stay lines."""
    for lang in sorted(TITLES):
        d = os.path.join(tmp, "dots-%s" % lang)
        os.makedirs(os.path.join(d, "raw"))
        dots_picture(os.path.join(d, "raw", "line.png"), os.path.join(d, "raw", "mask.png"))
        book = {"mode": "dots", "language": lang, "paper": "a4", "dots": 5, "titles": [TITLES[lang]],
                "pages": [{"id": "p01", "line": "raw/line.png", "mask": "raw/mask.png"},
                          {"id": "p02", "line": "raw/line.png"}]}
        path = os.path.join(d, "book.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(book, f, ensure_ascii=False)
        out = run("book", path)
        if out.count("dots 5 (asked about 5)") != 2 or out.count("PASS") != 2:
            sys.exit("FAILED: dot-to-dot house in %s" % d)
        for name in ("book.pdf", "answers.pdf"):
            if not os.path.isfile(os.path.join(d, name)):
                sys.exit("FAILED: no %s for %s" % (name, d))


def game(tmp):
    """Bundle a tiny drawing game: assets in, one offline game.html out."""
    from PIL import Image
    d = os.path.join(tmp, "game")
    os.makedirs(os.path.join(d, "assets", "letters"))
    Image.new("RGBA", (3000, 400), (40, 70, 170, 255)).save(os.path.join(d, "assets", "paper.png"))
    Image.new("RGBA", (80, 120), (200, 60, 40, 128)).save(os.path.join(d, "assets", "letters", "a.png"))
    with open(os.path.join(d, "game.js"), "w") as f:
        f.write('KPG.start(() => KPG.record("test", true, {item: "</script>"}));\n')
    path = os.path.join(d, "game.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"id": "smoke", "title": "Test & <play>", "language": "fr"}, f)
    out = run("game", path)
    if "2 assets" not in out:
        sys.exit("FAILED: game assets:\n" + out)
    html = open(os.path.join(d, "game.html"), encoding="utf-8").read()
    if "Phaser" in html:
        sys.exit("FAILED: Phaser bundled without being asked for")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"id": "smoke", "title": "Test", "language": "en", "engine": "phaser"}, f)
    run("game", path)
    if "Phaser" not in open(os.path.join(d, "game.html"), encoding="utf-8").read():
        sys.exit("FAILED: Phaser not bundled")
    for needle in ('"letters/a.png": "data:image/png;base64,', '"paper.png": "data:image/webp;base64,',
                   "Test &amp; &lt;play&gt;", '<html lang="fr">', 'item: "<\\/script>"'):
        if needle not in html:
            sys.exit("FAILED: game.html lacks %s" % needle)


def qr_code():
    """QR codes have the right size and the fixed patterns where scanners look for them."""
    sys.path.insert(0, REPO)
    from kpg import qr
    for text, size in (("HELLO", 21), ("http://192.168.1.23:8765/", 25), ("x" * 100, 41)):
        m = qr.matrix(text)
        if len(m) != size or not all(len(r) == size for r in m):
            sys.exit("FAILED: QR for %d chars is %d wide, expected %d" % (len(text), len(m), size))
        for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):
            if not (m[cy][cx] and not m[cy - 2][cx] and m[cy - 3][cx]):
                sys.exit("FAILED: QR finder pattern missing")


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
        dots(tmp)
        game(tmp)
        qr_code()
    print("ALL OK")


if __name__ == "__main__":
    main()
