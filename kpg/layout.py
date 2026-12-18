"""The book file (book.json) and the shared page layout every page follows.

The agent writes book.json first (the layout template); all page geometry is
derived from it here, so every page of a book looks the same.
"""
import json
import os

from PIL import ImageDraw

from . import fonts, i18n

DPI = 300
PAPERS = {"letter": (8.5, 11.0), "a4": (8.27, 11.69)}
MARGIN = 110
TITLE_BAND = 200
MAX_COLORS = 9  # legend is at most 3 rows x 3 columns
MIN_COLORS = 6  # fewer makes flat, boring pages
CREDIT = "Made with kid_paper_games \u00b7 github.com/xiutian-cui/kid_paper_games"

# Colors used when book.json does not list any, by age.
DEFAULT_COLORS = [
    (4, ["red", "green", "yellow", "blue", "brown", "pink"]),
    (6, ["red", "green", "yellow", "blue", "brown", "pink", "orange", "peach"]),
    (99, ["red", "green", "yellow", "blue", "brown", "pink", "orange", "peach", "purple"]),
]


class BookError(ValueError):
    pass


class Book(object):
    pass


def load(path):
    path = os.path.abspath(path)
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except ValueError as e:
        raise BookError("%s is not valid JSON: %s" % (path, e))
    b = Book()
    b.path, b.dir = path, os.path.dirname(path)
    b.mode = d.get("mode")
    if b.mode not in ("free", "numbers", "dots"):
        raise BookError('"mode" must be "free", "numbers" or "dots"')
    b.language = d.get("language", "en")
    if b.language not in i18n.LANGUAGES:
        raise BookError('"language" must be one of %s' % ", ".join(i18n.LANGUAGES))
    b.paper = str(d.get("paper", "letter")).lower()
    if b.paper not in PAPERS:
        raise BookError('"paper" must be "letter" or "a4"')
    b.age = int(d.get("age", 5))
    b.theme = d.get("theme", "")
    titles = d.get("titles") or ([d["title"]] if d.get("title") else [])
    if not titles or not all(isinstance(t, str) and t.strip() for t in titles):
        raise BookError('"titles" must be a non-empty list of strings (one book is made per title)')
    b.titles = [t.strip() for t in titles]
    colors = d.get("colors") or next(c for a, c in DEFAULT_COLORS if b.age <= a)
    bad = [c for c in colors if c not in i18n.COLOR_KEYS]
    if bad:
        raise BookError("unknown colors %s; allowed: %s" % (bad, ", ".join(i18n.COLOR_KEYS)))
    if b.mode == "numbers" and not MIN_COLORS <= len(colors) <= MAX_COLORS:
        raise BookError("use %d to %d colors" % (MIN_COLORS, MAX_COLORS))
    b.colors = [c for c in i18n.COLOR_KEYS if c in colors]
    b.pages = []
    seen = set()
    for i, p in enumerate(d.get("pages") or []):
        pid = str(p.get("id") or "p%02d" % (i + 1))
        if pid in seen:
            raise BookError("duplicate page id %s" % pid)
        seen.add(pid)
        p = dict(p, id=pid)
        for k in ("line", "color", "mask", "path"):
            if p.get(k):
                p[k] = os.path.join(b.dir, p[k])
        p.setdefault("fixes", [])
        if b.mode == "dots":
            try:
                p["dots"] = int(p.get("dots") or d.get("dots"))
            except (TypeError, ValueError):
                raise BookError('dots mode: give "dots" (about how many dots) for the book or page %s' % pid)
            if not 5 <= p["dots"] <= 200:
                raise BookError("page %s: dots must be between 5 and 200" % pid)
        b.pages.append(p)
    return b


class Layout(object):
    """Pixel geometry of one page (300 dpi)."""

    def __init__(self, book):
        w_in, h_in = PAPERS[book.paper]
        self.w, self.h = int(round(w_in * DPI)), int(round(h_in * DPI))
        self.mode, self.lang = book.mode, book.language
        self.title_y = MARGIN + 80
        self.footer_h = 380 if book.mode == "numbers" else 230
        top = MARGIN + TITLE_BAND
        bottom = self.h - MARGIN - self.footer_h - 20
        self.art = (MARGIN, top, self.w - 2 * MARGIN, bottom - top)  # x, y, w, h

    def image_shape(self):
        """Which image shape to ask the image tool for, given the art box."""
        aspect = self.art[2] / float(self.art[3])
        shapes = [("square (1:1)", 1.0), ("portrait (2:3)", 2 / 3.0), ("landscape (3:2)", 1.5)]
        return min(shapes, key=lambda s: abs(s[1] - aspect))[0], aspect

    def draw_title(self, draw, title):
        f = fonts.fit(draw, title, self.w - 2 * MARGIN, 120)
        # System fonts are thin next to Fredoka SemiBold; a stroke makes them bold.
        stroke = 0 if fonts.is_latin(title) else 3
        draw.text((self.w // 2, self.title_y), title, fill=0, font=f, anchor="mm",
                  stroke_width=stroke, stroke_fill=0)

    def draw_name_line(self, draw, x0, x1):
        label = i18n.text("name", self.lang)
        y = self.h - MARGIN - 50
        f = fonts.get(52, label)
        draw.text((x0, y - 12), label, fill=0, font=f, anchor="ls")
        lx = x0 + draw.textlength(label, font=f) + 24
        draw.line((lx, y, x1, y), fill=0, width=6)

    def draw_legend(self, draw, colors, numbers):
        """Color key in the bottom-right corner. Returns its left x."""
        sw, gap, row_h = 64, 22, 92
        f_num = fonts.get(46)
        labels = [i18n.color_label(c, self.lang) for c in colors]
        f_txt = fonts.get(40, "".join(labels))
        rows = min(3, len(colors)) or 1
        cols = -(-len(colors) // rows)
        col_w = 50 + sw + gap + int(max(draw.textlength(t, font=f_txt) for t in labels)) + 40
        right, bottom = self.w - MARGIN, self.h - MARGIN
        x0, y0 = right - (cols * col_w + 40), bottom - (rows * row_h + 40)
        draw.rounded_rectangle((x0, y0, right, bottom), radius=30, outline=(0, 0, 0), width=5,
                               fill=(255, 255, 255))
        for k, (c, label) in enumerate(zip(colors, labels)):
            col, row = divmod(k, rows)
            x = x0 + 30 + col * col_w
            y = y0 + 20 + row * row_h + (row_h - sw) // 2
            draw.text((x + 18, y + sw // 2), str(numbers[c]), fill=(0, 0, 0), font=f_num, anchor="mm")
            sx = x + 50
            draw.rounded_rectangle((sx, y, sx + sw, y + sw), radius=14, fill=i18n.RGB[c],
                                   outline=(0, 0, 0), width=4)
            draw.text((sx + sw + gap, y + sw // 2), label, fill=(0, 0, 0), font=f_txt, anchor="lm")
        return x0

    def draw_credit(self, draw):
        draw.text((self.w // 2, self.h - MARGIN // 2), CREDIT, fill=(150, 150, 150),
                  font=fonts.get(30), anchor="mm")

    def draw_footer(self, draw, colors=None, numbers=None):
        self.draw_credit(draw)
        if self.mode == "numbers":
            lx = self.draw_legend(draw, colors, numbers)
            self.draw_name_line(draw, MARGIN, max(lx - 60, MARGIN + 500))
        else:
            self.draw_name_line(draw, self.w - MARGIN - 1000, self.w - MARGIN)


def printed_text(book):
    """Every string that will be printed, for checking fonts up front."""
    out = list(book.titles) + [i18n.text("name", book.language)]
    if book.mode == "numbers":
        out.append(i18n.text("answer", book.language))
        out += [i18n.color_label(c, book.language) for c in book.colors]
    return out


def preview(book, out_png):
    """Blank template page: title, artwork box and footer, for checking the layout."""
    from PIL import Image
    lay = Layout(book)
    page = Image.new("RGB", (lay.w, lay.h), "white")
    d = ImageDraw.Draw(page)
    lay.draw_title(d, book.titles[0])
    x, y, w, h = lay.art
    for i in range(x, x + w, 40):  # dashed frame
        d.line((i, y, min(i + 20, x + w), y), fill=(150, 150, 150), width=4)
        d.line((i, y + h, min(i + 20, x + w), y + h), fill=(150, 150, 150), width=4)
    for j in range(y, y + h, 40):
        d.line((x, j, x, min(j + 20, y + h)), fill=(150, 150, 150), width=4)
        d.line((x + w, j, x + w, min(j + 20, y + h)), fill=(150, 150, 150), width=4)
    shape, aspect = lay.image_shape()
    msg = "artwork %dx%d px, aspect %.2f -> %s" % (w, h, aspect, shape)
    d.text((x + w // 2, y + h // 2), msg, fill=(120, 120, 120), font=fonts.get(48), anchor="mm")
    numbers = {c: k + 1 for k, c in enumerate(book.colors)}
    lay.draw_footer(d, book.colors, numbers)
    page.save(out_png, dpi=(DPI, DPI))
    return lay
