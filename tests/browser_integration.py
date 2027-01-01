#!/usr/bin/env python3
"""Live X11/XWayland test, opens only this program's own test window."""
import os, subprocess, time, re, ctypes as C
from pathlib import Path
binary = Path(os.environ['BROWSER']).resolve()
def run(args,b):
    return subprocess.run([str(binary),*args],input=b,capture_output=True,timeout=5)
assert run([],b'').returncode!=0
assert run(['--trusted-local-rgba'],b'short').returncode!=0
assert run(['--trusted-local-rgba'],b'x'*(800*600*4+1)).returncode!=0
print('ok - explicit mode and exact pixel size required')
if not os.environ.get('DISPLAY'):
    raise SystemExit('DISPLAY required for actual window test')
pixels = bytes.fromhex('123456ff')*(800*600)
pattern=r'(0x[0-9a-f]+) "HematoBrowser - Bloodium local preview"'
existing=set(re.findall(pattern,subprocess.check_output(['xwininfo','-root','-tree'],text=True)))
p=subprocess.Popen([str(binary),'--trusted-local-rgba'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    p.stdin.write(pixels); p.stdin.close()
    wid=None
    for _ in range(40):
        tree=subprocess.check_output(['xwininfo','-root','-tree'],text=True)
        fresh=set(re.findall(pattern,tree))-existing
        if len(fresh)==1: wid=int(fresh.pop(),16); break
        if p.poll() is not None: raise AssertionError(p.stderr.read())
        time.sleep(.1)
    assert wid is not None
    # XMapWindow is asynchronous; a mapped window ID may be listed before the
    # compositor has made it viewable. Wait before sampling its own drawable.
    for _ in range(40):
        info=subprocess.check_output(['xwininfo','-id',hex(wid)],text=True)
        if 'Map State: IsViewable' in info:break
        time.sleep(.1)
    assert 'Map State: IsViewable' in info
    time.sleep(.2)
    # Read only our own window pixel; X11 screenshot of this surface only.
    x=C.CDLL('libX11.so.6')
    x.XOpenDisplay.restype=C.c_void_p
    d=x.XOpenDisplay(None)
    assert d
    x.XGetImage.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int]
    x.XGetImage.restype=C.c_void_p
    x.XGetPixel.argtypes=[C.c_void_p,C.c_int,C.c_int]; x.XGetPixel.restype=C.c_ulong
    x.XDestroyImage.argtypes=[C.c_void_p]
    x.XCloseDisplay.argtypes=[C.c_void_p]
    for _ in range(20):
        img=x.XGetImage(d,wid,100,100,1,1,0xFFFFFFFF,2)
        assert img
        color=x.XGetPixel(img,0,0); x.XDestroyImage(img)
        if color==0x123456: break
        time.sleep(.1)
    assert color==0x123456,hex(color)
    print('ok - real window rendered expected RGB pixel')
    # Simulate a window-manager close message only to our own test window.
    x.XInternAtom.argtypes=[C.c_void_p,C.c_char_p,C.c_int]; x.XInternAtom.restype=C.c_ulong
    protocols=x.XInternAtom(d,b'WM_PROTOCOLS',0)
    delete=x.XInternAtom(d,b'WM_DELETE_WINDOW',0)
    event=(C.c_ulong*24)()
    event[0]=33; event[2]=1; event[3]=d; event[4]=wid; event[5]=protocols; event[6]=32; event[7]=delete
    x.XSendEvent.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.c_void_p]
    x.XFlush.argtypes=[C.c_void_p]
    assert x.XSendEvent(d,wid,0,0,C.byref(event))
    x.XFlush(d)
    assert p.wait(timeout=5)==0
    x.XCloseDisplay(d)
    print('ok - window manager close exits cleanly')
finally:
    if p.poll() is None: p.terminate()
    p.wait(timeout=5)
