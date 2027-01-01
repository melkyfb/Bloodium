#!/usr/bin/env python3
"""End-to-end integration tests for the HematoBrowser headless CLI.

Builds app.headless.main with the Blood toolchain (unless BIN is set), starts an in-process
HTTP/1.1 test server and verifies the HTML/CSS/JS/layout/paint/HTTP pipeline end to end.

Run: python3 tests/integration.py
"""
from __future__ import annotations

import gzip
import http.server
import os
import shutil
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = os.environ.get("BIN") or str(ROOT / "build" / "hemato-headless")

PAGE = (
    "<!doctype html><html><head><title>Integration</title>"
    "<style>body{margin:0;background:#ffffff;color:#101010}"
    "h1{color:#0b6e4f}.box{width:120px;height:40px;background:#e63946;border:2px solid #000000}</style>"
    "</head><body><h1 id='title'>Hello</h1><div class='box'></div>"
    "<p id='out'>static</p>"
    "<button id='btn'>Go</button>"
    "<script>"
    "var n = 0;"
    "document.getElementById('btn').addEventListener('click', function () { n++; });"
    "document.getElementById('btn').click();"
    "document.getElementById('btn').click();"
    "document.getElementById('out').textContent = 'clicks=' + n;"
    "document.getElementById('out').style.color = '#0000ff';"
    "console.log('integration', n);"
    "</script></body></html>"
)


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # keep test output clean
        pass

    def _send(self, body: bytes, status: int = 200, headers: dict | None = None, chunked: bool = False):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        if chunked:
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for i in range(0, len(body), 7):
                part = body[i:i + 7]
                self.wfile.write(f"{len(part):x};ext=1\r\n".encode() + part + b"\r\n")
            self.wfile.write(b"0\r\n\r\n")
        else:
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def do_GET(self):
        if self.path == "/page":
            self._send(PAGE.encode())
        elif self.path == "/chunked":
            self._send(PAGE.encode(), chunked=True)
        elif self.path == "/gzip":
            self._send(gzip.compress(PAGE.encode()), headers={"Content-Encoding": "gzip"})
        elif self.path == "/deflate":
            self._send(zlib.compress(PAGE.encode()), headers={"Content-Encoding": "deflate"})
        elif self.path == "/redirect":
            self._send(b"", status=302, headers={"Location": "/page"})
        elif self.path == "/loop":
            self._send(b"", status=302, headers={"Location": "/loop"})
        elif self.path == "/notfound":
            self._send(b"<h1>missing</h1>", status=404)
        else:
            self._send(b"<h1>unknown</h1>", status=200)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def run(args: list[str], **kw):
    return subprocess.run([BIN, *args], capture_output=True, text=True, **kw)


def check(name: str, cond: bool, detail: str = ""):
    if cond:
        print(f"ok - {name}")
    else:
        print(f"FAIL - {name}: {detail}")
        raise SystemExit(1)


def main() -> int:
    if not os.path.exists(BIN):
        if os.environ.get("BIN"):
            print(f"BIN not found: {BIN}", file=sys.stderr)
            return 2
        os.makedirs(ROOT / "build", exist_ok=True)
        built = subprocess.run(["blood", "build", "app.headless.main", "-o", BIN], cwd=ROOT)
        if built.returncode != 0:
            print("build failed", file=sys.stderr)
            return 2

    server = Server(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    tmp = Path(tempfile.mkdtemp(prefix="hemato-it-"))
    try:
        page = tmp / "page.html"
        page.write_text(PAGE, encoding="utf-8")

        # --file loading, DOM, JS, text, console and layout -------------------------------
        r = run(["--dump-text", str(page)])
        check("file dump-text exits 0", r.returncode == 0, r.stderr)
        check("file dump-text shows initial heading", "Hello" in r.stdout, r.stdout)
        check("textContent mutation rendered (clicks=2)", "clicks=2" in r.stdout, r.stdout)
        check("textContent mutation replaced static text", "static" not in r.stdout, r.stdout)

        r = run(["--dump-dom", str(page)])
        check("dump-dom reflects JS DOM mutation", "clicks=2" in r.stdout and "color: #0000ff" in r.stdout, r.stdout)

        r = run(["--dump-console", str(page)])
        check("console captures page logs", r.stdout.strip() == "integration 2", repr(r.stdout))

        r = run(["--no-js", "--dump-text", str(page)])
        check("--no-js keeps static text", "static" in r.stdout and "clicks=" not in r.stdout, r.stdout)

        r = run(["--layout", str(page)])
        check("layout prints box tree", "html x=" in r.stdout and "body x=" in r.stdout and "button" in r.stdout, r.stdout)

        png = tmp / "shot.png"
        r = run(["--screenshot", str(png), "--width", "320", "--height", "200", str(page)])
        check("screenshot exits 0", r.returncode == 0, r.stderr)
        data = png.read_bytes()
        check("screenshot is a valid PNG signature", data[:8] == b"\x89PNG\r\n\x1a\n", str(data[:8]))
        w, h = struct.unpack(">II", data[16:24])
        check("screenshot honours viewport width and min height", w == 320 and h >= 200, f"{w}x{h}")
        # The red box at (0, ~31) should be painted red if layout/paint agree; just ensure the
        # file is non-trivial and has an IEND chunk.
        check("screenshot has IEND chunk", data[-8:-4] == b"IEND" and len(data) > 1000, str(len(data)))

        # --HTTP transports, body framing, compression and redirects ---------------------
        for path in ("/page", "/chunked", "/gzip", "/deflate", "/redirect"):
            r = run(["--dump-text", base + path])
            check(f"http {path} loads and runs JS", r.returncode == 0 and "clicks=2" in r.stdout,
                  f"code={r.returncode} out={r.stdout!r} err={r.stderr!r}")

        r = run(["--dump-dom", base + "/notfound"])
        check("non-2xx response body is still displayed", r.returncode == 0 and "missing" in r.stdout, r.stdout)

        r = run(["--dump-text", base + "/loop"])
        check("redirect loop is rejected with non-zero exit", r.returncode == 1 and "RedirectLimit" in r.stderr,
              f"code={r.returncode} err={r.stderr!r}")

        r = run(["--dump-text", "http://example.com/"])
        check("public cleartext HTTP is rejected before network access", r.returncode == 1 and "cleartext HTTP is restricted" in r.stderr,
              f"code={r.returncode} err={r.stderr!r}")
        r = run(["--dump-text", "https://127.0.0.1/"])
        check("experimental HTTPS denies private/loopback addresses", r.returncode == 1 and "experimental HTTPS rejected" in r.stderr,
              f"code={r.returncode} err={r.stderr!r}")
        r = run(["--dump-text", "https://user:secret@example.com/"])
        check("experimental HTTPS rejects credentials before network access", r.returncode == 1 and "BadUrl" in r.stderr,
              f"code={r.returncode} err={r.stderr!r}")

        r = run([str(tmp / "does-not-exist.html")])
        check("missing file exits 1", r.returncode == 1 and "cannot read file" in r.stderr, r.stderr)

        r = run([])
        check("no target exits 2 with usage hint", r.returncode == 2 and "missing target" in r.stderr, r.stderr)

        r = run(["--bogus", str(page)])
        check("unknown option exits 2", r.returncode == 2 and "unknown option" in r.stderr, r.stderr)

        r = run(["--help"])
        check("help exits 0", r.returncode == 0 and "USAGE:" in r.stdout, r.stdout)
    finally:
        server.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print("all integration checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
