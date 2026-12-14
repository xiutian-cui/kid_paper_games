"""Font lookup that works on macOS, Windows and Linux without extra packages.

For each piece of text, the first font that has a glyph for every character wins:
the bundled Fredoka (SIL OFL, Latin), then fonts in ``fonts/`` (user-supplied or
downloaded by the agent), then common system fonts.
"""
import glob
import os

from PIL import ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(REPO, "fonts")
LATIN = os.path.join(FONT_DIR, "Fredoka.ttf")


class FontError(RuntimeError):
    pass


def _system_fonts():
    # macOS
    for p in ("/System/Library/Fonts/PingFang.ttc",
              "/System/Library/Fonts/STHeiti Medium.ttc",
              "/System/Library/Fonts/Hiragino Sans GB.ttc",
              "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
              "/System/Library/Fonts/AppleSDGothicNeo.ttc",
              "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
              "/Library/Fonts/Arial Unicode.ttf",
              "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"):
        yield p
    # Windows (msyh.ttf is the Windows 7 name)
    fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for name in ("msyhbd.ttc", "msyh.ttc", "msyhbd.ttf", "msyh.ttf", "simhei.ttf", "simsun.ttc",
                 "YuGothB.ttc", "meiryob.ttc", "malgunbd.ttf", "malgun.ttf",
                 "arialbd.ttf", "arial.ttf", "seguisb.ttf", "segoeui.ttf"):
        yield os.path.join(fonts, name)
    # Linux
    for pattern in ("/usr/share/fonts/**/NotoSansCJK*Bold*.tt[cf]",
                    "/usr/share/fonts/**/NotoSansCJK*.tt[cf]",
                    "/usr/share/fonts/**/NotoSans-Bold.ttf",
                    "/usr/share/fonts/**/NotoSans*.[ot]tf",
                    "/usr/share/fonts/**/DejaVuSans-Bold.ttf",
                    "/usr/share/fonts/**/wqy-zenhei.ttc",
                    os.path.expanduser("~/.local/share/fonts/**/*.[ot]t[fc]")):
        for p in sorted(glob.glob(pattern, recursive=True)):
            yield p


def candidates():
    yield LATIN
    for ext in ("*.ttf", "*.otf", "*.ttc"):
        for p in sorted(glob.glob(os.path.join(FONT_DIR, ext))):
            if p != LATIN:
                yield p
    for p in _system_fonts():
        yield p


_fonts = {}
_glyphs = {}
_bad = set()


def _load(path, size):
    key = (path, size)
    if key not in _fonts:
        f = ImageFont.truetype(path, size)
        if path == LATIN:
            try:
                f.set_variation_by_name("SemiBold")
            except Exception:  # FreeType without variation support: default weight is fine
                pass
        _fonts[key] = f
    return _fonts[key]


def _has(path, ch):
    """True if the font has a real glyph for ch (not the .notdef box)."""
    key = (path, ch)
    if key not in _glyphs:
        f = _load(path, 40)
        missing = f.getmask("\uffff")
        m = f.getmask(ch)
        _glyphs[key] = not (m.size == missing.size and bytes(m) == bytes(missing))
    return _glyphs[key]


def covers(path, text):
    if path in _bad or not os.path.isfile(path):
        return False
    try:
        return all(_has(path, ch) for ch in set(text) if not ch.isspace())
    except OSError:
        _bad.add(path)
        return False


def check_text(text):
    """Problems that would make ``text`` print wrongly; empty list if fine."""
    miss = missing_chars(text)
    if miss:
        return ["no font can draw: %s. Put a font that has these characters (for Chinese, any "
                "Chinese .ttf/.otf/.ttc) into fonts/." % " ".join(miss)]
    return []


def path_for(text):
    for p in candidates():
        if covers(p, text):
            return p
    return None


def missing_chars(text):
    """Characters no available font can draw."""
    paths = [p for p in candidates() if os.path.isfile(p) and p not in _bad]
    out = []
    for ch in sorted(set(text)):
        if ch.isspace():
            continue
        if not any(covers(p, ch) for p in paths):
            out.append(ch)
    return out


def get(size, text=""):
    """A font able to render ``text`` at ``size`` px."""
    path = path_for(text)
    if not path:
        raise FontError(
            "No font can draw these characters: %s. Put a font that has them into fonts/."
            % "".join(missing_chars(text)))
    return _load(path, int(size))


def is_latin(text):
    return path_for(text) == LATIN


def cjk_path():
    """Font used for Chinese text, or None (kept for `doctor`)."""
    return path_for("中文汉字")


def fit(draw, text, max_w, size, min_size=40):
    """Largest font (<= size) for which ``text`` fits in ``max_w`` px."""
    while size > min_size and draw.textlength(text, font=get(size, text)) > max_w:
        size -= 4
    return get(size, text)
