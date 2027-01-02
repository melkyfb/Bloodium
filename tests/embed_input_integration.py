#!/usr/bin/env python3
"""Cooperative input through native BEF, using only trusted local fixtures."""
import subprocess
import tempfile
from pathlib import Path
from embed_integration import HTML, DEMO, RENDERER

def run(mode):
    with tempfile.TemporaryDirectory(prefix="bef-input-") as tmp:
        root=Path(tmp)
        log=root/"pids"
        commands=root/"commands"
        renderer=root/"renderer"
        renderer.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,struct,time
from pathlib import Path
log=Path({str(log)!r})
pids=log.read_text().splitlines() if log.exists() else []
with log.open('a') as f: f.write(str(os.getpid())+'\\n')
mode={mode!r}
if pids and len(pids)==1:
    assert Path('/proc/'+pids[0]).exists(), 'left closed before peer load'
if len(pids)==2:
    assert not Path('/proc/'+pids[0]).exists(), 'lost renderer survived reload'
    assert Path('/proc/'+pids[1]).exists(), 'peer lost during reload'
if not pids and mode!='normal':
    H=struct.Struct('<4sBBBBIIHHI')
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
    sys.stdin.buffer.read(n)
    sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch,0,300,800*600*4))
    sys.stdout.buffer.write(bytes.fromhex('123456ff')*(800*600))
    sys.stdout.buffer.flush()
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
    Path({str(commands)!r}).write_text(str((kind,seq,epoch,x,y)))
    if mode in ('cancel','timeout'):
        time.sleep(30)
    if mode=='patch':
        sys.stdout.buffer.write(H.pack(b'BLS3',3,4,0,0,seq,epoch,0,660,4+x*y*4))
        sys.stdout.buffer.write(struct.pack('<HH',x,y)+bytes.fromhex('123456ff')*(x*y))
        sys.stdout.buffer.flush()
        magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
        assert kind==7 and seq==3 and y==100
        # Correctly correlated BLS4 header but no band covers exposed rows.
        sys.stdout.buffer.write(H.pack(b'BLS4',4,8,0,0,seq,epoch,100,660,12))
        sys.stdout.buffer.write(struct.pack('<HHIHH',320,240,2,0,0))
        sys.stdout.buffer.flush()
        sys.stdin.buffer.read()
        sys.exit(0)
    # Valid BLS3 viewport header/body dimensions except the chosen fault.
    sys.stdout.buffer.write(H.pack(b'BLS3',3,4,0,0,seq+(mode=='sequence'),epoch+(mode=='epoch'),0,660,4+x*y*4))
    if mode=='truncated':
        sys.stdout.buffer.write(struct.pack('<HH',x,y)+bytes.fromhex('123456ff'))
        sys.stdout.buffer.flush()
        sys.exit(0)
    if mode=='dimensions':
        sys.stdout.buffer.write(struct.pack('<HH',x+1,y)+bytes.fromhex('123456ff')*(x*y))
    sys.stdout.buffer.flush()
    sys.stdin.buffer.read()
    sys.exit(0)
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
        renderer.chmod(0o755)
        arg="--trusted-local-input-cancel" if mode=="cancel" else "--trusted-local-input"
        p=subprocess.run([str(DEMO),arg,str(renderer)],input=HTML,capture_output=True,timeout=25)
        assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
        lines=p.stdout.decode().splitlines()
        pids=log.read_text().splitlines()
        assert len(pids)==(2 if mode=="normal" else 3) and len(set(pids))==len(pids)
        assert all(not Path('/proc/'+pid).exists() for pid in pids),(pids,lines)
        if mode!="normal":
            assert commands.read_text()=="(6, 2, 1, 320, 240)"
        return lines

if __name__=="__main__":
    prefix=[
        "left frame 17 1 1 1 800 600 0 300 1920000 123456ff false",
        "right frame 17 2 1 1 800 600 0 300 1920000 654321ff false",
        "cross rejected wrong-view",
        "bounds rejected invalid-input",
        "resize started",
        "duplicate rejected invalid-input",
        "sync-duplicate rejected invalid-input",
        "sync-load-busy rejected invalid-input",
        "zero pending",
        "tick pending",
        "right-scroll frame 17 2 1 2 800 600 100 300 1920000 654321ff false",
    ]
    suffix=["left-closed","right-final frame 17 2 1 3 800 600 0 300 1920000 654321ff false","right-closed"]
    lines=run("normal")
    assert lines==prefix+[
        "resize frame 17 1 1 2 320 240 0 660 307200 123456ff false",
        "resize-idle idle",
        "stale rejected stale-frame",
        "scroll started",
        "scroll frame 17 1 1 3 320 240 100 660 307200 123456ff false",
        "click started",
        "click frame 17 1 1 4 320 240 100 660 307200 123456ff true",
        "close-pending started",
    ]+suffix,lines
    for mode in ("cancel","epoch","sequence","dimensions","truncated","timeout"):
        lines=run(mode)
        middle=["cancel true","cancel-again false"] if mode=="cancel" else ["resize renderer-lost"]
        assert lines==prefix+middle+[
            "resize-idle idle",
            "after-loss rejected no-document",
            "recover frame 17 1 2 1 800 600 0 300 1920000 123456ff false",
            "old rejected stale-frame",
        ]+suffix,(mode,lines)
    lines=run("patch")
    assert lines==prefix+[
        "resize frame 17 1 1 2 320 240 0 660 307200 123456ff false",
        "resize-idle idle",
        "stale rejected stale-frame",
        "scroll started",
        "scroll renderer-lost",
        "after-loss rejected no-document",
        "recover frame 17 1 2 1 800 600 0 300 1920000 123456ff false",
        "old rejected stale-frame",
    ]+suffix,lines
    print("ok - cooperative resize, scroll, click, peer continuity, fail-closed cancel/reload, malformed/truncated/timeout including forged compact patch, and process ownership")
