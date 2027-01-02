#!/usr/bin/env python3
"""Native bounded fleet, fair scheduling against stalled workers."""
import subprocess
import tempfile
from pathlib import Path
from embed_integration import HTML, DEMO, RENDERER

def run():
    with tempfile.TemporaryDirectory(prefix="bef-fleet-") as tmp:
        root=Path(tmp)
        wrappers=[]
        for name in ("stalled","peer","other"):
            path=root/name
            log=root/(name+".pids")
            path.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,time,struct
from pathlib import Path
log=Path({str(log)!r})
old=log.read_text().splitlines() if log.exists() else []
with log.open('a') as f:f.write(str(os.getpid())+'\\n')
if {name!r}=='stalled' or ({name!r}=='peer' and len(old)==1):
    time.sleep(30)
if {name!r}=='peer' and len(old)==2:
    H=struct.Struct('<4sBBBBIIHHI')
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
    sys.stdin.buffer.read(n)
    sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch+1,0,0,800*600*4))
    sys.stdout.buffer.flush()
    sys.stdin.buffer.read()
    sys.exit(0)
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
            path.chmod(0o755)
            wrappers.append(path)
        p=subprocess.run([DEMO,"--trusted-local-fleet",*wrappers],input=HTML,capture_output=True,timeout=25)
        assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
        lines=p.stdout.decode().splitlines()
        workers={name:(root/(name+".pids")).read_text().splitlines() for name in ("stalled","peer","other")}
        assert {k:len(v) for k,v in workers.items()}=={"stalled":1,"peer":3,"other":3},(workers,lines)
        all_pids=sum(workers.values(),[])
        assert len(set(all_pids))==len(all_pids) and all(not Path('/proc/'+p).exists() for p in all_pids),workers
        return lines

if __name__=="__main__":
    lines=run()
    prefix=[
        "capacity-rejected",
        "initial-tick 1 load",
        "initial-tick 2 load",
        "initial-tick 3 load",
    ]
    assert lines[:4]==prefix,lines
    assert set(lines[4:6])=={
        "load frame 23 2 1 1 800 600 0 300 1920000 123456ff false",
        "load frame 23 3 1 1 800 600 0 300 1920000 654321ff false",
    },lines
    assert lines[6:11]==[
        "close-stalled true","close-again false","stale-view rejected no-document",
        "reused serial 4","capacity-rejected-again",
    ],lines
    # Four zero-budget visits must alternate between views, and view 2
    # alternates its two independent work channels. Starting cursor
    # depends on which real renderer completed last, not wall-clock luck.
    ticks=lines[11:15]
    assert set(ticks)=={"mixed-tick 2 input","mixed-tick 2 load","mixed-tick 4 load"} and ticks.count("mixed-tick 4 load")==2,ticks
    ids=[x.split()[1] for x in ticks]
    assert all(a!=b for a,b in zip(ids,ids[1:])),ticks
    assert set(lines[15:17])=={
        "load frame 23 4 1 1 800 600 0 300 1920000 abcdefff false",
        "input frame 23 2 1 2 800 600 100 300 1920000 123456ff false",
    },lines
    assert lines[17:]==[
        "cross-reused rejected wrong-view",
        "cancel-peer-candidate true","cancel-peer-again false",
        "failed load-failed",
        "peer-ready",
        "cancel-third-input true","cancel-third-again false","third-lost",
        "fleet-idle",
        "closed",
    ],lines
    print("ok - bounded fair owner: stalled view does not starve peers, channels alternate, slot identity never reused, all workers reaped")
