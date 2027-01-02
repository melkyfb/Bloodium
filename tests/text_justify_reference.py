"""Optional, trusted local fixture comparing justified-line color marker geometry.
Run HEADLESS=/absolute/bloodium-headless python3 -B tests/text_justify_reference.py.
No browser/font dependencies enter the product.
"""
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

# Marker words sit in fixed-width atomic inline boxes; distinct colors reveal
# geometry even when the two engines use different fonts.
HTML = """<!doctype html><style>
body{margin:0;background:white}
div{width:120px;font-size:16px;line-height:24px;font-family:monospace;text-align:justify}
span{display:inline-block;width:30px;height:12px;margin:4px 0;overflow:hidden;font-size:8px;line-height:12px}
.red{background-color:#ff0000}.green{background-color:#00ff00}.blue{background-color:#0000ff}
</style><div><span class=red>AAA</span> <span class=green>BBB</span> <span class=blue>CCC</span> <span class=red>DDD</span> <span class=green>EEE</span></div>
<div><span class=red>AAA</span> <span class=blue>BBB</span><br><span class=red>CCC</span> <span class=blue>DDD</span></div>"""

def pixels(path):
    data=path.read_bytes()
    assert data[:8]==b"\x89PNG\r\n\x1a\n"
    i=8
    packed=bytearray()
    while i<len(data):
        n, tag=struct.unpack_from(">I4s",data,i)
        content=data[i+8:i+8+n]
        if tag==b"IHDR":
            w,h,depth,kind,compression,filt,interlace=struct.unpack(">IIBBBBB",content)
            assert depth==8 and kind in (2,6) and compression==0 and filt==0 and interlace==0
            channels=3 if kind==2 else 4
        if tag==b"IDAT":
            packed+=content
        i+=n+12
    raw=zlib.decompress(packed)
    stride=w*channels
    previous=bytearray(stride)
    rows=[]
    def paeth(a,b,c):
        p=a+b-c
        da,db,dc=abs(p-a),abs(p-b),abs(p-c)
        return a if da<=db and da<=dc else (b if db<=dc else c)
    for y in range(h):
        k=y*(stride+1)
        f=raw[k]; row=bytearray(raw[k+1:k+1+stride])
        for j in range(stride):
            a=row[j-channels] if j>=channels else 0
            b=previous[j]
            c=previous[j-channels] if j>=channels else 0
            predictor=(0,a,b,(a+b)//2,paeth(a,b,c))[f]
            row[j]=(row[j]+predictor)&255
        rows.append(row)
        previous=row
    return w,h,channels,rows

def marker_bounds(path):
    w,h,c,rows=pixels(path)
    colors=((255,0,0),(0,255,0),(0,0,255))
    # Inspect every pixel, including the gap between glyphs; tolerate font
    # antialiasing by counting only unmodified background marker pixels.
    bands=[]
    for y in range(h):
        found={tuple(row) for row in (rows[y][x*c:x*c+3] for x in range(min(120,w))) if tuple(row) in colors}
        if not found:
            continue
        if not bands or y>bands[-1][1]+1:
            bands.append([y,y,dict()])
        band=bands[-1]
        band[1]=y
        for color in found:
            hits=[x for x in range(min(120,w)) if tuple(rows[y][x*c:x*c+3])==color]
            a,b=band[2].get(color,(w,-1))
            band[2][color]=(min(a,min(hits)),max(b,max(hits)))
    assert len(bands)==4, (path,bands)
    return [band[2] for band in bands]

if __name__=="__main__":
    exe=Path(os.environ["HEADLESS"]).resolve()
    red,green,blue=(255,0,0),(0,255,0),(0,0,255)
    with tempfile.TemporaryDirectory(prefix="bloodium-justify-") as directory:
        root=Path(directory)
        page=root/"fixture.html"
        page.write_text(HTML,encoding="utf-8")
        ours=root/"bloodium.png"; reference=root/"firefox.png"
        subprocess.run([exe,"--no-js","--screenshot",ours,"--width","300","--height","180",page],check=True,timeout=30)
        (root/"ff-profile").mkdir()
        (root/"ff-profile"/"user.js").write_text('user_pref("datareporting.healthreport.uploadEnabled", false);\nuser_pref("toolkit.telemetry.enabled", false);\nuser_pref("datareporting.policy.dataSubmissionEnabled", false);\n',encoding="utf-8")
        subprocess.run(["firefox","--headless","--no-remote","--profile",str(root/"ff-profile"),"--window-size","300,180","--screenshot",str(reference),page.as_uri()],check=True,timeout=60,stdout=subprocess.DEVNULL,stderr=None)
        for path in (ours,reference):
            bounds=marker_bounds(path)
            print(path.name,bounds)
            assert bounds[0][red][0]==0 and bounds[0][blue][1]>=118, bounds
            assert bounds[0][green][0]>bounds[0][red][1]+1, bounds
            assert bounds[1][red][0]==0 and bounds[1][green][1]<110, bounds
            assert bounds[2][red][0]==0 and bounds[2][blue][1]<110, bounds
            assert bounds[3][red][0]==0 and bounds[3][blue][1]<110, bounds
    print("ok: Bloodium and Firefox agree on justified soft-wrap edges and ragged final/forced lines")
