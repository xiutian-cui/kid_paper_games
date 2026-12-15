"""Serve one game.html on the home network, so a tablet or phone can play it.

  python3 -m kpg play work/<id>/game.json [--port 8765]

Only two pages are served, while this runs: the game at / and a page with its QR code at
/qr. Nothing goes beyond the home network. iPhone and iPad cannot run a game from a local
file, so this is how they play it.
"""
import base64
import http.server
import io
import os
import socket
import sys

from . import qr

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Scan to play</title>
<style>body{font-family:sans-serif;text-align:center;margin:40px;background:#fff8e6;color:#3a2614}
img{width:min(70vh,80vw);image-rendering:pixelated}p{font-size:22px}code{font-size:26px}</style></head>
<body><img src="data:image/png;base64,%s" alt="QR code">
<p>Scan with the tablet or phone camera / 用平板或手机的相机扫码</p><p><code>%s</code></p>
<p>Same Wi-Fi, and keep this computer on while the child plays.<br>
连同一个 Wi-Fi；孩子玩的时候，这台电脑别关。</p></body></html>"""


def lan_address():
    """This computer's address on the home network. No packet is sent: connecting a UDP
    socket only asks the system which interface would be used."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def _qr_png(text):
    buf = io.BytesIO()
    qr.png(text, buf)
    return buf.getvalue()


def serve(html_path, port=8765):
    ip = lan_address()
    if not ip or ip.startswith("127."):
        raise ValueError("this computer is not on a network; connect it to the home Wi-Fi first")
    server = None
    for p in range(port, port + 20):
        try:
            server = http.server.ThreadingHTTPServer(("0.0.0.0", p), _handler(html_path))
            break
        except OSError:
            continue
    if server is None:
        raise ValueError("no free port between %d and %d" % (port, port + 19))
    url = "http://%s:%d/" % (ip, server.server_address[1])
    png = _qr_png(url)
    server.qr_png, server.url = png, url
    qr_file = os.path.join(os.path.dirname(html_path), "play-qr.png")
    with open(qr_file, "wb") as f:
        f.write(png)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)        # show the address at once, even in a pipe
    print("game address:", url)
    print(qr.terminal(url))
    print("QR code also at http://localhost:%d/qr and %s" % (server.server_address[1], qr_file))
    print("Keep this running while the child plays; stop it with Ctrl+C.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def _handler(html_path):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/":
                with open(html_path, "rb") as f:          # read each time: a rebuild shows at once
                    body, kind = f.read(), "text/html; charset=utf-8"
            elif path == "/qr":
                body = (PAGE % (base64.b64encode(self.server.qr_png).decode(), self.server.url)).encode("utf-8")
                kind = "text/html; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt, *args):
            if self.path.split("?")[0] == "/":
                print("played from", self.client_address[0])

    return Handler


def main(a):
    from . import game
    g = game.load(a.game)
    html = os.path.join(g["_dir"], "game.html")
    if not os.path.isfile(html) or os.path.getmtime(html) < max(
            os.path.getmtime(os.path.join(g["_dir"], f)) for f in ("game.json", g.get("script", "game.js"))
            if os.path.isfile(os.path.join(g["_dir"], f))):
        game.main(a)
    return serve(html, a.port)
