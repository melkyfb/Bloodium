"""Real BLS2 PNG resource painting and optional Firefox geometry oracle.

SESSION_RENDERER=/absolute/bloodium-session-renderer python3 -B tests/object_fit_reference.py
Set FIREFOX_REFERENCE=1 to compare isolated Firefox screenshots.
"""
import base64
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

from text_justify_reference import pixels

W, H = 800, 600
HEADER = struct.Struct("<4sBBBBIIHHI")
GREEN, RED, BLUE = bytes.fromhex("00cc00"), bytes.fromhex("cc0000"), bytes.fromhex("0000cc")
HTML = """<!doctype html><style>body{margin:0;background:#00cc00}
img{display:block;width:80px;height:80px}</style>
<img src="x.png">
<img style="object-fit:contain" src="x.png">
<img style="object-fit:cover;object-position:right center" src="x.png">
<img style="object-fit:cover;object-position:left center;border-radius:16px" src="x.png">
<img style="object-fit:none" src="x.png">
<img style="object-fit:scale-down;object-position:left bottom" src="x.png">
<img style="object-fit:contain;object-position:bottom" src="x.png">"""


def png():
    """Eight-by-four opaque two-color fixture; no external assets."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    row = b"\x00" + (RED + b"\xff") * 4 + (BLUE + b"\xff") * 4
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 8, 4, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(row * 4))
        + chunk(b"IEND", b"")
    )


def native_frame(executable, image):
    envelope = {"html": HTML, "styles": [], "images": [{
        "src": "x.png", "url": "https://example.com/x.png", "mime": "image/png",
        "data": base64.b64encode(image).decode(),
    }]}
    data = json.dumps(envelope, separators=(",", ":")).encode()
    def hdr(kind, flags, index, size):
        return HEADER.pack(b"BLS2", 2, kind, flags, 0, 1, 21, index, 0, size)
    stream = hdr(1, 3, 0, len(data)) + b"".join(
        hdr(5, 0, i, len(chunk)) + chunk
        for i, chunk in enumerate(data[j : j + 4072] for j in range(0, len(data), 4072))
    )
    result = subprocess.run([str(executable)], input=stream, capture_output=True, check=True, timeout=30)
    info = HEADER.unpack_from(result.stdout)
    assert info[:7] == (b"BLS1", 1, 4, 0, 0, 1, 21), info
    assert info[-1] == W * H * 4, info
    buf = result.stdout[HEADER.size :]
    assert len(buf) == W * H * 4
    return lambda x, y: buf[(y * W + x) * 4 : (y * W + x) * 4 + 3]


def assert_geometry(renderer, rgb):
    samples = [
        ("fill", 10, 10, RED), ("fill", 70, 70, BLUE),
        ("contain top", 10, 90, GREEN), ("contain letterbox bottom", 10, 150, GREEN),
        ("contain", 10, 120, RED), ("contain", 70, 120, BLUE),
        ("cover right", 10, 200, BLUE), ("cover right", 70, 200, BLUE),
        ("cover left rounded corner", 1, 241, GREEN),
        ("cover left", 10, 280, RED), ("cover left", 70, 280, RED),
        ("none letterbox", 10, 350, GREEN), ("none native pixels", 37, 359, RED),
        ("none native pixels", 42, 359, BLUE),
        ("scale-down native pixels", 2, 478, RED), ("scale-down native pixels", 6, 478, BLUE),
        ("scale-down letterbox", 15, 478, GREEN),
        ("contain bottom top gap", 10, 490, GREEN), ("contain bottom", 10, 540, RED),
        ("contain bottom", 70, 540, BLUE), ("outside content box", 85, 540, GREEN),
    ]
    for name, x, y, expected in samples:
        actual = rgb(x, y)
        assert actual == expected, (renderer, name, x, y, actual.hex(), expected.hex())
    print(renderer, f"{len(samples)} geometry samples match", flush=True)


def main():
    image = png()
    renderer = Path(os.environ["SESSION_RENDERER"]).resolve()
    assert_geometry("Bloodium", native_frame(renderer, image))
    if os.environ.get("FIREFOX_REFERENCE") == "1":
        with tempfile.TemporaryDirectory(prefix="bloodium-image-fit-") as directory:
            root = Path(directory)
            (root / "x.png").write_bytes(image)
            page = root / "index.html"
            page.write_text(HTML, encoding="utf-8")
            profile = root / "firefox-profile"
            profile.mkdir()
            (profile / "user.js").write_text(
                'user_pref("datareporting.healthreport.uploadEnabled", false);\n'
                'user_pref("toolkit.telemetry.enabled", false);\n', encoding="utf-8"
            )
            output = root / "firefox.png"
            subprocess.run(
                ["firefox", "--headless", "--no-remote", "--profile", str(profile),
                 "--window-size", f"{W},{H}", "--screenshot", str(output), page.as_uri()],
                check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            w, h, channels, rows = pixels(output)
            assert (w, h) == (W, H)
            assert_geometry("Firefox", lambda x, y: bytes(rows[y][x*channels:x*channels+3]))


if __name__ == "__main__":
    main()
