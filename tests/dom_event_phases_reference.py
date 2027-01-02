"""Trusted local native renderer event dispatch compared with Firefox pixels.
SESSION_RENDERER=/absolute/bloodium-session-renderer FIREFOX_REFERENCE=1 python3 -B tests/dom_event_phases_reference.py
"""
import os
from pathlib import Path
import select
import struct
import subprocess
import tempfile
import time
from text_justify_reference import pixels

W,H=800,600
HEADER=struct.Struct('<4sBBBBIIHHI')
HTML="""<!doctype html><html><head><style>
body{margin:0;background:white}button,.status{display:block;width:100px;height:50px;border:0;padding:0;margin:0;background:#aa0000}button{background:#123456}
</style></head><body><div id=p><button id=b></button><div id=out class=status></div></div><button id=s></button><div id=out2 class=status></div><script>
var b=document.getElementById('b'), p=document.getElementById('p'), out=document.getElementById('out');
var s=document.getElementById('s'), out2=document.getElementById('out2'), trace='', saved=null, n=0;
document.addEventListener('click',function(e){if(e.target===b){trace='D';if(e.eventPhase!==1||e.currentTarget!==document||this!==document)trace+='x';if(saved!==null&&(saved.currentTarget!==null||saved.eventPhase!==0))trace+='x';saved=e;}},true);
p.addEventListener('click',function(e){trace+='P';},{capture:true});
b.addEventListener('click',function(e){trace+='C';e.preventDefault();if(e.defaultPrevented)trace+='x';},{capture:true,once:true,passive:true});
function removed(){trace+='x';}function late(){trace+='L';}function first(){trace+='T';b.removeEventListener('click',removed);b.addEventListener('click',late);}function final(){trace+='F';}
b.addEventListener('click',first);b.addEventListener('click',first);b.addEventListener('click',removed);b.addEventListener('click',final);
p.addEventListener('click',function(e){trace+='B';});
document.addEventListener('click',function(e){if(e.target===b){trace+='E';n++;if(n===1&&trace==='DPCTFBE')out.style.backgroundColor='#00aa00';else if(n===2&&trace==='DPTFLBE')out.style.backgroundColor='#0000aa';else out.style.backgroundColor='#aa0000';}});
s.addEventListener('click',function(e){out2.style.backgroundColor='#00aa00';e.stopImmediatePropagation();});s.addEventListener('click',function(){out2.style.backgroundColor='#aa0000';});
</script></body></html>"""

def read_exact(child,size):
    buf=bytearray();deadline=time.monotonic()+10
    while len(buf)<size:
        left=deadline-time.monotonic();assert left>0 and select.select([child.stdout],[],[],left)[0], 'renderer reply timeout'
        data=os.read(child.stdout.fileno(),size-len(buf));assert data,'renderer closed';buf.extend(data)
    return bytes(buf)

def native():
    child=subprocess.Popen([os.environ['SESSION_RENDERER']],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    def send(kind,req,x=0,y=0,flags=0,body=b''):
        child.stdin.write(HEADER.pack(b'BLS1',1,kind,flags,0,req,7,x,y,len(body))+body);child.stdin.flush()
        h=HEADER.unpack(read_exact(child,HEADER.size));assert h[:7]==(b'BLS1',1,4,0,0,req,7),h
        assert h[-1]==W*H*4,h
        return read_exact(child,h[-1])
    def rgb(buf,x,y):return buf[(y*W+x)*4:(y*W+x)*4+3].hex()
    try:
        first=send(1,1,flags=1,body=HTML.encode());assert rgb(first,50,75)=='aa0000'
        first=send(2,2,50,25);assert rgb(first,50,75)=='00aa00',('first click',rgb(first,50,75))
        second=send(2,3,50,25);assert rgb(second,50,75)=='0000aa',('second click',rgb(second,50,75))
        third=send(2,4,50,125);assert rgb(third,50,175)=='00aa00',('stop immediate',rgb(third,50,175))
        child.stdin.close();assert child.wait(timeout=10)==0
        print('Bloodium: persistent native click paints exact capture/once/passive/dedupe/removal/stopImmediate states',flush=True)
    finally:
        if child.poll() is None:child.kill();child.wait(timeout=5)

def firefox():
    with tempfile.TemporaryDirectory(prefix='bloodium-dom-events-') as d:
        root=Path(d);profile=root/'profile';profile.mkdir()
        (profile/'user.js').write_text('user_pref("datareporting.healthreport.uploadEnabled", false);\nuser_pref("toolkit.telemetry.enabled", false);\n')
        for index,script,checks in [(1,'b.click();',[(50,75,'00aa00')]),(2,'b.click();b.click();s.click();',[(50,75,'0000aa'),(50,175,'00aa00')])]:
            page=root/f'fixture-{index}.html';page.write_text(HTML.replace('</script>',script+'</script>'))
            shot=root/f'firefox-{index}.png'
            subprocess.run(['firefox','--headless','--no-remote','--profile',str(profile),'--window-size',f'{W},{H}','--screenshot',str(shot),page.as_uri()],check=True,timeout=60,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            w,h,c,rows=pixels(shot);assert (w,h)==(W,H)
            for x,y,expected in checks:
                got=bytes(rows[y][x*c:x*c+3]).hex();assert got==expected,(index,x,y,got,expected)
        print('Firefox: same fixture and click sequence produce all three expected pixel states',flush=True)

if __name__=='__main__':
    native()
    if os.environ.get('FIREFOX_REFERENCE')=='1':firefox()
