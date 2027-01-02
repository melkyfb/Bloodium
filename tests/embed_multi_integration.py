#!/usr/bin/env python3
"""Two-view native BEF fixture with independent renderer ownership."""
import os
from pathlib import Path
import subprocess
import tempfile
import resource
import signal
from embed_integration import HTML, DEMO, RENDERER

def run(mode):
    with tempfile.TemporaryDirectory(prefix="bef-pair-") as tmp:
        root = Path(tmp)
        log = root / "pids"
        renderer = root / "renderer"
        renderer.write_text("#!/usr/bin/python3\n" + f"""
import os, sys, struct
from pathlib import Path
log=Path({str(log)!r})
pids=log.read_text().splitlines() if log.exists() else []
with log.open('a') as f: f.write(str(os.getpid())+'\\n')
mode={mode!r}
if len(pids)==1:
    assert Path('/proc/'+pids[0]).exists(), 'left view closed before right opened'
if len(pids)==2:
    assert all(Path('/proc/'+pid).exists() for pid in pids), 'candidate did not coexist with both views'
if (mode=='rollback' and len(pids)==2) or (mode=='lost' and not pids):
    H=struct.Struct('<4sBBBBIIHHI')
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
    sys.stdin.buffer.read(n)
    if mode=='rollback':
        sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch+1,0,0,800*600*4))
    else:
        sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch,0,300,800*600*4))
        sys.stdout.buffer.write(bytes.fromhex('123456ff')*(800*600))
        sys.stdout.buffer.flush()
        magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
        sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq+1,epoch,0,0,800*600*4))
    sys.stdout.buffer.flush()
    sys.stdin.buffer.read()
    sys.exit(0)
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
        renderer.chmod(0o755)
        if mode=="output-failure":
            def limit_output():
                resource.setrlimit(resource.RLIMIT_FSIZE,(100,100))
                signal.signal(signal.SIGXFSZ,signal.SIG_IGN)
            with (root/"output").open("wb") as sink:
                p=subprocess.run([str(DEMO),"--trusted-local-pair",str(renderer)],input=HTML,stdout=sink,stderr=subprocess.PIPE,timeout=60,preexec_fn=limit_output)
            assert p.returncode!=0, "pair reported success after output failure"
            lines=[]
        else:
            p=subprocess.run([str(DEMO),"--trusted-local-pair",str(renderer)],input=HTML,capture_output=True,timeout=60)
            assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
            lines=p.stdout.decode().splitlines()
        pids=log.read_text().splitlines()
        assert len(set(pids))==len(pids) and all(not Path('/proc/'+pid).exists() for pid in pids),(pids,lines)
        return lines,pids

if __name__=="__main__":
    lines,pids=run("rollback")
    assert lines==[
        "left frame 17 1 1 1 800 600 0 300 1920000 123456ff false",
        "right frame 17 2 1 1 800 600 0 300 1920000 654321ff false",
        "cross-left rejected wrong-view",
        "cross-right rejected wrong-view",
        "right-resize frame 17 2 1 2 320 240 0 660 307200 654321ff false",
        "left-scroll frame 17 1 1 2 800 600 100 300 1920000 123456ff false",
        "left-click frame 17 1 1 3 800 600 100 300 1920000 123456ff true",
        "left-replace load-failed",
        "left-retained frame 17 1 1 4 800 600 0 300 1920000 123456ff false",
        "left-closed",
        "right-scroll frame 17 2 1 3 320 240 100 660 307200 654321ff false",
        "right-closed",
    ], lines
    assert len(pids)==3,pids
    print("ok - two real views reject cross-view input with equal generation/sequence; failed candidate and close leave peer functional")
    lines,pids=run("lost")
    assert lines==[
        "left frame 17 1 1 1 800 600 0 300 1920000 123456ff false",
        "right frame 17 2 1 1 800 600 0 300 1920000 654321ff false",
        "cross-left rejected wrong-view",
        "cross-right rejected wrong-view",
        "right-resize frame 17 2 1 2 320 240 0 660 307200 654321ff false",
        "left-scroll renderer-lost",
        "left-closed",
        "right-scroll frame 17 2 1 3 320 240 100 660 307200 654321ff false",
        "right-closed",
    ],lines
    assert len(pids)==2,pids
    print("ok - malformed live reply reaps only failing view; peer still renders")
    _,pids=run("output-failure")
    assert len(pids)==2,pids
    print("ok - output failure while emitting second view's initial frame reaps both workers")
