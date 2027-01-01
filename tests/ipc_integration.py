#!/usr/bin/env python3
"""Laboratory IPC/renderer checks. Python is test tooling only."""
import os
import struct
import subprocess
import tempfile
import time
from pathlib import Path

RENDERER = Path(os.environ['RENDERER']).resolve()
BROKER = Path(os.environ['BROKER']).resolve()
HEADER = struct.Struct('<4sBBBBIIHHI')

def request(body, *, ident=17, epoch=22, flags=0, width=320, height=200):
    return HEADER.pack(b'BLDM', 1, 1, flags, 0, ident, epoch, width, height, len(body)) + body

def run(binary, args=(), data=b''):
    return subprocess.run([str(binary), *args], input=data, capture_output=True, timeout=15)

def result(frame):
    assert len(frame) >= HEADER.size
    magic, version, kind, flags, reserved, ident, epoch, w, h, size = HEADER.unpack_from(frame)
    assert (magic, version, flags, reserved, ident, epoch, w, h) == (b'BLDM', 1, 0, 0, 17, 22, 0, 0)
    assert len(frame) == HEADER.size + size
    return kind, frame[HEADER.size:].decode()

def check(name, condition):
    assert condition, name
    print('ok -', name)

html = b'<p id="out">static</p><script>document.getElementById("out").textContent="changed";</script>'
r = run(RENDERER, data=request(html))
check('renderer framing and no-js default', r.returncode == 0 and result(r.stdout)[0] == 2 and 'static' in result(r.stdout)[1])
r = run(RENDERER, data=request(html, flags=1))
check('renderer explicit script opt-in', r.returncode == 0 and 'changed' in result(r.stdout)[1])
for name, bad in [('truncated', request(html)[:-1]), ('trailing', request(html)+b'!'), ('unknown version', request(html).replace(b'BLDM\x01', b'BLDM\x02', 1)), ('invalid UTF-8',request(b'\xff')), ('oversized',request(b'x'*65537)), ('invalid viewport', request(b'hello', width=0)), ('unknown flag',request(b'hello', flags=4))]:
    r=run(RENDERER, data=bad)
    check('renderer rejects '+name, r.returncode != 0 and not r.stdout)

r=run(BROKER, ['--trusted-local',str(RENDERER)], html)
check('broker launches a separate renderer and receives text', r.returncode == 0 and b'static' in r.stdout)
r=run(BROKER, ['--trusted-local',str(RENDERER),'--script'], html)
check('broker explicit script opt-in', r.returncode == 0 and b'changed' in r.stdout)
r=run(BROKER, [str(RENDERER)], html)
check('broker requires explicit trusted-lab mode', r.returncode != 0 and not r.stdout)
r=run(BROKER, ['--trusted-local','/nonexistent-bloodium-renderer'], html)
check('broker reports missing renderer without crashing', r.returncode != 0 and not r.stdout)
r=run(BROKER, ['--trusted-local',str(RENDERER)], b'x'*65537)
check('broker rejects oversized request', r.returncode != 0 and not r.stdout)
# Use local executable test doubles, not product code, to verify that the broker
# refuses malformed output and handles a failing/hung child without hanging itself.
with tempfile.TemporaryDirectory(prefix="bloodium-ipc-fixtures-") as d:
    fixture = Path(d) / "renderer-fixture"
    def fake(code, label, expect_success=False):
        fixture.write_text("#!/usr/bin/python3\nimport sys, struct, os, time\n" + code, encoding="utf-8")
        fixture.chmod(0o700)
        return run(BROKER, ['--trusted-local',str(fixture)], html)
    prefix = "sys.stdin.buffer.read()\n"
    stale = prefix + "body=b'forged'\nsys.stdout.buffer.write(struct.pack('<4sBBBBIIHHI', b'BLDM',1,2,0,0,1,2,0,0,len(body))+body)\n"
    r = fake(stale, 'stale')
    check('broker rejects stale document epoch', r.returncode != 0 and not r.stdout)
    r = fake(stale.replace(',1,2,0,0,len(body)', ',2,1,0,0,len(body)'), 'wrong id')
    check('broker rejects forged request id', r.returncode != 0 and not r.stdout)
    r = fake(prefix + "sys.stdout.buffer.write(b'x'*300000)\n", 'too much output')
    check('broker rejects excessive renderer output', r.returncode != 0 and not r.stdout)
    r = fake(prefix + "sys.exit(9)\n", 'child exit')
    check('broker handles abnormal renderer exit', r.returncode != 0 and not r.stdout)
    r = fake(prefix + "sys.stdout.buffer.write(b'not a frame')\n", 'malformed')
    check('broker rejects malformed renderer response', r.returncode != 0 and not r.stdout)
    start = time.monotonic()
    r = fake(prefix + "time.sleep(30)\n", 'hung child')
    check('broker times out and aborts hung renderer', r.returncode != 0 and not r.stdout and time.monotonic() - start < 12)
    os.environ['BLOODIUM_TEST_SENTINEL'] = 'fake-test-value'
    probe = prefix + "body=b'leak' if 'BLOODIUM_TEST_SENTINEL' in os.environ else b'no leak'\nsys.stdout.buffer.write(struct.pack('<4sBBBBIIHHI', b'BLDM',1,2,0,0,1,1,0,0,len(body))+body)\n"
    r = fake(probe, 'env')
    check('broker does not pass parent environment sentinel', r.returncode == 0 and r.stdout == b'no leak')
print('all IPC integration checks passed')
