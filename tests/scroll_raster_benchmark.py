#!/usr/bin/env python3
"""Compare two native renderer builds, including exact RGBA and IPC latency.

The first synthetic fixture is self-contained. Optional captured public
document bundles are read locally; no network or browser session is used.
"""
import argparse, json, os, select, struct, subprocess, statistics, time, sys
from pathlib import Path
H=struct.Struct('<4sBBBBIIHHI')
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--baseline",type=Path,required=True)
parser.add_argument("--candidate",type=Path,required=True)
parser.add_argument("--bundle",type=Path,action="append",default=[])
parser.add_argument("--sweep",action="store_true",help="also compare deep scroll offsets, jumps, clamping and reverse motion")
args=parser.parse_args()
old=args.baseline.resolve()
new=args.candidate.resolve()
def packet(kind,id,epoch=17,x=0,y=0,flags=0,body=b'',version=1):
    return H.pack(b'BLS'+str(version).encode(),version,kind,flags,0,id,epoch,x,y,len(body))+body
def read_exact(p,n):
    data=bytearray()
    deadline=time.monotonic()+15
    while len(data)<n:
        left=deadline-time.monotonic()
        assert left>0 and select.select([p.stdout],[],[],left)[0], "renderer response timed out"
        part=os.read(p.stdout.fileno(),n-len(data))
        assert part, "renderer closed response"
        data.extend(part)
    return bytes(data)

def sequence(binary,load,w,h,offsets):
    p=subprocess.Popen([str(binary)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    frames=[];times=[];actual=[]
    def exchange(raw,id,ver):
        start=time.perf_counter();p.stdin.write(raw);p.stdin.flush()
        header=read_exact(p,H.size)
        head=H.unpack(header)
        assert head[:7]==(b'BLS'+str(ver).encode(),ver,4,0,0,id,17),head
        assert head[-1] == (w*h*4+4 if ver==3 else 800*600*4), head
        data=read_exact(p,head[-1])
        if ver==3:assert struct.unpack('<HH',data[:4])==(w,h);data=data[4:]
        return data,(time.perf_counter()-start)*1000,head[7],head[8]
    try:
        _,_,_,maximum=exchange(load,1,1)
        id=1
        if (w,h)!=(800,600):
            id+=1;_,_,_,maximum=exchange(packet(6,id,x=w,y=h,version=3),id,3)
        ver=3 if id==2 else 1
        for offset in offsets:
            id+=1
            data,t,a,m=exchange(packet(3,id,y=offset,version=ver),id,ver)
            assert len(data)==w*h*4
            frames.append(data);times.append(t);actual.append(a)
        p.stdin.close();assert p.wait(timeout=5)==0
        return frames,times,actual,maximum
    finally:
        if p.poll() is None:p.kill()
        p.wait()
def public(f):
    b=json.loads(f.read_text());doc={'html':b['html'],'styles':b.get('styles',[])}
    for k in ('images','fonts'):
        if b.get(k):doc[k]=b[k]
    raw=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode()
    return H.pack(b'BLS2',2,1,3,0,1,17,0,0,len(raw))+b''.join(H.pack(b'BLS2',2,5,0,0,1,17,i,0,len(c))+c for i,c in enumerate(raw[k:k+4072] for k in range(0,len(raw),4072)))
html=('<style>html,body{margin:0;background:#fff}article{height:500px;background:linear-gradient(120deg,#234567,#deedff);border:2px solid #223344;border-radius:15px;overflow:hidden}p{margin:12px;font-size:24px;color:#992c56;line-height:1.4}</style>'+'<article><p>Scrolling fixture: fractional line heights, gradients, text and rounded corners.</p></article>'*10).encode()
cases=[('synthetic',packet(1,1,body=html),1600,900)]
fractional=("<style>body{margin:0;background:#eee}div{overflow:hidden;border:0.7px solid #334455;border-radius:7.3px;background:linear-gradient(37deg,#ffaa99,#123456);font:17.3px monospace;line-height:1.19}</style>"+"".join(f"<div style='height:{height}px;margin-top:{margin}px'>Boundary samples ABC DEF</div>" for height,margin in [("111.999999999999","0.000000000001"),("113.000000000001","0.999999999999"),("117.3333333333","1.000000000001"),("119.375","0.125"),("123.625","0.375"),("136.1","0.2"),("173.3","0.7"),("175","1.75"),("181.2","2.3"),("199.9","0.1")])).encode()
cases.append(('fractional',packet(1,1,body=fractional),800,600))
for f in args.bundle:
    for w,h in [(800,600),(1600,900)]:
        cases.append((f.name,public(f),w,h))
offsets=[40,80,120,160,120,80,40,0,301,302,280]
if args.sweep: offsets += [600,601,640,800,1200,1240,1280,1800,1840,2500,2540,3000,3040,4000,4040,5000,5040,6000,6040,16384,16383,0]
for name,load,w,h in cases:
    a,ta,oa,maxa=sequence(old,load,w,h,offsets)
    b,tb,ob,maxb=sequence(new,load,w,h,offsets)
    assert oa==ob and maxa==maxb,(name,oa,ob,maxa,maxb)
    for i,(p,q) in enumerate(zip(a,b)):
        if p!=q:
            mismatch=sum(p[j:j+4]!=q[j:j+4] for j in range(0,len(p),4))
            first=next(j//4 for j in range(0,len(p),4) if p[j:j+4]!=q[j:j+4]);print('MISMATCH',name,w,h,oa[i],mismatch,(first%w,first//w));sys.exit(1)
    print(f'{name} {w}x{h}: {len(a)} byte-identical frames; median {statistics.median(ta):.2f}ms -> {statistics.median(tb):.2f}ms; max_scroll={maxa}',flush=True)
