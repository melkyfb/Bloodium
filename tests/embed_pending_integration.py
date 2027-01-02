#!/usr/bin/env python3
"""Native cooperative candidate lifecycle; deliberately stalled local fixture."""
import subprocess
import tempfile
import time
from pathlib import Path
from embed_integration import HTML, DEMO, RENDERER

def run(mode):
    with tempfile.TemporaryDirectory(prefix="bef-pending-") as tmp:
        root=Path(tmp)
        log=root/"pids"
        renderer=root/"renderer"
        renderer.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,struct,time
from pathlib import Path
log=Path({str(log)!r})
pids=log.read_text().splitlines() if log.exists() else []
with log.open('a') as f: f.write(str(os.getpid())+'\\n')
if len(pids)==2:
    assert all(Path('/proc/'+pid).exists() for pid in pids)
    # First candidate never consumes input. Parent can poll, cancel while
    # this worker is blocked, and keep both prior documents alive.
    time.sleep(30)
if len(pids)==3:
    assert not Path('/proc/'+pids[2]).exists(), 'cancelled child survived'
    if {mode!r}=='timeout':
        time.sleep(30)
    if {mode!r} in ('malformed','truncated'):
        H=struct.Struct('<4sBBBBIIHHI')
        h=sys.stdin.buffer.read(H.size)
        magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(h)
        sys.stdin.buffer.read(n)
        sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch+(1 if {mode!r}=='malformed' else 0),0,300,800*600*4))
        if {mode!r}=='truncated':
            sys.stdout.buffer.write(bytes.fromhex('123456ff'))
            sys.stdout.buffer.flush()
            sys.exit(0)
        sys.stdout.buffer.flush()
        sys.stdin.buffer.read()
        sys.exit(0)
if len(pids)==4:
    assert not Path('/proc/'+pids[3]).exists() or {mode!r} in ('normal','large')
    time.sleep(30)
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
        renderer.chmod(0o755)
        start=time.monotonic()
        html=HTML+b"<!--"+b"x"*(65536-len(HTML)-7)+b"-->" if mode=="large" else HTML
        p=subprocess.run([str(DEMO),"--trusted-local-pending",str(renderer)],input=html,capture_output=True,timeout=25)
        assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
        lines=p.stdout.decode().splitlines()
        pids=log.read_text().splitlines()
        assert len(pids)==5 and len(set(pids))==5 and all(not Path('/proc/'+pid).exists() for pid in pids),(pids,lines)
        assert time.monotonic()-start<(12 if mode=="timeout" else 8), "stalled cancelled/closed candidate blocked host"
        return lines

if __name__=="__main__":
    prefix=[
        "left frame 17 1 1 1 800 600 0 300 1920000 123456ff false",
        "right frame 17 2 1 1 800 600 0 300 1920000 654321ff false",
        "begin started",
        "second rejected invalid-input",
        "sync-second rejected invalid-input",
        "input-busy rejected invalid-input",
        "zero pending",
        "tick pending",
        "right-scroll frame 17 2 1 2 800 600 100 300 1920000 654321ff false",
        "left-scroll frame 17 1 1 2 800 600 100 300 1920000 123456ff false",
        "cancel true",
        "cancel-again false",
        "after-cancel idle",
        "retry started",
    ]
    suffix=["close-pending started","left-closed","right-closed"]
    for mode in ("normal","large"):
        lines=run(mode)
        assert lines==prefix+[
        "retry frame 17 1 3 1 800 600 0 300 1920000 123456ff false",
        "after-retry idle",
        "old-token rejected stale-frame",
    ]+suffix,lines
    for mode in ("malformed","truncated","timeout"):
        lines=run(mode)
        assert lines==prefix+[
        "retry load-failed",
        "after-retry idle",
        "retained frame 17 1 1 3 800 600 0 300 1920000 123456ff false",
    ]+suffix,lines
    print("ok - cooperative polling, peer/current input, cancellation and close reap stalled workers; 64 KiB streamed load, malformed/truncated/timeout rollback")
