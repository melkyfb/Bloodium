#!/usr/bin/env python3
"""Guarded park/close through actual native lifecycle and renderer processes."""
import subprocess
import tempfile
from pathlib import Path
from embed_integration import HTML, DEMO, RENDERER

with tempfile.TemporaryDirectory(prefix="bef-disposal-") as tmp:
    root=Path(tmp)
    wrappers=[]
    for name in ("left","peer"):
        path=root/name
        log=root/(name+".pids")
        path.write_text("#!/usr/bin/python3\n"+f"""
import os
from pathlib import Path
log=Path({str(log)!r})
old=log.read_text().splitlines() if log.exists() else []
with log.open('a') as f:f.write(str(os.getpid())+'\\n')
if {name!r}=='left':
    if len(old)==1: assert Path('/proc/'+old[0]).exists()
    if len(old)==2: assert all(not Path('/proc/'+pid).exists() for pid in old)
if {name!r}=='peer' and old:
    assert all(not Path('/proc/'+pid).exists() for pid in old)
    left=Path({str(root/'left.pids')!r}).read_text().splitlines()
    assert all(not Path('/proc/'+pid).exists() for pid in left)
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
        path.chmod(0o755)
        wrappers.append(path)
    p=subprocess.run([DEMO,"--trusted-local-disposal",*wrappers],input=HTML,capture_output=True,timeout=30)
    assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
    lines=p.stdout.decode().splitlines()
    assert lines==[
        "left frame 43 1 1 1 800 600 0 300 1920000 123456ff false",
        "peer frame 43 2 1 1 800 600 0 300 1920000 654321ff false",
        "scrolled frame 43 1 1 2 800 600 100 300 1920000 123456ff false",
        "parked 1 empty idle idle true 0 none false 1:2:800:600:100:300:historical",
        "resumed frame 43 1 3 2 800 600 100 300 1920000 123456ff false",
        "peer-still-live frame 43 2 1 2 800 600 100 300 1920000 654321ff false",
        "new-peer frame 43 4 1 1 800 600 0 300 1920000 654321ff false",
        "lost 4 lost idle idle false 0 none false 1:1:800:600:0:300:historical",
        "disposed capacity=2 views=0 workers=0 pending=0",
        "closed",
    ],lines
    workers={name:(root/(name+".pids")).read_text().splitlines() for name in ("left","peer")}
    assert {k:len(v) for k,v in workers.items()}=={"left":3,"peer":2},workers
    pids=sum(workers.values(),[])
    assert len(set(pids))==len(pids) and all(not Path('/proc/'+pid).exists() for pid in pids),pids
    print("ok - observation-guarded suspend/close: stale, foreign and busy denied, independent peer live, current/parked/lost/empty cleanup, five workers reaped")
