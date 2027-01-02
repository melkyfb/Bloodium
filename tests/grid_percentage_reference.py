"""Native CSS Grid concrete geometry, with optional isolated Firefox oracle.
HEADLESS=/absolute/bloodium-headless FIREFOX_REFERENCE=1 python3 -B tests/grid_percentage_reference.py
"""
import os
from pathlib import Path
import subprocess
import tempfile
from text_justify_reference import pixels

W, H = 800, 600
RED, GREEN, BLUE, WHITE = (bytes.fromhex(c) for c in ('ff0000','00aa00','0000ff','ffffff'))
HTML = """<!doctype html><style>
body{margin:0;background:white}
.grid{display:grid;margin-bottom:10px}.grid div{height:20px}
.grid div:nth-child(1){background:red}.grid div:nth-child(2){background:#00aa00}.grid div:nth-child(3){background:blue}
.w3c{width:560px;grid-template-columns:67.143% 25%;grid-column-gap:7.857%}
.mixed{width:400px;grid-template-columns:25% 60px 1fr;gap:5px 5%}
.fixed{width:200px;grid-template-columns:50px 25%;column-gap:20px}
.overflow{width:100px;grid-template-columns:80% 50px 1fr;column-gap:10px}
.service{width:500px;grid-template-columns:52% 41%;gap:7%}
.prices{width:500px;grid-template-columns:40% 54%;gap:6%}
</style><div class="grid w3c"><div></div><div></div></div>
<div class="grid mixed"><div></div><div></div><div></div></div>
<div class="grid fixed"><div></div><div></div></div>
<div class="grid overflow"><div></div><div></div><div></div></div>
<div class="grid service"><div></div><div></div></div>
<div class="grid prices"><div></div><div></div></div>"""

def check(label, path):
    w,h,channels,rows=pixels(path)
    assert (w,h)==(W,H),(w,h)
    samples=[
        ("W3C first",10,10,RED),("W3C first end",374,10,RED),("W3C gap",395,10,WHITE),
        ("W3C second",421,10,GREEN),("W3C second end",558,10,GREEN),("W3C outside",565,10,WHITE),
        ("mixed first",98,40,RED),("mixed gap",110,40,WHITE),("mixed fixed",121,40,GREEN),
        ("mixed fixed end",178,40,GREEN),("mixed second gap",190,40,WHITE),("mixed fraction",201,40,BLUE),
        ("mixed fraction end",398,40,BLUE),("mixed outside",410,40,WHITE),
        ("fixed first",49,70,RED),("fixed gap",60,70,WHITE),("fixed percent",71,70,GREEN),
        ("fixed end",119,70,GREEN),("fixed remainder",140,70,WHITE),
        ("overflow percent",79,100,RED),("overflow gap",85,100,WHITE),
        ("overflow fixed beyond box",135,100,GREEN),("overflow no negative fr",151,100,WHITE),
        ("portfolio service first",259,130,RED),("portfolio service gap",280,130,WHITE),
        ("portfolio service second",296,130,GREEN),("portfolio service end",499,130,GREEN),
        ("portfolio prices first",199,160,RED),("portfolio prices gap",220,160,WHITE),
        ("portfolio prices second",231,160,GREEN),("portfolio prices end",499,160,GREEN),
    ]
    for name,x,y,expected in samples:
        actual=bytes(rows[y][x*channels:x*channels+3])
        assert actual==expected,(label,name,x,y,actual.hex(),expected.hex())
    print(label,f"{len(samples)} grid geometry samples match",flush=True)

def main():
    with tempfile.TemporaryDirectory(prefix='bloodium-grid-percent-') as directory:
        root=Path(directory);html=root/'fixture.html';html.write_text(HTML)
        out=root/'native.png'
        subprocess.run([os.environ.get('HEADLESS') or os.environ['BIN'],'--no-js','--screenshot',str(out),str(html)],check=True,timeout=25)
        check('Bloodium',out)
        if os.environ.get('FIREFOX_REFERENCE')=='1':
            profile=root/'profile';profile.mkdir()
            (profile/'user.js').write_text('user_pref("datareporting.healthreport.uploadEnabled", false);\nuser_pref("toolkit.telemetry.enabled", false);\n')
            ff=root/'firefox.png'
            subprocess.run(['firefox','--headless','--no-remote','--profile',str(profile),'--window-size',f'{W},{H}','--screenshot',str(ff),html.as_uri()],check=True,timeout=60,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            check('Firefox',ff)
if __name__=='__main__':main()
