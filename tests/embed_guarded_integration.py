#!/usr/bin/env python3
"""Exact-frame guarded starts against two real renderer views."""
import subprocess
import tempfile
from pathlib import Path
from embed_integration import HTML, DEMO, RENDERER

with tempfile.TemporaryDirectory(prefix="bef-guarded-") as tmp:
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
    if len(old) in (1,2): assert Path('/proc/'+old[0]).exists()
    if len(old)==2: assert not Path('/proc/'+old[1]).exists()
    if len(old)>=3: assert all(not Path('/proc/'+pid).exists() for pid in old)
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
        path.chmod(0o755)
        wrappers.append(path)
    p=subprocess.run([DEMO,"--trusted-local-guarded",*wrappers],input=HTML,capture_output=True,timeout=30)
    assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
    lines=p.stdout.decode().splitlines()
    assert lines==[
        "left frame 41 1 1 1 800 600 0 300 1920000 123456ff false",
        "peer frame 41 2 1 1 800 600 0 300 1920000 654321ff false",
        "scrolled frame 41 1 1 2 800 600 100 300 1920000 123456ff false",
        "replaced frame 41 1 3 1 800 600 0 300 1920000 123456ff false",
        "resized frame 41 1 3 2 320 240 0 660 307200 123456ff false",
        "park-token frame 41 1 3 3 320 240 100 660 307200 123456ff false",
        "resumed frame 41 1 5 3 320 240 100 660 307200 123456ff false",
        "peer-still-live frame 41 2 1 2 800 600 100 300 1920000 654321ff false",
        "closed",
    ],lines
    workers={name:(root/(name+".pids")).read_text().splitlines() for name in ("left","peer")}
    assert {k:len(v) for k,v in workers.items()}=={"left":5,"peer":1},workers
    pids=sum(workers.values(),[])
    assert len(set(pids))==len(pids) and all(not Path('/proc/'+pid).exists() for pid in pids),pids
    print("ok - exact-frame guarded load/resume: stale sequence/generation, cross-view, busy/parked and budget denial, cancellation with fresh epochs, six workers reaped")
