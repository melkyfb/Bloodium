#!/usr/bin/env python3
"""Native metadata inventory across cooperative view states."""
import subprocess
import tempfile
from pathlib import Path
from embed_integration import HTML, DEMO, RENDERER

def run():
    with tempfile.TemporaryDirectory(prefix="bef-snapshot-") as tmp:
        root=Path(tmp)
        wrappers=[]
        for name in ("left","peer"):
            path=root/name
            log=root/(name+".pids")
            path.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,struct,time
from pathlib import Path
log=Path({str(log)!r})
old=log.read_text().splitlines() if log.exists() else []
with log.open('a') as f:f.write(str(os.getpid())+'\\n')
if {name!r}=='left':
    if len(old)==1: assert Path('/proc/'+old[0]).exists()
    if len(old)==2: assert all(not Path('/proc/'+p).exists() for p in old)
    if len(old)==3: assert not Path('/proc/'+old[2]).exists()
    if len(old) in (0,2):
        H=struct.Struct('<4sBBBBIIHHI')
        magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
        sys.stdin.buffer.read(n)
        sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch,0,300,800*600*4))
        sys.stdout.buffer.write(bytes.fromhex('123456ff')*(800*600))
        sys.stdout.buffer.flush()
        magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
        cmd=Path({str(root)!r})/('command'+str(len(old)))
        cmd.write_text(str((kind,seq,epoch,x,y)))
        time.sleep(30)
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
            path.chmod(0o755)
            wrappers.append(path)
        p=subprocess.run([DEMO,"--trusted-local-snapshot",*wrappers],input=HTML,capture_output=True,timeout=25)
        assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
        lines=p.stdout.decode().splitlines()
        workers={name:(root/(name+".pids")).read_text().splitlines() for name in ("left","peer")}
        assert {k:len(v) for k,v in workers.items()}=={"left":4,"peer":1},(workers,lines)
        pids=sum(workers.values(),[])
        assert len(set(pids))==len(pids) and all(not Path('/proc/'+pid).exists() for pid in pids)
        assert (root/"command0").read_text()=="(6, 2, 1, 320, 240)"
        assert (root/"command2").read_text()=="(6, 2, 3, 320, 240)"
        return lines

if __name__=="__main__":
    lines=run()
    # Independent completion arrival order is not a scheduler guarantee.
    prefix=[
        "empty 1 empty idle idle false 0 none false none",
        "empty-fleet capacity=2 views=2 workers=0 pending=0",
        "candidate 1 empty candidate idle false 1 none false none",
        "candidate-fleet capacity=2 views=2 workers=2 pending=2",
        "initial-tick 1 load","initial-tick 2 load",
    ]
    assert lines[:6]==prefix,lines
    assert set(lines[6:8])=={
        "initial frame 31 1 1 1 800 600 0 300 1920000 123456ff false",
        "initial frame 31 2 1 1 800 600 0 300 1920000 654321ff false",
    },lines
    assert lines[8:]==[
        "ready 1 ready idle idle false 1 255 true 1:1:800:600:0:300:current",
        "ready-fleet capacity=2 views=2 workers=2 pending=0",
        "input 1 ready idle inflight false 1 none false 1:1:800:600:0:300:current",
        "interleaved 1 ready candidate inflight false 2 none false 1:1:800:600:0:300:current",
        "busy-fleet capacity=2 views=2 workers=3 pending=2",
        "replacement frame 31 1 2 1 800 600 0 300 1920000 123456ff false",
        "superseded 1 ready idle superseded false 1 255 false 2:1:800:600:0:300:current",
        "superseded-fleet capacity=2 views=2 workers=2 pending=1",
        "notification rejected stale-frame",
        "drained 1 ready idle idle false 1 255 true 2:1:800:600:0:300:current",
        "resize frame 31 1 2 2 320 240 0 660 307200 123456ff false",
        "scroll frame 31 1 2 3 320 240 100 660 307200 123456ff false",
        "scrolled 1 ready idle idle false 1 253 true 2:3:320:240:100:660:current",
        "parked 1 empty idle idle true 0 none false 2:3:320:240:100:660:historical",
        "parked-fleet capacity=2 views=2 workers=1 pending=0",
        "resume-candidate 1 empty resume-candidate idle true 1 none false 2:3:320:240:100:660:historical",
        "restoring 1 empty restoring idle true 1 none false 2:3:320:240:100:660:historical",
        "cancelled 1 empty idle idle true 0 none false 2:3:320:240:100:660:historical",
        "resumed frame 31 1 4 3 320 240 100 660 307200 123456ff false",
        "resumed 1 ready idle idle false 1 253 true 4:3:320:240:100:660:current",
        "quota-exhausted 1 ready idle idle false 1 0 false 4:256:320:240:100:660:current",
        "quota-input rejected message-limit",
        "lost-peer 2 lost idle idle false 0 none false 1:1:800:600:0:300:historical",
        "closed-fleet capacity=2 views=1 workers=0 pending=0",
        "reopened 3 empty idle idle false 0 none false none",
        "reopened-fleet capacity=2 views=2 workers=0 pending=0",
        "old-snapshot 1 ready idle idle false 1 255 true 1:1:800:600:0:300:current",
        "old-inventory capacity=2 views=2 workers=2 pending=0",
        "closed",
    ],lines
    print("ok - read-only view/fleet inventory: current/history, load/input phases, quota and owned handles, stable snapshots, no poll side effects, stale slots omitted")
