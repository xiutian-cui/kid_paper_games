"""Command line: python3 -m kpg <command> ...

  doctor [--language L] [--text T]     check Python packages and fonts
  layout BOOK                           check book.json, write layout_preview.png
  page BOOK ID [ID ...]                 build pages (all pages if no ID)
  book BOOK                             build every page and the final PDF(s)
  game GAME                            bundle a drawing game into game.html, see docs/game/
  play GAME [--port N]                 serve game.html on the home network for a tablet
"""
import argparse
import os
import re
import sys


def _need():
    missing = []
    for mod, pkg in (("numpy", "numpy"), ("scipy", "scipy"), ("PIL", "Pillow")):
        try:
            __import__(mod)
        except ImportError:
            missing.append(pkg)
    return missing


def cmd_doctor(a):
    ok = True
    print("python", sys.version.split()[0])
    if sys.version_info < (3, 8):
        print("ERROR: Python 3.8 or newer is required")
        ok = False
    missing = _need()
    if missing:
        print("MISSING packages: %s" % " ".join(missing))
        print("install with: python3 -m pip install -r requirements.txt")
        return 1
    import PIL
    print("Pillow", PIL.__version__)
    from . import fonts
    print("latin font:", fonts.LATIN if os.path.isfile(fonts.LATIN) else "MISSING")
    if a.text:
        print("font for text:", fonts.path_for(a.text) or "none")
        for msg in fonts.check_text(a.text):
            print("ERROR:", msg)
            ok = False
    else:
        cjk = fonts.cjk_path()
        print("chinese font:", cjk or "none found")
        if a.language in ("zh", "bilingual") and not cjk:
            print("ERROR: Chinese text needs a Chinese font. Put any Chinese .ttf/.otf/.ttc into fonts/.")
            ok = False
    print("OK" if ok else "NOT READY")
    return 0 if ok else 1


def cmd_layout(a):
    from . import layout
    book = layout.load(a.book)
    out = os.path.join(book.dir, "layout_preview.png")
    from . import fonts
    problems = fonts.check_text("".join(layout.printed_text(book)))
    if problems:
        for msg in problems:
            print("ERROR:", msg)
        return 1
    lay = layout.preview(book, out)
    shape, aspect = lay.image_shape()
    print("layout preview:", out)
    print("paper: %s  page: %dx%d px at 300 dpi" % (book.paper, lay.w, lay.h))
    print("artwork box: %dx%d px, aspect %.2f -> ask the image tool for a %s image" %
          (lay.art[2], lay.art[3], aspect, shape))
    if book.mode == "numbers":
        print("colors (use exactly these, plus white, in the color reference prompt):", ", ".join(book.colors))
    print("titles:", " | ".join(book.titles))
    print("pages:", len(book.pages))
    return 0


def build_page(book, p):
    """Build one page. Writes <id>_base.png (no title) and a preview with the first title."""
    from PIL import Image, ImageDraw
    from . import dots, layout, lineart, numbers
    if not p.get("line") or not os.path.isfile(p["line"]):
        raise SystemExit("page %s: line drawing not found: %s" % (p["id"], p.get("line")))
    lay = layout.Layout(book)
    bx, by, bw, bh = lay.art
    art = lineart.load(p["line"], bw, bh)
    ox, oy = bx + (bw - art.w) // 2, by + (bh - art.h) // 2
    page = Image.new("RGB", (lay.w, lay.h), "white")
    d = ImageDraw.Draw(page)
    if book.mode == "dots":
        puzzle = dots.build(art, p["dots"], p.get("mask"), p.get("path"))
        page.paste(lineart.render(puzzle.inner).convert("RGB"), (ox, oy))
        dots.draw_puzzle(d, puzzle, ox, oy)
    else:
        page.paste(lineart.render(art.lines).convert("RGB"), (ox, oy))
    pages_dir = os.path.join(book.dir, "pages")
    if not os.path.isdir(pages_dir):
        os.makedirs(pages_dir)
    base = os.path.join(pages_dir, p["id"])
    info = "regions %d" % art.n
    if book.mode == "numbers":
        if not p.get("color") or not os.path.isfile(p["color"]):
            raise SystemExit("page %s: color reference not found: %s" % (p["id"], p.get("color")))
        colors = numbers.assign(art, p["color"], book.colors, p["fixes"])
        used = [c for c in book.colors if c in set(colors.values())]
        nums = {c: k + 1 for k, c in enumerate(used)}
        numbers.place(d, art, colors, nums, ox, oy)
        lay.draw_footer(d, used, nums)
        numbers.answer_image(art, colors).save(base + "_answer.png")
        numbers.answer_image(art, colors, grid=True).save(base + "_answer_grid.png")
        counts = dict((c, sum(1 for v in colors.values() if v == c)) for c in used)
        info += ", numbered %d, colors %s" % (sum(counts.values()), counts)
    elif book.mode == "dots":
        lay.draw_footer(d)
        dots.answer_image(art, puzzle).save(base + "_answer.png")
        info = "dots %d (asked about %d)" % (len(puzzle.pts), p["dots"])
        problems = dots.check(puzzle, p["dots"])
    else:
        lay.draw_footer(d)
    page.save(base + "_base.png", dpi=(300, 300))
    preview = page.copy()
    lay.draw_title(ImageDraw.Draw(preview), book.titles[0])
    preview.save(base + ".png", dpi=(300, 300))
    print("page %s: %s.png (%s)" % (p["id"], base, info))
    if book.mode == "dots":
        print("check %s: %s" % (p["id"], "FAIL\n  - " + "\n  - ".join(problems) if problems else "PASS"))
    return base


def cmd_page(a):
    from . import layout
    book = layout.load(a.book)
    ids = set(a.ids)
    todo = [p for p in book.pages if not ids or p["id"] in ids]
    unknown = ids - set(p["id"] for p in book.pages)
    if unknown:
        raise SystemExit("unknown page ids: %s" % ", ".join(sorted(unknown)))
    for p in todo:
        build_page(book, p)
    return 0


def _pdf_info(title):
    from . import layout
    return {"title": title, "creator": layout.CREDIT, "producer": "kid_paper_games"}


def _slug(t):
    s = re.sub(r"[^\w]+", "_", t, flags=re.UNICODE).strip("_")
    return s[:40] or "book"


def cmd_book(a):
    from PIL import Image, ImageDraw
    from . import fonts, i18n, layout
    book = layout.load(a.book)
    if not book.pages:
        raise SystemExit("book.json has no pages")
    bases = [build_page(book, p) for p in book.pages]
    lay = layout.Layout(book)
    for t in book.titles:
        imgs = []
        for b in bases:
            im = Image.open(b + "_base.png").convert("RGB")
            lay.draw_title(ImageDraw.Draw(im), t)
            imgs.append(im)
        name = "book.pdf" if len(book.titles) == 1 else "book_%s.pdf" % _slug(t)
        out = os.path.join(book.dir, name)
        imgs[0].save(out, save_all=True, append_images=imgs[1:], resolution=300, **_pdf_info(t))
        print("book:", out, "(%d pages)" % len(imgs))
    if book.mode in ("numbers", "dots"):
        imgs = []
        for p, b in zip(book.pages, bases):
            page = Image.new("RGB", (lay.w, lay.h), "white")
            d = ImageDraw.Draw(page)
            label = "%s  %s" % (i18n.text("answer", book.language), p["id"])
            d.text((lay.w // 2, lay.title_y), label, fill=0, font=fonts.get(90, label), anchor="mm")
            ans = Image.open(b + "_answer.png")
            bx, by, bw, bh = lay.art
            page.paste(ans, (bx + (bw - ans.width) // 2, by + (bh - ans.height) // 2))
            lay.draw_credit(d)
            imgs.append(page)
        out = os.path.join(book.dir, "answers.pdf")
        imgs[0].save(out, save_all=True, append_images=imgs[1:], resolution=300,
                     **_pdf_info(i18n.text("answer", book.language)))
        print("answers:", out)
    return 0


def _safe_output():
    """Windows pipes default to a legacy code page that cannot print Chinese titles."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            if stream.isatty():
                stream.reconfigure(errors="replace")
            else:
                stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv=None):
    _safe_output()
    ap = argparse.ArgumentParser(prog="python3 -m kpg")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("doctor")
    p.add_argument("--language", default="en")
    p.add_argument("--text", help="sample text, to check that a font can draw it")
    p = sub.add_parser("layout")
    p.add_argument("book")
    p = sub.add_parser("page")
    p.add_argument("book")
    p.add_argument("ids", nargs="*")
    p = sub.add_parser("book")
    p.add_argument("book")
    p = sub.add_parser("game")
    p.add_argument("game", help="work/<id>/game.json")
    p = sub.add_parser("play")
    p.add_argument("game", help="work/<id>/game.json")
    p.add_argument("--port", type=int, default=8765)
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 2
    if a.cmd != "doctor" and _need():
        print("missing packages: %s. Run: python3 -m kpg doctor" % " ".join(_need()))
        return 1
    from . import fonts, layout
    try:
        if a.cmd == "game":
            from . import game
            return game.main(a)
        if a.cmd == "play":
            from . import play
            return play.main(a)
        return {"doctor": cmd_doctor, "layout": cmd_layout, "page": cmd_page, "book": cmd_book}[a.cmd](a)
    except (layout.BookError, fonts.FontError, ValueError) as e:
        print("ERROR:", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
