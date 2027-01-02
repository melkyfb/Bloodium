#!/usr/bin/env python3
"""Native fleet view suspension and atomic validated resume; local fixtures."""
import subprocess
import tempfile
from pathlib import Path
from embed_integration import HTML, DEMO, RENDERER

def run(mode):
    with tempfile.TemporaryDirectory(prefix="bef-suspend-") as tmp:
        root=Path(tmp)
        log=root/"pids"
        commands=root/"restore-command"
        renderer=root/"renderer"
        renderer.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,struct,time
from pathlib import Path
log=Path({str(log)!r})
pids=log.read_text().splitlines() if log.exists() else []
with log.open('a') as f:f.write(str(os.getpid())+'\\n')
mode={mode!r}
if len(pids)==2:
    assert all(Path('/proc/'+pid).exists() for pid in pids)
    time.sleep(30)
if len(pids)==3:
    assert not Path('/proc/'+pids[0]).exists(), 'suspended old renderer survived'
    assert not Path('/proc/'+pids[2]).exists(), 'suspended candidate survived'
    assert Path('/proc/'+pids[1]).exists(), 'peer renderer was lost'
    if mode=='fresh-fail':
        H=struct.Struct('<4sBBBBIIHHI')
        magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
        sys.stdin.buffer.read(n)
        sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch+1,0,0,800*600*4))
        sys.stdout.buffer.flush()
        sys.stdin.buffer.read()
        sys.exit(0)
    if mode in ('malformed','cancel','repeat','close'):
        H=struct.Struct('<4sBBBBIIHHI')
        magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
        sys.stdin.buffer.read(n)
        sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch,0,300,800*600*4))
        sys.stdout.buffer.write(bytes.fromhex('123456ff')*(800*600))
        sys.stdout.buffer.flush()
        magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
        Path({str(commands)!r}).write_text(str((kind,seq,epoch,x,y)))
        if mode=='malformed':
            sys.stdout.buffer.write(H.pack(b'BLS3',3,4,0,0,seq,epoch+1,0,660,4+x*y*4))
            sys.stdout.buffer.flush()
            sys.stdin.buffer.read()
        else:
            time.sleep(30)
        sys.exit(0)
if len(pids)==4:
    assert not Path('/proc/'+pids[3]).exists(), 'abandoned restoration survived retry'
    assert Path('/proc/'+pids[1]).exists()
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""",encoding="utf-8")
        renderer.chmod(0o755)
        p=subprocess.run([DEMO,"--trusted-local-suspend",renderer,mode],input=HTML,capture_output=True,timeout=30)
        assert p.returncode==0,(mode,p.returncode,p.stdout,p.stderr)
        lines=p.stdout.decode().splitlines()
        pids=log.read_text().splitlines()
        assert len(pids)==(5 if mode in ('malformed','cancel','repeat','fresh-fail') else 4) and len(set(pids))==len(pids),(mode,pids,lines)
        assert all(not Path('/proc/'+pid).exists() for pid in pids),(mode,pids,lines)
        if mode in ('malformed','cancel','repeat','close'):
            assert commands.read_text()=="(6, 2, 3, 320, 240)",(mode,lines)
        return lines

if __name__=="__main__":
    prefix=[
        "never-suspended",
        "left frame 29 1 1 1 800 600 0 300 1920000 123456ff false",
        "right frame 29 2 1 1 800 600 0 300 1920000 654321ff false",
        "resize frame 29 1 1 2 320 240 0 660 307200 123456ff false",
        "scroll frame 29 1 1 3 320 240 100 660 307200 123456ff false",
        "resume-active rejected invalid-input",
        "suspend 29 1 1 3 320 240 100",
        "suspended-idle",
        "old-input rejected no-document",
        "right-scroll frame 29 2 1 2 800 600 100 300 1920000 654321ff false",
        "resume started",
        "input-during-resume rejected no-document",
        "duplicate-load rejected invalid-input",
    ]
    suffix=["old-after-resume rejected stale-frame","resumed-ready","closed"]
    for mode in ("normal","clamp","malformed","cancel","repeat","close"):
        lines=run(mode)
        extra=[]
        if mode=="close":
            assert lines==prefix+["restoration-pending","closed"],(mode,lines)
            continue
        epoch=3
        color="123456ff"
        scroll=100
        maximum=660
        if mode=="clamp":
            color="abcdefff";scroll=40;maximum=40
        if mode=="malformed":
            extra=["resume load-failed","snapshot-retained","retry started"];epoch=4
        if mode=="cancel":
            extra=["restoration-pending","cancel true","cancel-again false","snapshot-retained","retry started"];epoch=4
        if mode=="repeat":
            extra=["restoration-pending","resuspend true","snapshot-retained","retry started"];epoch=4
        assert lines==prefix+extra+[
            f"resume frame 29 1 {epoch} 3 320 240 {scroll} {maximum} 307200 {color} false",
        ]+suffix,(mode,lines)
    lines=run("fresh")
    assert lines==prefix[:-3]+["fresh started","fresh frame 29 1 3 1 800 600 0 0 1920000 abcdefff false"]+suffix,lines
    lines=run("fresh-fail")
    assert lines==prefix[:-3]+["fresh started","fresh load-failed","snapshot-retained"]+prefix[-3:]+[
        "resume frame 29 1 4 3 320 240 100 660 307200 123456ff false",
    ]+suffix,lines
    print("ok - suspended fleet view reaps workers; restored geometry atomic; clamp, malformed/cancel/repeat/close fail closed, fresh load semantics and peer continuity")
