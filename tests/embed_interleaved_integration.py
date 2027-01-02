#!/usr/bin/env python3
"""Test independent input/candidate transports and atomic publication order."""
import subprocess
import tempfile
from pathlib import Path
from embed_integration import HTML, DEMO, RENDERER

def run(mode):
    with tempfile.TemporaryDirectory(prefix="bef-interleave-") as tmp:
        root=Path(tmp)
        log=root/"pids"
        renderer=root/"renderer"
        renderer.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,struct,time
from pathlib import Path
log=Path({str(log)!r})
pids=log.read_text().splitlines() if log.exists() else []
with log.open('a') as f:f.write(str(os.getpid())+'\\n')
mode={mode!r}
H=struct.Struct('<4sBBBBIIHHI')
if len(pids)==1:
    assert Path('/proc/'+pids[0]).exists(), 'old renderer gone before peer'
if len(pids)==2:
    # Candidate begins before old operation can finish.
    assert all(Path('/proc/'+p).exists() for p in pids)
    if mode=='candidate-fail':
        magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
        sys.stdin.buffer.read(n)
        sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch+1,0,0,800*600*4))
        sys.stdout.buffer.flush()
        sys.stdin.buffer.read()
        sys.exit(0)
    if mode in ('candidate-cancel','close-both'):
        time.sleep(30)
if len(pids)==3:
    # Second replacement only used when superseding the old notification.
    assert not Path('/proc/'+pids[0]).exists()
    assert all(Path('/proc/'+p).exists() for p in pids[1:])
if not pids and mode in ('candidate-first','cancel-notice','second-candidate','input-loss','cancel-input','close-both'):
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
    sys.stdin.buffer.read(n)
    sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch,0,300,800*600*4))
    sys.stdout.buffer.write(bytes.fromhex('123456ff')*(800*600))
    sys.stdout.buffer.flush()
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
    Path({str(root/'old-command')!r}).write_text(str((kind,seq,epoch,x,y)))
    if mode=='input-loss':
        for _ in range(200):
            if len(log.read_text().splitlines())>=3:break
            time.sleep(.01)
        sys.stdout.buffer.write(H.pack(b'BLS3',3,4,0,0,seq+1,epoch,0,660,4+x*y*4))
        sys.stdout.buffer.flush()
        sys.stdin.buffer.read()
        sys.exit(0)
    time.sleep(30)
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
        renderer.chmod(0o755)
        p=subprocess.run([str(DEMO),"--trusted-local-interleaved",str(renderer),mode],input=HTML,capture_output=True,timeout=25)
        assert p.returncode==0,(mode,p.returncode,p.stdout,p.stderr)
        lines=p.stdout.decode().splitlines()
        pids=log.read_text().splitlines()
        assert len(pids)==(4 if mode=="second-candidate" else 3) and len(set(pids))==len(pids)
        assert all(not Path('/proc/'+p).exists() for p in pids),(mode,pids,lines)
        if (root/"old-command").exists():
            assert (root/"old-command").read_text()=="(6, 2, 1, 320, 240)"
        elif mode in ("candidate-first","cancel-notice","second-candidate","input-loss","cancel-input","close-both"):
            assert False,(mode,"old command never reached transport")
        return lines

if __name__=="__main__":
    base=[
        "left frame 17 1 1 1 800 600 0 300 1920000 123456ff false",
        "right frame 17 2 1 1 800 600 0 300 1920000 654321ff false",
    ]
    events=["begin-input started","begin-load started"]
    after=["input-tick pending","load-tick pending",
        "right-scroll frame 17 2 1 2 800 600 100 300 1920000 654321ff false"]
    suffix=["left-closed","right-final frame 17 2 1 3 800 600 0 300 1920000 654321ff false","right-closed"]
    resized="input frame 17 1 1 2 320 240 0 660 307200 123456ff false"
    new="candidate frame 17 1 2 1 800 600 0 300 1920000 abcdefff false"
    next_frame="new-input frame 17 1 2 2 800 600 100 300 1920000 abcdefff false"
    for mode in ("candidate-first","cancel-notice","second-candidate"):
        lines=run(mode)
        extra=[]
        epoch=2
        if mode=="second-candidate":
            extra=["second-candidate started","replaced-again frame 17 1 3 1 800 600 0 300 1920000 abcdefff false"]
            epoch=3
        drain=["discard-notice true","discard-again false"] if mode=="cancel-notice" else ["input rejected stale-frame"]
        assert lines==base+events+after+[new]+extra+[
            "notice-pending true","new-before-drain rejected invalid-input","sync-before-drain rejected invalid-input",
        ]+drain+["input-idle idle","old-token rejected stale-frame",next_frame.replace("17 1 2 2",f"17 1 {epoch} 2")]+suffix,(mode,lines)
    lines=run("input-first")
    assert lines==base+list(reversed(events))+after+[resized,new,"input-idle idle","old-token rejected stale-frame",next_frame]+suffix,lines
    lines=run("candidate-fail")
    assert lines==base+events+after+["candidate load-failed",resized,"load-idle idle","old-current frame 17 1 1 3 320 240 100 660 307200 123456ff false"]+suffix,lines
    lines=run("candidate-cancel")
    assert lines==base+events+after+["cancel-candidate true","cancel-candidate-again false",resized,"load-idle idle","old-current frame 17 1 1 3 320 240 100 660 307200 123456ff false"]+suffix,lines
    lines=run("input-loss")
    assert lines==base+events+after+["input renderer-lost",new,"input-idle idle","old-token rejected stale-frame",next_frame]+suffix,lines
    lines=run("cancel-input")
    assert lines==base+events+after+["cancel-input true","cancel-input-again false",new,"input-idle idle","old-token rejected stale-frame",next_frame]+suffix,lines
    lines=run("close-both")
    assert lines==base+events+after+["both-pending true"]+suffix,lines
    print("ok - interleaved load/input order, superseded completion once, cancellation isolation, failure/close and peer ownership")
