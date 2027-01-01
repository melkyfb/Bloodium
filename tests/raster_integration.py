#!/usr/bin/env python3
"""Trusted laboratory raster transport; no GUI or code execution in fixtures."""
import os, struct, subprocess, tempfile
from pathlib import Path
renderer = Path(os.environ['RENDERER']).resolve()
broker = Path(os.environ['BROKER']).resolve()
header = struct.Struct('<4sBBBBIIHHI')
html = b'<style>html,body{margin:0;background:#123456}</style><div style="height:3000px">fixture</div>'
def request(w,h,flags=2):
    return header.pack(b'BLDM',1,1,flags,0,17,22,w,h,len(html))+html
def run(binary,args,data):
    return subprocess.run([str(binary),*args],input=data,capture_output=True,timeout=15)
r=run(renderer,[],request(64,48))
assert r.returncode==0, r.stderr
assert header.unpack_from(r.stdout)==(b'BLDM',1,4,0,0,17,22,64,48,64*48*4)
assert len(r.stdout)==24+64*48*4
assert r.stdout[-4:]==bytes.fromhex('123456ff')
print('ok - clipped RGBA frame, exact dimensions and known color')
for w,h in [(0,48),(801,600),(800,601)]:
    r=run(renderer,[],request(w,h))
    assert r.returncode!=0 and not r.stdout
print('ok - oversized raster dimensions rejected')
r=run(broker,['--trusted-local',str(renderer),'--rgba'],html)
assert r.returncode==0 and len(r.stdout)==800*600*4 and r.stdout[-4:]==bytes.fromhex('123456ff'),r.stderr
print('ok - broker returns validated 800x600 RGBA')

# Test wrong type/size/correlation using a local, synthetic renderer executable.
with tempfile.TemporaryDirectory(prefix='bloodium-raster-fixture-') as tmp:
    f=Path(tmp)/'fake-renderer'
    for label,kind,ident,w,h,size in [('text instead of raster',2,1,0,0,3),('wrong dimensions',4,1,64,48,64*48*4),('stale request',4,2,800,600,800*600*4),('short body',4,1,800,600,800*600*4-1)]:
        f.write_text("#!/usr/bin/python3\nimport sys,struct\nsys.stdin.buffer.read()\nbody=b'x'*"+str(size)+"\nsys.stdout.buffer.write(struct.pack('<4sBBBBIIHHI',b'BLDM',1,"+str(kind)+",0,0,"+str(ident)+",1,"+str(w)+","+str(h)+",len(body))+body)\n")
        f.chmod(0o700)
        r=run(broker,['--trusted-local',str(f),'--rgba'],html)
        assert r.returncode!=0 and not r.stdout,label
        print('ok - broker rejects '+label)
