#!/usr/bin/env python3
"""Budget admission through the native CLI and actual renderer workers."""
import subprocess
import tempfile
from pathlib import Path
from embed_integration import HTML, DEMO, RENDERER

with tempfile.TemporaryDirectory(prefix="bef-budget-") as tmp:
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
if {name!r}=='left' and len(old)>0:
    assert Path('/proc/'+old[0]).exists()
    if len(old)==2: assert not Path('/proc/'+old[1]).exists()
if {name!r}=='peer' and len(old)>0:
    assert not Path('/proc/'+old[0]).exists()
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
        path.chmod(0o755)
        wrappers.append(path)
    p=subprocess.run([DEMO,"--trusted-local-budget",*wrappers],input=HTML,capture_output=True,timeout=30)
    assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
    lines=p.stdout.decode().splitlines()
    assert lines==[
        "left frame 37 1 1 1 800 600 0 300 1920000 123456ff false",
        "scrolled frame 37 1 1 2 800 600 100 300 1920000 123456ff false",
        "peer frame 37 2 1 1 800 600 0 300 1920000 654321ff false",
        "denied-left 1 ready idle idle false 1 254 true 1:2:800:600:100:300:current",
        "peer-resized frame 37 2 1 2 320 240 0 660 307200 654321ff false",
        "peer-scrolled frame 37 2 1 3 320 240 100 660 307200 654321ff false",
        "denied-resume 2 empty idle idle true 0 none false 1:3:320:240:100:660:historical",
        "resumed frame 37 2 2 3 320 240 100 660 307200 654321ff false",
        "preserved frame 37 1 1 3 800 600 100 300 1920000 123456ff false",
        "replacement frame 37 1 3 1 800 600 0 300 1920000 123456ff false",
        "closed",
    ],lines
    workers={name:(root/(name+".pids")).read_text().splitlines() for name in ("left","peer")}
    assert {k:len(v) for k,v in workers.items()}=={"left":3,"peer":2},workers
    pids=sum(workers.values(),[])
    assert len(set(pids))==len(pids) and all(not Path('/proc/'+pid).exists() for pid in pids),pids
    print("ok - explicit worker budget: no-spawn denial, preserved frames and generations, input/candidate ownership, suspend/resume and all children reaped")
