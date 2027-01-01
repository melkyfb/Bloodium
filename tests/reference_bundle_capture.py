"""Optional Firefox visual reference for a trusted JSON broker resource bundle.

Test tooling only: no browser reference implementation is part of Bloodium.
Run: python3 tests/reference_bundle_capture.py /path/to/broker.json /path/to/output
The server is loopback-only and rejects every resource outside the bundle.
"""
import argparse
import base64
import http.server
import json
import pathlib
import subprocess
import tempfile
import threading
import urllib.parse

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    args = parser.parse_args()
    data = json.loads(args.bundle.read_text())
    page = urllib.parse.urlsplit(data["url"]).path or "/"
    assets = {page: ("text/html; charset=utf-8", data["html"].encode())}
    for item in data.get("styles", []):
        assets[urllib.parse.urlsplit(item["url"]).path] = ("text/css; charset=utf-8", item["css"].encode())
    for kind in ("images", "fonts"):
        for item in data.get(kind, []):
            assets[urllib.parse.urlsplit(item["url"]).path] = (item["mime"], base64.b64decode(item["data"], validate=True))

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            asset = assets.get(urllib.parse.urlsplit(self.path).path)
            if not asset:
                self.send_error(404)
                return
            mime, body = asset
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Security-Policy", "default-src 'none'; img-src 'self' data:; font-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'none'; base-uri 'none'; connect-src 'none'; frame-src 'none'")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    args.output.mkdir(parents=True, exist_ok=True)
    try:
        for width, height in ((1600, 900), (480, 800)):
            dest = args.output.resolve() / f"firefox-static-{width}x{height}.png"
            with tempfile.TemporaryDirectory(prefix="bloodium-firefox-reference-") as profile:
                with (args.output / f"firefox-static-{width}.log").open("w") as log:
                    subprocess.run(["firefox", "--headless", "--no-remote", "--profile", profile, "--window-size", f"{width},{height}", "--screenshot", str(dest), f"http://127.0.0.1:{server.server_port}{page}"], stdout=log, stderr=log, timeout=60, check=True)
            if not dest.is_file() or not dest.stat().st_size:
                raise RuntimeError("Reference screenshot was not created")
            print(dest)
    finally:
        server.shutdown()
        server.server_close()

if __name__ == "__main__":
    main()
