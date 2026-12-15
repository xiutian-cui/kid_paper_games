"""Drawing games: wrap a game the agent wrote in the parent shell, as one offline file.

  python3 -m kpg game GAME          bundle the script and its assets into game.html

GAME is work/<id>/game.json. Everything else (cutting the drawing apart, the play,
the pictures) is written by the agent. See docs/game/.
"""
import base64
import io
import json
import mimetypes
import os
import shutil
import subprocess

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGES = (".png", ".jpg", ".jpeg", ".webp", ".gif")
OTHER = {".svg": "image/svg+xml", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".wav": "audio/wav",
         ".m4a": "audio/mp4", ".json": "application/json", ".txt": "text/plain"}
ENGINES = {"phaser": "phaser.min.js"}   # bundled in kpg/vendor, see the licence files there
MAX_SIDE = 2000           # pictures larger than this are scaled down when bundled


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
    if not g.get("id"):
        raise GameError('game.json needs "id"')
    if g.get("language", "zh") not in ("zh", "en", "fr"):
        raise GameError('"language" must be zh, en or fr')
    if g.get("engine", "none") not in ("none",) + tuple(ENGINES):
        raise GameError('"engine" must be "phaser" or left out')
    return g


def _data_url(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGES:
        im = Image.open(path)
        if ext == ".gif" or max(im.size) <= MAX_SIDE and os.path.getsize(path) < 300 * 1024:
            with open(path, "rb") as f:
                data = f.read()
            mime = mimetypes.guess_type(path)[0] or "image/png"
        else:
            im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, "WEBP", quality=88, method=4)   # keeps transparency
            data, mime = buf.getvalue(), "image/webp"
    elif ext in OTHER:
        with open(path, "rb") as f:
            data = f.read()
        mime = OTHER[ext]
    else:
        return None
    return "data:%s;base64,%s" % (mime, base64.b64encode(data).decode())


def assets(g):
    """Every file under the assets folder, keyed by its path inside that folder."""
    root = os.path.join(g["_dir"], g.get("assets", "assets"))
    out, skipped = {}, []
    if not os.path.isdir(root):
        return out, skipped
    for dirpath, dirnames, files in os.walk(root):
        dirnames.sort()
        for name in sorted(files):
            if name.startswith("."):
                continue
            path = os.path.join(dirpath, name)
            key = os.path.relpath(path, root).replace(os.sep, "/")
            url = _data_url(path)
            if url is None:
                skipped.append(key)
            else:
                out[key] = url
    return out, skipped


def build(g):
    script = os.path.join(g["_dir"], g.get("script", "game.js"))
    if not os.path.isfile(script):
        raise GameError("game script not found: %s" % script)
    with open(script, encoding="utf-8") as f:
        code = f.read()
    with open(os.path.join(HERE, "game_shell.html"), encoding="utf-8") as f:
        shell = f.read()
    files, skipped = assets(g)
    warnings = ["not bundled (unknown type): " + k for k in skipped]
    node = shutil.which("node")
    if node:
        p = subprocess.run([node, "--check", "-"], input=code.encode("utf-8"),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if p.returncode:
            raise GameError("game script has a syntax error:\n" + p.stdout.decode("utf-8", "replace"))
    else:
        warnings.append("node not found: the game script was not syntax-checked")
    config = {"id": g["id"], "title": g.get("title", ""), "language": g.get("language", "zh"),
              "assets": files}
    engine = ""
    if g.get("engine", "none") in ENGINES:
        with open(os.path.join(HERE, "vendor", ENGINES[g["engine"]]), encoding="utf-8") as f:
            engine = f.read().replace("</script", "<\\/script")
    html = (shell.replace("/*TITLE*/", _html(g.get("title", "")))
                 .replace("/*ENGINE*/", engine)
                 .replace("/*LANG*/", g.get("language", "zh"))
                 .replace("/*CONFIG*/", json.dumps(config, ensure_ascii=False).replace("</", "<\\/"))
                 .replace("/*GAME*/", code.replace("</script", "<\\/script")))
    out = os.path.join(g["_dir"], "game.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return out, len(html), len(files), warnings


def _html(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main(a):
    out, size, n, warnings = build(load(a.game))
    for w in warnings:
        print("WARNING:", w)
    print("game: %s (%d KB, %d assets)" % (out, size // 1024, n))
    return 0
