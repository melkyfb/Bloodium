#!/usr/bin/env python3
"""Synthetic GUI acquisition or optional real public smoke. Only the new test window is targeted."""
import ctypes as C, os, re, struct, subprocess, time, tempfile
from pathlib import Path
browser=Path(os.environ['BROWSER']).resolve()
renderer=Path(os.environ['SESSION_RENDERER']).resolve()
real=os.getenv('REAL_WEB_SMOKE')=='1'
pattern=r'(0x[0-9a-f]+) "HematoBrowser - Bloodium HTTPS laboratory"'
def windows():
    return set(re.findall(pattern,subprocess.check_output(['xwininfo','-root','-tree'],text=True)))
old=windows()
tmp=tempfile.TemporaryDirectory(prefix='bloodium-web-gui-')
log=Path(tmp.name)/'calls';worker=Path(tmp.name)/'network'
worker.write_text(f"""#!/usr/bin/python3
import json,sys
from pathlib import Path
url=sys.argv[2]
with Path({str(log)!r}).open('a') as f:f.write(url+'\\n')
result={{'url':url,'html':'<style>html,body{{background:#234567;margin:0}}</style><p>Safe</p><script>document.body.style.background="#ff0000";</script>','status':200,'redirects':0}}
if url.endswith('/start'):result.update(url='https://example.com/final',redirects=1)
if url.endswith('/bad'):result.update(url='https://other.example/')
sys.stdout.write(json.dumps(result,separators=(',',':')))
""")
worker.chmod(0o700)
network=Path(os.environ['NETWORK']).resolve() if real else worker
p=subprocess.Popen([str(browser),'--experimental-web-ui',str(renderer),str(network)],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    for _ in range(100):
        fresh=windows()-old
        if len(fresh)==1:break
        if p.poll() is not None:raise AssertionError(p.stderr.read())
        time.sleep(.1)
    assert len(fresh)==1
    w=int(fresh.pop(),16)
    x=C.CDLL('libX11.so.6')
    x.XOpenDisplay.restype=C.c_void_p;d=x.XOpenDisplay(None);assert d
    x.XGetImage.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int];x.XGetImage.restype=C.c_void_p
    x.XGetPixel.argtypes=[C.c_void_p,C.c_int,C.c_int];x.XGetPixel.restype=C.c_ulong
    x.XDestroyImage.argtypes=[C.c_void_p]
    x.XSendEvent.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.c_void_p]
    x.XFlush.argtypes=[C.c_void_p]
    x.XKeysymToKeycode.argtypes=[C.c_void_p,C.c_ulong];x.XKeysymToKeycode.restype=C.c_uint
    x.XInternAtom.argtypes=[C.c_void_p,C.c_char_p,C.c_int];x.XInternAtom.restype=C.c_ulong
    x.XCloseDisplay.argtypes=[C.c_void_p]
    def wait_color(expected):
        for _ in range(200):
            img=x.XGetImage(d,w,700,140,1,1,0xffffffff,2);assert img
            actual=x.XGetPixel(img,0,0);x.XDestroyImage(img)
            if actual==expected:return
            time.sleep(.1)
        raise AssertionError(f'expected {expected:06x}, got {actual:06x}')
    def event(kind,mask,px=0,py=0,key=0,shift=0):
        e=bytearray(192);struct.pack_into('<i',e,0,kind);struct.pack_into('<Q',e,24,d);struct.pack_into('<Q',e,32,w)
        struct.pack_into('<ii',e,64,px,py);struct.pack_into('<IIi',e,80,shift,key,1)
        buf=(C.c_ubyte*192).from_buffer(e);assert x.XSendEvent(d,w,0,mask,C.byref(buf));x.XFlush(d)
    def click(px,py=20):event(4,4,px,py,1)
    def key(k,shift=0):event(2,1,key=x.XKeysymToKeycode(d,k),shift=shift)
    def address(value):
        click(330)
        for c in value:
            if c==':':key(ord(';'),1)
            else:key(ord(c))
        key(0xff0d)
    def calls():
        return log.read_text().splitlines() if log.exists() else []
    def wait_calls(n):
        for _ in range(100):
            if len(calls())>=n:return
            time.sleep(.1)
        raise AssertionError(calls())
    wait_color(0x1d3557)
    address('https://example.com/' if real else 'https://example.com/start')
    if real:
        wait_color(0xffffff)
        print('ok - actual public HTTPS rendered in isolated GUI')
    else:
        wait_color(0x234567)
        assert calls()==['https://example.com/start']
        print('ok - GUI acquires HTTPS through dedicated worker and renders with remote JS off')
        click(150);wait_calls(2);wait_color(0x234567)
        assert calls()[-1]=='https://example.com/final'
        print('ok - reload uses validated final redirected address')
        address('https://example.com/bad');wait_calls(3);time.sleep(.25);wait_color(0x234567)
        address('http://example.com/');time.sleep(.25);assert len(calls())==3
        print('ok - invalid or forged navigation preserves the displayed document')
        click(25);wait_color(0x1d3557)
        click(85);wait_color(0x234567);assert calls()[-1]=='https://example.com/final'
        print('ok - history restores the verified HTTPS address')
    protocols=x.XInternAtom(d,b'WM_PROTOCOLS',0);delete=x.XInternAtom(d,b'WM_DELETE_WINDOW',0)
    e=(C.c_ulong*24)();e[0]=33;e[2]=1;e[3]=d;e[4]=w;e[5]=protocols;e[6]=32;e[7]=delete
    assert x.XSendEvent(d,w,0,0,C.byref(e));x.XFlush(d)
    assert p.wait(timeout=5)==0
    x.XCloseDisplay(d)
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5);tmp.cleanup()
