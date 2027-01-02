#!/usr/bin/env python3
"""One-slot local notice API through real anchor hits and malformed IPC."""
import subprocess
import tempfile
from pathlib import Path
from embed_integration import DEMO, RENDERER

HTML=b'''<style>body{margin:0;background:#123456}a{display:block;width:160px;height:40px;background:#123456;color:white}</style>
<a href="about:home">Home</a><a href="about:demo">Demo</a><a href="https://example.invalid/">External</a><a href="file:///private">File</a><a href="javascript:void(0)">Script</a><a href="about:home" target="_blank">New window</a><a href="about:home" download>Download</a>'''
with tempfile.TemporaryDirectory(prefix="bef-notices-") as tmp:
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
    if len(old)==3: assert Path('/proc/'+old[2]).exists()
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
        path.chmod(0o755)
        wrappers.append(path)
    p=subprocess.run([DEMO,"--trusted-local-notices",*wrappers],input=HTML,capture_output=True,timeout=35)
    assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
    lines=p.stdout.decode().splitlines()
    # Actual valid frames are correlated by view, epoch and sequence; old flag remains true.
    def frame(label,view,epoch,seq,blocked):
        return f"{label} frame 47 {view} {epoch} {seq} 800 600 0 0 1920000 123456ff {str(blocked).lower()}"
    expected=[frame("left",1,1,1,False),frame("peer",2,1,1,False),frame("home",1,1,2,True),frame("peer-demo",2,1,2,True)]
    expected.extend(frame("blocked",1,1,i,True) for i in range(3,8))
    expected.extend([
        frame("scroll",1,1,8,False),frame("again",1,1,9,True),
        frame("resumed",1,3,1,False),frame("again2",1,3,2,True),
        frame("replaced",1,4,1,False),frame("outside",1,4,2,False),
        frame("peer-home",2,1,3,True),frame("last-home",1,4,3,True),"closed",
    ])
    assert lines==expected,lines
    workers={name:(root/(name+".pids")).read_text().splitlines() for name in ("left","peer")}
    assert {k:len(v) for k,v in workers.items()}=={"left":4,"peer":1},workers
    pids=sum(workers.values(),[])
    assert len(set(pids))==len(pids) and all(not Path('/proc/'+pid).exists() for pid in pids),pids
    sync=root/"sync"
    sync_pid=root/"sync.pid"
    sync.write_text("#!/usr/bin/python3\n"+f"""
import os
from pathlib import Path
Path({str(sync_pid)!r}).write_text(str(os.getpid()))
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
    sync.chmod(0o755)
    p=subprocess.run([DEMO,"--trusted-local-notice-sync",sync],input=HTML,capture_output=True,timeout=20)
    assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
    assert p.stdout.decode().splitlines()==[
        "sync-load frame 51 1 1 1 800 600 0 0 1920000 123456ff false",
        "sync-home frame 51 1 1 2 800 600 0 0 1920000 123456ff true",
        "sync-demo frame 51 1 1 3 800 600 0 0 1920000 123456ff true",
        "sync-scroll frame 51 1 1 4 800 600 0 0 1920000 123456ff false",
        "closed",
    ],p.stdout
    assert not Path('/proc/'+sync_pid.read_text()).exists()
    for mode in ("load","scroll","href","sequence"):
        path=root/("invalid-"+mode)
        log=root/("invalid-"+mode+".pid")
        path.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,struct
from pathlib import Path
Path({str(log)!r}).write_text(str(os.getpid()))
H=struct.Struct('<4sBBBBIIHHI')
def read():
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
    sys.stdin.buffer.read(n)
    return seq,epoch
def reply(seq,epoch,flag,href=b''):
    px=bytes.fromhex('123456ff')*(800*600)
    sys.stdout.buffer.write(H.pack(b'BLS2' if href else b'BLS1',2 if href else 1,4,flag,0,seq,epoch,0,0,len(px)+len(href)))
    sys.stdout.buffer.write(px+href)
    sys.stdout.buffer.flush()
seq,epoch=read()
mode={mode!r}
reply(seq,epoch,1 if mode=='load' else 0)
if mode!='load':
    seq,epoch=read()
    if mode=='href':reply(seq,epoch,4,b'https://example.invalid/')
    elif mode=='sequence':reply(seq+1,epoch,1)
    else:reply(seq,epoch,1)
sys.stdin.buffer.read()
""",encoding="utf-8")
        path.chmod(0o755)
        p=subprocess.run([DEMO,"--trusted-local-notice-invalid",path,mode],input=HTML,capture_output=True,timeout=20)
        assert p.returncode==0,(mode,p.returncode,p.stdout,p.stderr)
        expected=["load load-failed","closed"] if mode=="load" else ["load frame 49 1 1 1 800 600 0 0 1920000 123456ff false","forged renderer-lost","closed"]
        assert p.stdout.decode().splitlines()==expected,(mode,p.stdout)
        assert not Path('/proc/'+log.read_text()).exists(),mode
print("ok - local navigation notices: real Home/Demo/Blocked click, one-shot/cross-view/stale/lifecycle, no raw href, malformed load/scroll/href/sequence rejected, ten workers reaped (sync and cooperative)")
