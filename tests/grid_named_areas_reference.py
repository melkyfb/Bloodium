"""Native named grid layout with an optional isolated Firefox pixel oracle.
HEADLESS=/absolute/bloodium-headless FIREFOX_REFERENCE=1 python3 -B tests/grid_named_areas_reference.py
"""
import os
from pathlib import Path
import subprocess
import tempfile
from text_justify_reference import pixels

W,H=800,600
RED,GREEN,BLUE,WHITE,YELLOW=(bytes.fromhex(c) for c in ('ff0000','00aa00','0000ff','ffffff','ffff00'))
HTML="""<!doctype html><style>
body{margin:0;background:white}.g{display:grid;width:300px;grid-template-columns:100px 1fr;gap:10px;margin-bottom:10px}.g div{height:20px}
.one{grid-template-areas:'head head' 'side main'}
.two{grid-template-areas:'side .' 'side main'}.two .side{height:50px}
.three{width:200px;grid-template-columns:none;grid-template-areas:'left right';grid-template-areas:'x x' 'x .'}
.four{grid-template-areas:'left right';grid-template-areas:none}
.h{grid-area:head;background:red}.m{grid-area:main;background:#00aa00}.side{grid-area:side;background:blue}.a{background:yellow}.last{background:red}
.l{grid-area:left;background:red}.r{grid-area:right;background:#00aa00}.four .l,.four .r{grid-area:auto}
</style><div class="g one"><div class=a></div><div class=m></div><div class=h></div><div class=side></div></div>
<div class="g two"><div class=a></div><div class=side></div><div class="side last"></div><div class=m></div></div>
<div class="g three"><div class=r></div><div class=l></div></div>
<div class="g four"><div class=r></div><div class=l></div></div>"""

def check(label,path):
    w,h,c,rows=pixels(path)
    assert (w,h)==(W,H)
    samples=[
        ('header starts',10,10,RED),('header crosses columns',105,10,RED),('header ends',299,10,RED),
        ('explicit second row side',99,40,BLUE),('column gap',105,40,WHITE),('explicit second row main',110,40,GREEN),('main right',299,40,GREEN),
        ('auto third row',20,70,YELLOW),('auto does not fill right',115,70,WHITE),
        ('row overlap painted last',10,100,RED),('auto fills unoccupied hole',150,100,YELLOW),('gap outside span',105,115,WHITE),
        ('vertical span crosses gap',10,115,RED),('span ends',99,139,RED),('main second row',120,130,GREEN),
        ('template-only implicit left',10,160,RED),('implicit left edge',94,160,RED),('implicit gap',100,160,WHITE),('implicit right',105,160,GREEN),('implicit right end',199,160,GREEN),
        ('none resets to source order',10,190,GREEN),('none second column',120,190,RED),
    ]
    for name,x,y,expected in samples:
        actual=bytes(rows[y][x*c:x*c+3]);assert actual==expected,(label,name,x,y,actual.hex(),expected.hex())
    print(label,f"{len(samples)} named grid geometry samples match",flush=True)

def main():
    with tempfile.TemporaryDirectory(prefix='bloodium-grid-names-') as d:
        root=Path(d);html=root/'fixture.html';html.write_text(HTML);out=root/'native.png'
        subprocess.run([os.environ.get('HEADLESS') or os.environ['BIN'],'--no-js','--screenshot',str(out),str(html)],check=True,timeout=25)
        check('Bloodium',out)
        if os.environ.get('FIREFOX_REFERENCE')=='1':
            profile=root/'profile';profile.mkdir()
            (profile/'user.js').write_text('user_pref("datareporting.healthreport.uploadEnabled", false);\nuser_pref("toolkit.telemetry.enabled", false);\n')
            ff=root/'firefox.png'
            subprocess.run(['firefox','--headless','--no-remote','--profile',str(profile),'--window-size',f'{W},{H}','--screenshot',str(ff),html.as_uri()],check=True,timeout=60,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            check('Firefox',ff)
if __name__=='__main__':main()
