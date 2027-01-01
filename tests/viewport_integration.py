#!/usr/bin/env python3
"""BLS3 resize negotiation: genuine media queries, viewport pixels and fail-closed validation."""
import os
import struct
import subprocess
from pathlib import Path

renderer = Path(os.environ["SESSION_RENDERER"]).resolve()
H = struct.Struct("<4sBBBBIIHHI")
EPOCH = 17
HTML = b"""<style>body{margin:0;background:#112233}a{display:block;width:100%;height:40px;background:#ff0000}@media(width>=900px){a{background:#00ff00;height:50px}}</style><a href="about:demo"></a>"""

def command(kind, mid, x=0, y=0, version=3, epoch=EPOCH, body=b"", flags=0):
    return H.pack(f"BLS{version}".encode(), version, kind, flags, 0, mid, epoch, x, y, len(body)) + body

def send(p, payload):
    p.stdin.write(payload)
    p.stdin.flush()

def receive(p, mid, w, h, version, flag=0):
    header = p.stdout.read(H.size)
    assert len(header) == H.size, header
    magic, v, kind, f, reserved, ident, epoch, scroll, maximum, size = H.unpack(header)
    assert (magic, v, kind, f, reserved, ident, epoch) == (f"BLS{version}".encode(), version, 4, flag, 0, mid, EPOCH)
    assert scroll <= maximum <= 16384 and size == w*h*4 + (4 if version == 3 else 0)
    body = p.stdout.read(size)
    assert len(body) == size
    if version == 3:
        assert struct.unpack("<HH", body[:4]) == (w, h)
        body = body[4:]
    return body

def start():
    p = subprocess.Popen([str(renderer)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    send(p, command(1, 1, version=1, body=HTML))
    assert receive(p, 1, 800, 600, 1)[:3] == b"\xff\x00\x00"
    return p

def stop(p):
    if p.poll() is None:
        p.kill()
    p.wait(timeout=5)

p = start()
try:
    send(p, command(6, 2, 960, 540))
    assert receive(p, 2, 960, 540, 3)[:3] == b"\x00\xff\x00"
    # x=900 is outside BLS1, but inside the negotiated viewport.
    send(p, command(2, 3, 900, 10))
    receive(p, 3, 960, 540, 3, flag=2)
    send(p, command(6, 4, 320, 240))
    assert receive(p, 4, 320, 240, 3)[:3] == b"\xff\x00\x00"
    send(p, command(3, 5, 0, 10))
    receive(p, 5, 320, 240, 3)
    send(p, command(6, 6, 1920, 1200))
    assert receive(p, 6, 1920, 1200, 3)[:3] == b"\x00\xff\x00"
    p.stdin.close()
    assert p.wait(timeout=5) == 0
    print("ok - BLS3 resize re-evaluates CSS, validates new click coordinates, returns to smaller viewport")
finally:
    stop(p)

for bad in [command(6, 2, 0, 600), command(6, 2, 1921, 600),
            command(6, 2, 800, 1201), command(6, 2, 960, 540, epoch=EPOCH+1),
            command(6, 3, 960, 540), command(2, 2, 10, 10), command(6, 2, 960, 540, flags=1)]:
    p = start()
    try:
        send(p, bad)
        assert p.wait(timeout=5) != 0 and not p.stdout.read()
    finally:
        stop(p)

for bad in [command(2, 3, 320, 10), command(2, 3, 10, 240),
            command(3, 3, 0, 10, version=1), command(6, 2, 640, 480)]:
    p = start()
    try:
        send(p, command(6, 2, 320, 240))
        receive(p, 2, 320, 240, 3)
        send(p, bad)
        assert p.wait(timeout=5) != 0 and not p.stdout.read()
    finally:
        stop(p)
print("ok - malformed resize, pre-negotiation input, stale epoch, replay, out-of-bounds clicks and downgrade rejected")

# The block after each wrapping paragraph must move with the actual line
# boxes, not merely with a text dump or the declared fixed width.
for mode, text, marker_y in [
        ("pre-wrap", "aa  bb cc\r\n  dd", 60),
        ("pre-line", "aa  bb cc\n  dd\n\n ee", 100)]:
    html = (f"<style>body{{margin:0;background:#fff;font-size:16px}}"
            f"p{{white-space:{mode};width:48px;margin:0;line-height:20px}}"
            "div{width:80px;height:6px;background:#ff0000}</style>"
            f"<p>{text}</p><div></div>").encode()
    p = subprocess.Popen([str(renderer)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        send(p, command(1, 1, version=1, body=html))
        pixels = receive(p, 1, 800, 600, 1)
        def rgb(x,y):
            return pixels[(y*800+x)*4:(y*800+x)*4+3]
        assert rgb(70, marker_y-1) == b"\xff\xff\xff", mode
        assert rgb(70, marker_y) == b"\xff\x00\x00", mode
        assert rgb(70, marker_y+5) == b"\xff\x00\x00", mode
        assert rgb(70, marker_y+6) == b"\xff\xff\xff", mode
        p.stdin.close()
        assert p.wait(timeout=5) == 0
    finally:
        stop(p)
print("ok - pre-wrap and pre-line produce correct downstream block position")

# Compare a continuous scroll chain against a second renderer forced to
# repaint via same-size reflow after each offset. Verify the actual IPC
# bytes, not only the in-process row counter.
html = (b"<style>body{margin:0;background:white}.card{height:321.7px;"
        b"border:3px solid #345678;border-radius:14px;overflow:hidden;"
        b"background:linear-gradient(33deg,#abcdde,#243648);font-size:21.5px}"
        b"p{margin:8.5px;line-height:1.3}</style>"
        + b"<div class=card><p>Text at fractional offsets</p></div>"*3
        + b"<svg width='260' height='100' viewBox='0 0 260 100' style='display:block'><path d='M0 4 C 50 94 130 6 250 97' fill='none' stroke='red' stroke-width='3'/><text x='12' y='34'>Scrolled SVG</text></svg>"
        + b"<div class=card><p>Text at fractional offsets</p></div>"*4
        + b"<div style='position:fixed;top:0;left:0;width:100%;height:30px;background:rgba(30,40,50,.7)'><svg width='24' height='24'><rect width='20' height='20' fill='red'/></svg></div>")
w, h = 960, 540
a, b = [subprocess.Popen([str(renderer)], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(2)]
try:
    for p in (a, b):
        send(p, command(1, 1, version=1, body=html))
        receive(p, 1, 800, 600, 1)
        send(p, command(6, 2, w, h))
        receive(p, 2, w, h, 3)
    mid_a = mid_b = 2
    for offset in (1, 40, 80, 120, 119, 80, 0, 800, 820, 16384, 16384, 100):
        mid_a += 1
        send(a, command(3, mid_a, y=offset))
        cached = receive(a, mid_a, w, h, 3)
        mid_b += 1
        send(b, command(3, mid_b, y=offset))
        receive(b, mid_b, w, h, 3)
        mid_b += 1
        send(b, command(6, mid_b, w, h))
        reference = receive(b, mid_b, w, h, 3)
        assert cached == reference, f"scroll raster differs from forced full reflow at {offset}"
    for p in (a, b):
        p.stdin.close()
        assert p.wait(timeout=5) == 0
finally:
    for p in (a, b):
        stop(p)
print("ok - cached BLS3 scroll chain equals independently forced full viewport reflow")
