#!/usr/bin/env python3
"""Exercise the native BEF consumer, including hostile *synthetic* IPC fixtures."""
import os
from pathlib import Path
import subprocess
import resource
import signal
import tempfile

DEMO = Path(os.environ["EMBED_DEMO"]).resolve()
RENDERER = Path(os.environ["SESSION_RENDERER"]).resolve()
HTML = b"""<style>body{margin:0;background:#123456}a{display:block;height:900px;background:#123456}</style>
<a id='link' href='https://example.invalid/'>Trusted fixture link</a>
<script>document.getElementById('link').style.backgroundColor='#ff0000';</script>"""

def run(renderer: Path):
    p = subprocess.run([str(DEMO), "--trusted-local", str(renderer)],
                       input=HTML, capture_output=True, timeout=45)
    assert p.returncode == 0, (p.returncode,p.stdout,p.stderr)
    return p.stdout.decode().splitlines()

def lines_for(mode):
    with tempfile.TemporaryDirectory(prefix="bef-fixture-") as tmp:
        root = Path(tmp)
        log = root / "pids"
        wrapper = root / "renderer"
        # This worker is local synthetic test infrastructure; no product
        # runtime uses Python. The broker clears its environment.
        wrapper.write_text("#!/usr/bin/python3\n" + f"""
import os, sys, struct
from pathlib import Path
log=Path({str(log)!r})
pids=log.read_text().splitlines() if log.exists() else []
with log.open('a') as f:f.write(str(os.getpid())+'\\n')
mode={mode!r}
if mode=='trace' and pids:
    assert Path('/proc/'+pids[0]).exists(), 'old child not alive during replacement validation'
if mode=='replace-fail' and len(pids)==2:
    assert Path('/proc/'+pids[0]).exists() and not Path('/proc/'+pids[1]).exists()
if mode in ('trace','output-failure') or (mode=='replace-fail' and len(pids)!=1) or (mode.startswith('bad-') and pids):
    os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
H=struct.Struct('<4sBBBBIIHHI')
head=sys.stdin.buffer.read(H.size)
magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(head)
sys.stdin.buffer.read(n)
if mode in ('replace-fail','initial-fail'):
    # Invalid candidate epoch. Existing real child should remain usable.
    sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch+1,0,0,800*600*4))
    sys.stdout.buffer.flush()
    sys.stdin.buffer.read()
    sys.exit(0)
# Synthetic valid initial frame, then a malformed second reply.
sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch,0,1000,800*600*4))
sys.stdout.buffer.write(bytes.fromhex('123456ff')*(800*600))
sys.stdout.buffer.flush()
magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
if mode=='bad-epoch':
    epoch+=1
elif mode=='bad-sequence':
    seq+=1
# Malformed width is encoded in body, not an allocation request.
sys.stdout.buffer.write(H.pack(b'BLS3',3,4,0,0,seq,epoch,0,1000,4+x*y*4))
if mode=='bad-size':
    sys.stdout.buffer.write(struct.pack('<HH',x+1,y)+bytes.fromhex('123456ff')*(x*y))
sys.stdout.buffer.flush()
sys.stdin.buffer.read()
""",encoding="utf-8")
        wrapper.chmod(0o755)
        if mode=="output-failure":
            def limit_output():
                # Enough for the empty event, then fail while emitting the
                # first committed frame; keep SIGXFSZ as an ordinary I/O error.
                resource.setrlimit(resource.RLIMIT_FSIZE,(40,40))
                signal.signal(signal.SIGXFSZ,signal.SIG_IGN)
            with (root/"output").open("wb") as sink:
                p=subprocess.run([str(DEMO),"--trusted-local",str(wrapper)],input=HTML,stdout=sink,
                                 stderr=subprocess.PIPE,timeout=45,preexec_fn=limit_output)
            assert p.returncode!=0,"example reported success after output failure"
            lines=[]
        else:
            lines=run(wrapper)
        pids=[int(p) for p in log.read_text().splitlines()]
        assert all(not Path(f"/proc/{pid}").exists() for pid in pids), (mode,pids,lines)
        return lines,pids

if __name__ == "__main__":
    lines,pids=lines_for("trace")
    assert lines == [
        "empty rejected no-document",
        "load frame 1 1 800 600 0 300 1920000 123456ff false",
        "resize frame 1 2 320 240 0 660 307200 123456ff false",
        "stale rejected stale-frame",
        "bounds rejected invalid-input",
        "bad-resize rejected invalid-input",
        "bad-scroll rejected invalid-input",
        "scroll frame 1 3 320 240 100 660 307200 123456ff false",
        "click frame 1 4 320 240 100 660 307200 123456ff true",
        "replace frame 2 1 800 600 0 300 1920000 123456ff false",
        "old-document rejected stale-frame",
        "old-generation rejected stale-frame",
        "retained frame 2 2 800 600 0 300 1920000 123456ff false",
        "closed",
    ],lines
    assert len(pids)==2 and pids[0]!=pids[1]
    print("ok - real BEF consumer correlates frames, suppresses scripts/navigation, bounds input and closes both children")
    lines,pids=lines_for("replace-fail")
    assert "replace load-failed" in lines and "retained frame 1 5 320 240 0 660 307200 123456ff false" in lines,lines
    assert "retry frame 3 1 800 600 0 300 1920000 123456ff false" in lines,lines
    assert "retry-stale rejected stale-frame" in lines and len(pids)==3
    print("ok - rejected replacement preserves active document, reaps candidate and never reuses attempted epoch")
    lines,pids=lines_for("initial-fail")
    assert lines==["empty rejected no-document","load load-failed","closed"] and len(pids)==1,lines
    print("ok - malformed initial load leaves no active document and reaps candidate")
    for mode in ("bad-epoch","bad-sequence","bad-size"):
        lines,pids=lines_for(mode)
        assert "resize renderer-lost" in lines and "after-loss rejected no-document" in lines and lines[-1]=="closed", (mode,lines)
        assert "recover frame 2 1 800 600 0 300 1920000 123456ff false" in lines,lines
        assert "recovery-stale rejected stale-frame" in lines and len(pids)==2
    print("ok - malformed/stale replies retire and reap live child; explicit load recovers with new generation")
    _,pids=lines_for("output-failure")
    assert len(pids)==1
    print("ok - output failure reports failure and consumes the native session")
