#!/usr/bin/env python3
"""Optional synthetic Linux X11 startup-to-pixel check. Only own windows.
Usage: DISPLAY=:1 python3 tests/desktop_benchmark.py /absolute/old /absolute/new
Includes process launch, pipe input, X11 mapping and polling; not page loading.
"""
import ctypes as C, re, statistics, subprocess, sys, time
from pathlib import Path
x=C.CDLL('libX11.so.6')
x.XOpenDisplay.restype=C.c_void_p
d=x.XOpenDisplay(None);assert d
x.XGetImage.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int];x.XGetImage.restype=C.c_void_p
x.XGetPixel.argtypes=[C.c_void_p,C.c_int,C.c_int];x.XGetPixel.restype=C.c_ulong
x.XDestroyImage.argtypes=[C.c_void_p]
x.XInternAtom.argtypes=[C.c_void_p,C.c_char_p,C.c_int];x.XInternAtom.restype=C.c_ulong
x.XSendEvent.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.c_void_p]
x.XFlush.argtypes=[C.c_void_p]
x.XCloseDisplay.argtypes=[C.c_void_p]
pattern=r'(0x[0-9a-f]+) "HematoBrowser - Bloodium local preview"'
def windows():
    return set(re.findall(pattern,subprocess.check_output(['xwininfo','-root','-tree'],text=True)))
def run(binary):
    old=windows()
    # Different channels and alpha catch swapped RGB order.
    pixels=bytes.fromhex('24356780')*(800*600)
    started=time.perf_counter()
    p=subprocess.Popen([binary,'--trusted-local-rgba'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    try:
        p.stdin.write(pixels);p.stdin.close()
        deadline=started+5
        while time.perf_counter()<deadline:
            if p.poll() is not None:raise RuntimeError(p.stderr.read())
            fresh=windows()-old
            if len(fresh)==1:
                w=int(fresh.pop(),16)
                # Query after first exposure. A tiny known pixel minimizes readback.
                if 'Map State: IsViewable' not in subprocess.check_output(['xwininfo','-id',hex(w)],text=True):
                    time.sleep(.005)
                    continue
                im=x.XGetImage(d,w,100,100,1,1,0xffffffff,2)
                if im:
                    value=x.XGetPixel(im,0,0);x.XDestroyImage(im)
                    if value==0x243567:break
            time.sleep(.005)
        else:raise TimeoutError("first pixel not displayed")
        elapsed=(time.perf_counter()-started)*1000
        e=(C.c_ulong*24)();e[0]=33;e[2]=1;e[3]=d;e[4]=w
        e[5]=x.XInternAtom(d,b'WM_PROTOCOLS',0);e[6]=32;e[7]=x.XInternAtom(d,b'WM_DELETE_WINDOW',0)
        assert x.XSendEvent(d,w,0,0,C.byref(e));x.XFlush(d)
        assert p.wait(timeout=5)==0
        return elapsed
    finally:
        if p.poll() is None:p.terminate();p.wait(timeout=5)
bins=[str(Path(p).resolve()) for p in sys.argv[1:]]
assert bins
try:
    times={b:[] for b in bins}
    for _ in range(5):
        for b in bins:times[b].append(run(b))
    for b,v in times.items():
        print(f'{Path(b).name}: median {statistics.median(v):.2f} ms; samples {[round(i,2) for i in v]}')
finally:x.XCloseDisplay(d)
