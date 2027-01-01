#!/usr/bin/env python3
"""Typed navigation intents from the sandboxed renderer; no actual networking."""
import os, struct, subprocess, time, select
from pathlib import Path
renderer=Path(os.environ['SESSION_RENDERER']).resolve()
H=struct.Struct('<4sBBBBIIHHI');N=800*600*4
html=b'''<style>body{margin:0}a{display:block;width:160px;height:40px;margin:0;background:#226699;color:white}</style><a href="about:home">Home</a><a href="about:demo">Demo</a><a href="https://example.invalid/">Remote</a><a href="file:///etc/passwd">File</a><a href="javascript:alert(1)">Script</a><a href="about:home" target="_blank">New window</a><a href="about:home" download>Download</a><a id="stop" href="about:home">Cancel</a><script>document.getElementById("stop").addEventListener("click",function(e){e.preventDefault();});</script>'''
def message(kind,id,x=0,y=0,flags=0,body=b''):
    return H.pack(b'BLS1',1,kind,flags,0,id,7,x,y,len(body))+body
def read(p,n):
    out=bytearray();deadline=time.monotonic()+8
    while len(out)<n:
        remain=deadline-time.monotonic()
        assert remain>0 and select.select([p.stdout],[],[],remain)[0],'timeout'
        data=os.read(p.stdout.fileno(),n-len(out));assert data,'EOF'
        out.extend(data)
    return bytes(out)
def send(p,data,id,expected):
    p.stdin.write(data);p.stdin.flush()
    head=H.unpack(read(p,H.size))
    assert head[:7]==(b'BLS1',1,4,expected,0,id,7),head
    assert head[-1]==N
    read(p,N)
def exercise(js):
    p=subprocess.Popen([str(renderer)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        send(p,message(1,1,flags=int(js),body=html),1,0)
        # Actual layout boxes have y=0,40,...; click the midpoint of each.
        for i,flag in enumerate([1,2,3,3,3,3,3,0 if js else 1]):
            send(p,message(2,i+2,80,20+i*40),i+2,flag)
        # Scroll must never carry navigation intent.
        send(p,message(3,10,y=200),10,0)
        p.stdin.close();assert p.wait(timeout=5)==0
    finally:
        if p.poll() is None:p.kill()
        p.wait(timeout=5)
exercise(True)
print('ok - two registered destinations, blocked external/file/script/download/new-window, preventDefault')
exercise(False)
print('ok - links still navigate with JavaScript disabled; scroll emits no navigation')
