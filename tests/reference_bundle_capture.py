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
import re
import subprocess
import tempfile
import threading
import urllib.parse

def request_key(url):
    parsed=urllib.parse.urlsplit(url)
    return (parsed.path or "/") + ("?"+parsed.query if parsed.query else "")

def build_bundle(data):
    """Localize only acquired same-origin asset URLs, preserving queries."""
    page=request_key(data["url"])
    origin=urllib.parse.urlsplit(data["url"])
    rewrites={}
    pending=[]
    for kind in ("styles","images","fonts"):
        for item in data.get(kind,[]):
            ref=item.get("href",item.get("src"))
            requested=urllib.parse.urljoin(item.get("base",data["url"]),ref)
            urls=(requested,item["url"])
            for url in urls:
                parsed=urllib.parse.urlsplit(url)
                if (parsed.scheme,parsed.netloc)!=(origin.scheme,origin.netloc):
                    raise ValueError("bundle contains a cross-origin resource")
                local=request_key(url)
                rewrites[url]=local
                rewrites["//"+parsed.netloc+local]=local
            pending.append((kind,item,urls))

    def localize(text):
        # Replace exact quoted asset references and unquoted CSS url().
        # Unacquired resources remain unchanged and are blocked by CSP.
        text=re.sub(r"""(["'])(https?://[^"'<>]+|//[^"'<>]+)\1""",
                    lambda m:m[1]+rewrites.get(m[2],m[2])+m[1],text)
        return re.sub(r"""url\(\s*((?:https?:)?//[^\s)'"]+)\s*\)""",
                      lambda m:"url("+rewrites.get(m[1],m[1])+")",text)

    assets={page:("text/html; charset=utf-8",localize(data["html"]).encode())}
    for kind,item,urls in pending:
        asset=("text/css; charset=utf-8",localize(item["css"]).encode()) if kind=="styles" else (item["mime"],base64.b64decode(item["data"],validate=True))
        for url in urls:
            key=request_key(url)
            if key in assets and assets[key]!=asset:
                raise ValueError(f"ambiguous resource: {key}")
            assets[key]=asset
    return page,assets

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    args = parser.parse_args()
    data = json.loads(args.bundle.read_text())
    page,assets=build_bundle(data)

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            asset = assets.get(request_key(self.path))
            if not asset:
                self.send_error(404)
                return
            mime, body = asset
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Security-Policy", "default-src 'none'; img-src 'self' data:; font-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'none'; base-uri 'none'; connect-src 'none'; frame-src 'none'")
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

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
