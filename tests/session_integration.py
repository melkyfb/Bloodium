#!/usr/bin/env python3
"""Persistent trusted-local session; every input and output is a bounded frame."""
import os, struct, subprocess, select, time, json, base64
from pathlib import Path
renderer=Path(os.environ['SESSION_RENDERER']).resolve()
H=struct.Struct('<4sBBBBIIHHI')
W=800;HEIGHT=600;N=W*HEIGHT*4
html=b'''<!doctype html><html><head><style>body{margin:0;background:#111111}button{display:block;width:100px;height:80px;background:#123456;border:0}div{height:1300px;background:#fedcba}</style></head><body><button id="b"></button><div></div><script>var n=0;var b=document.getElementById("b");b.addEventListener("click",function(){n++;if(n==1){b.style.backgroundColor="#aa3300";}else{b.style.backgroundColor="#0033aa";}});</script></body></html>'''
def frame(kind,id,epoch,x=0,y=0,flags=0,body=b''):
    return H.pack(b'BLS1',1,kind,flags,0,id,epoch,x,y,len(body))+body
def read_exact(p,n):
    out=bytearray();deadline=time.monotonic()+8
    while len(out)<n:
        timeout=deadline-time.monotonic()
        assert timeout>0 and select.select([p.stdout],[],[],timeout)[0], 'response timed out'
        data=os.read(p.stdout.fileno(), n-len(out))
        assert data,'unexpected EOF'
        out+=data
    return bytes(out)
def reply(p,id,epoch):
    head=H.unpack(read_exact(p,H.size))
    assert head[:7]==(b'BLS1',1,4,0,0,id,epoch),head
    assert head[-1]==N
    assert 0<=head[7]<=head[8]<=16384
    return head[7],head[8],read_exact(p,N)
def send(p,data):
    p.stdin.write(data);p.stdin.flush()
def rgb(px,x,y):return px[(y*W+x)*4:(y*W+x)*4+3].hex()
def start():return subprocess.Popen([str(renderer)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def stop(p):
    if p.poll() is None:p.kill()
    p.wait(timeout=5)
p=start()
try:
    send(p,frame(1,1,7,flags=1,body=html))
    off,maximum,pixels=reply(p,1,7)
    assert off==0 and maximum>600
    assert rgb(pixels,80,55)=='123456',rgb(pixels,80,55)
    pid=p.pid
    send(p,frame(2,2,7,80,55))
    _,_,pixels=reply(p,2,7);assert rgb(pixels,80,55)=='aa3300',rgb(pixels,80,55)
    send(p,frame(2,3,7,80,55))
    _,_,pixels=reply(p,3,7);assert rgb(pixels,80,55)=='0033aa',rgb(pixels,80,55)
    assert p.pid==pid and p.poll() is None
    print('ok - persistent JavaScript event state across clicks')
    send(p,frame(3,4,7,y=500))
    off,_,pixels=reply(p,4,7);assert off==500 and rgb(pixels,80,55)=='fedcba'
    send(p,frame(3,5,7,y=16384))
    off,maximum,pixels=reply(p,5,7);assert off==maximum
    send(p,frame(3,6,7,y=0))
    off,_,pixels=reply(p,6,7);assert off==0 and rgb(pixels,80,55)=='0033aa'
    print('ok - clamped scrolling without resetting script state')
    send(p,frame(2,7,8,80,55)) # wrong epoch
    assert p.wait(timeout=5)!=0 and not p.stdout.read()
    print('ok - stale epoch rejected; child exits fail-closed')
finally:stop(p)
p=start()
try:
    send(p,frame(1,1,7,body=html))
    _,_,pixels=reply(p,1,7)
    send(p,frame(2,2,7,80,55))
    _,_,pixels=reply(p,2,7);assert rgb(pixels,80,55)=='123456'
    p.stdin.close();assert p.wait(timeout=5)==0
    print('ok - scripts disabled by default; EOF shuts down cleanly')
finally:stop(p)
for bad in [frame(2,1,7,80,55),frame(1,1,0,body=html),frame(1,1,7,flags=2,body=html),frame(1,1,7,body=b'\xff')]:
    p=start()
    try:
        send(p,bad);p.stdin.close();assert p.wait(timeout=5)!=0 and not p.stdout.read()
    finally:stop(p)
print('ok - rejects invalid initial messages')
# Confirm independent kernel boundary is installed before input and closes extra handles.
extra_r,extra_w=os.pipe()
p=subprocess.Popen([str(renderer)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(extra_r,))
os.close(extra_r);os.close(extra_w)
try:
    own_filters=int(next(v.split(':')[1] for v in Path('/proc/self/status').read_text().splitlines() if v.startswith('Seccomp_filters:')))
    for _ in range(100):
        st=dict(v.split(':',1) for v in Path(f'/proc/{p.pid}/status').read_text().splitlines() if ':' in v)
        if int(st.get('Seccomp_filters','0'))>own_filters and st['NoNewPrivs'].strip()=='1':break
        time.sleep(.02)
    assert int(st['Seccomp_filters'])>own_filters and st['NoNewPrivs'].strip()=='1'
    assert set(os.listdir(f'/proc/{p.pid}/fd'))=={'0','1','2'}
    limits=Path(f'/proc/{p.pid}/limits').read_text()
    assert next(l[len('Max cpu time'):].split()[:2] for l in limits.splitlines() if l.startswith('Max cpu time'))==['15','15']
    assert next(l[len('Max address space'):].split()[:2] for l in limits.splitlines() if l.startswith('Max address space'))==['536870912','536870912']
    assert next(l[len('Max core file size'):].split()[:2] for l in limits.splitlines() if l.startswith('Max core file size'))==['0','0']
    print('ok - persistent renderer installs seccomp, quotas and FD closure before input')
finally:stop(p)
# A duplicate ID and a malformed/partial command cannot be accepted after loading.
for command in [frame(2,1,9,80,55),frame(2,2,9,800,55),frame(3,2,9,y=16385),frame(2,2,9,80,55)[:-1]]:
    p=start()
    try:
        send(p,frame(1,1,9,body=html));reply(p,1,9)
        send(p,command);p.stdin.close()
        assert p.wait(timeout=5)!=0 and not p.stdout.read()
    finally:stop(p)
print('ok - replay, out-of-viewport click, oversized scroll and partial command rejected')

# BLS2: a length-bearing static load followed by exact correlated chunks.
CAP=65536
CHUNK=4072
def stream_head(kind,epoch,index,size,flags=0):
    return H.pack(b'BLS2',2,kind,flags,0,1,epoch,index,0,size)
def stream_load(body,epoch=21,flags=0):
    return stream_head(1,epoch,0,len(body),flags=flags)+b''.join(
        stream_head(5,epoch,i,len(body[pos:pos+CHUNK]))+body[pos:pos+CHUNK]
        for i,pos in enumerate(range(0,len(body),CHUNK)))
prefix=b'<!--'
suffix=b'--><style>body{margin:0;background:#315270}</style><p>streamed</p>'
large=prefix+b'x'*(CHUNK-1-len(prefix))+'é'.encode()+b'x'*(CAP-CHUNK-1-len(suffix))+suffix
assert len(large)==CAP
p=start()
try:
    send(p,stream_load(large))
    _,_,pixels=reply(p,1,21)
    assert rgb(pixels,80,55)=='315270'
    send(p,frame(3,2,21,y=0));reply(p,2,21)
    p.stdin.close();assert p.wait(timeout=5)==0
    print('ok - BLS2 loads exactly 64 KiB with subsequent BLS1 commands')
finally:stop(p)
for bad in [
    stream_head(1,21,0,CAP+1),
    stream_head(1,21,0,5,flags=1),
    stream_head(1,21,0,5)+stream_head(5,22,0,5)+b'hello',
    stream_head(1,21,0,5)+stream_head(5,21,1,5)+b'hello',
    stream_head(1,21,0,5)+stream_head(5,21,0,6)+b'hello!',
    stream_head(1,21,0,5)+stream_head(5,21,0,5)+b'hell',
    stream_head(1,21,0,1)+stream_head(5,21,0,1)+b'\xff',
]:
    p=start()
    try:
        send(p,bad);p.stdin.close()
        assert p.wait(timeout=5)!=0 and not p.stdout.read()
    finally:stop(p)
print('ok - BLS2 rejects oversized, scripts, stale epoch, sequence, length, truncated or invalid UTF-8')

# Separate CSS resource envelope; no raw HTML concatenation.
doc={'html':'<link rel="stylesheet" href="/a.css"><style>body{background:#332211;margin:0}</style><p>safe</p>',
     'styles':[{'href':'/a.css','url':'https://example.com/a.css','css':'body{background:#998877}'}]}
data=json.dumps(doc,separators=(',',':')).encode()
p=start()
try:
    send(p,stream_load(data,flags=3))
    _,_,pixels=reply(p,1,21)
    assert rgb(pixels,700,140)=='332211', 'inline sheet after external must win'
    p.stdin.close();assert p.wait(timeout=5)==0
finally:stop(p)
print('ok - separate CSS bundle preserves source order')
for bad in [
    b'{"html":"x","styles":[],"styles":[]}',
    json.dumps({'html':'x','styles':[{'href':'/a','url':'https://example.com/a','css':'x'*131073}]},separators=(',',':')).encode()
]:
    p=start()
    try:
        send(p,stream_load(bad,flags=3));p.stdin.close()
        assert p.wait(timeout=5)!=0 and not p.stdout.read()
    finally:stop(p)
print('ok - malformed or oversized resource bundle rejected before rendering')

# Actual decoded PNG inside the isolated renderer (not a CSS placeholder).
png=bytes.fromhex('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c63f8cfc0f01f00050001ff89993d1d0000000049454e44ae426082')
resource={'src':'/a.png','url':'https://example.com/a.png','mime':'image/png','data':base64.b64encode(png).decode()}
doc={'html':'<style>body{margin:0;background:#112233}</style><img src="/a.png" width="80" height="60">','styles':[],'images':[resource]}
p=start()
try:
    send(p,stream_load(json.dumps(doc,separators=(',',':')).encode(),flags=3))
    _,_,pixels=reply(p,1,21)
    assert rgb(pixels,20,20)=='ff0000',rgb(pixels,20,20)
    assert rgb(pixels,100,100)=='112233'
    p.stdin.close();assert p.wait(timeout=5)==0
finally:stop(p)
print('ok - same-origin PNG decoded and painted at HTML dimensions')
resource['mime']='image/jpeg'
p=start()
try:
    send(p,stream_load(json.dumps(doc,separators=(',',':')).encode(),flags=3))
    _,_,pixels=reply(p,1,21)
    assert rgb(pixels,20,20)=='112233'
    p.stdin.close();assert p.wait(timeout=5)==0
finally:stop(p)
print('ok - mismatched image MIME is not decoded or painted')

# Original deterministic TrueType fixture: a rectangular A draws a visibly
# different authenticated glyph, without native font libraries or OS fonts.
from fixtures.font_fixture import ttf
family='fixture'
resource={'family':family,'base':'https://example.com/','href':'/f.ttf','url':'https://example.com/f.ttf','mime':'font/ttf','data':base64.b64encode(ttf()).decode()}
doc={'html':'<style>body{margin:0;color:#ff0000;background:#112233;font-family:fixture}</style><p style="margin:0">AAAA</p>','styles':[],'fonts':[resource]}
p=start()
try:
    send(p,stream_load(json.dumps(doc,separators=(',',':')).encode(),flags=3))
    _,_,with_font=reply(p,1,21)
    p.stdin.close();assert p.wait(timeout=5)==0
finally:stop(p)
doc.pop('fonts')
p=start()
try:
    send(p,stream_load(json.dumps(doc,separators=(',',':')).encode(),flags=3))
    _,_,fallback=reply(p,1,21)
    assert fallback!=with_font
    assert sum(1 for off in range(0,N,4) if with_font[off:off+3]==b'\xff\x00\x00')>0
    p.stdin.close();assert p.wait(timeout=5)==0
finally:stop(p)
print('ok - TrueType resource changes actual glyph raster and absence falls back')

# The WOFF fixture reconstructs the same TrueType data, not just a fallback.
from fixtures.font_fixture import woff
woff_asset={'family':family,'base':'https://example.com/','href':'/f.woff','url':'https://example.com/f.woff','mime':'font/woff','data':base64.b64encode(woff()).decode()}
doc['fonts']=[woff_asset]
p=start()
try:
    send(p,stream_load(json.dumps(doc,separators=(',',':')).encode(),flags=3))
    _,_,pixels=reply(p,1,21)
    assert pixels==with_font and pixels!=fallback
    p.stdin.close();assert p.wait(timeout=5)==0
finally:stop(p)
woff_asset['mime']='font/ttf'
p=start()
try:
    send(p,stream_load(json.dumps(doc,separators=(',',':')).encode(),flags=3))
    _,_,pixels=reply(p,1,21)
    assert pixels==fallback
    p.stdin.close();assert p.wait(timeout=5)==0
finally:stop(p)
print('ok - WOFF1 compressed TrueType renders identically; MIME mismatch falls back')

# Static WOFF2 is a genuinely different resource from the fallback. Compare
# the same-engine pixels with its original synthetic TTF; transformed tables
# and MIME mismatches must not get selected as valid author fonts.
from fixtures.font_fixture import woff2, woff2_transformed
data=woff2()
woff2_asset={'family':family,'base':'https://example.com/','href':'/f.woff2','url':'https://example.com/f.woff2','mime':'font/woff2','data':base64.b64encode(data).decode()}
doc['fonts']=[woff2_asset]
p=start()
try:
    send(p,stream_load(json.dumps(doc,separators=(',',':')).encode(),flags=3))
    _,_,pixels=reply(p,1,21)
    assert pixels==with_font and pixels!=fallback
    p.stdin.close();assert p.wait(timeout=5)==0
finally:stop(p)
woff2_asset['data']=base64.b64encode(woff2_transformed()).decode()
p=start()
try:
    send(p,stream_load(json.dumps(doc,separators=(',',':')).encode(),flags=3))
    _,_,pixels=reply(p,1,21)
    assert pixels==with_font and pixels!=fallback
    p.stdin.close();assert p.wait(timeout=5)==0
finally:stop(p)
transformed=bytearray(data);transformed[50]=11
for payload,mime in [(transformed,'font/woff2'),(data,'font/ttf')]:
    woff2_asset['data']=base64.b64encode(payload).decode()
    woff2_asset['mime']=mime
    p=start()
    try:
        send(p,stream_load(json.dumps(doc,separators=(',',':')).encode(),flags=3))
        _,_,pixels=reply(p,1,21)
        assert pixels==fallback
        p.stdin.close();assert p.wait(timeout=5)==0
    finally:stop(p)
print('ok - static null-transform and transformed WOFF2 render exact source TTF pixels; malformed transform and MIME mismatch fall back')

# CSS bold weight must select the 700 instanced author face, not the 400
# instance, static fallback, or a different family.
from fixtures.font_fixture import woff2_variable, ttf_variable_700
variable_doc={'html':'<style>body{margin:0;font-family:referenceface;font-weight:700;font-size:24px}</style><p>AAAA</p>','styles':[]}
def font_frame(raw,mime):
    variable_doc['fonts']=[{'family':'referenceface','base':'https://example.com/','href':'/font','url':'https://example.com/font','mime':mime,'data':base64.b64encode(raw).decode()}]
    p=start()
    try:
        send(p,stream_load(json.dumps(variable_doc,ensure_ascii=False,separators=(',',':')).encode(),flags=3))
        _,_,pixels=reply(p,1,21)
        p.stdin.close();assert p.wait(timeout=5)==0
        return pixels
    finally:stop(p)
bold_reference=font_frame(ttf_variable_700(),'font/ttf')
bold_variable=font_frame(woff2_variable(),'font/woff2')
assert bold_reference==bold_variable
variable_doc['html']=variable_doc['html'].replace('font-weight:700','font-weight:400')
regular_variable=font_frame(woff2_variable(),'font/woff2')
assert regular_variable!=bold_variable
print('ok - CSS bold selects the independently validated 700 variable face')

# Intermediate weights must not snap all the way down to regular.
from fixtures.font_fixture import ttf_variable_550
variable_doc['html']=variable_doc['html'].replace('font-weight:400','font-weight:550')
medium_reference=font_frame(ttf_variable_550(),'font/ttf')
medium_variable=font_frame(woff2_variable(),'font/woff2')
assert medium_variable==medium_reference
assert medium_variable!=regular_variable and medium_variable!=bold_variable
variable_doc['html']=variable_doc['html'].replace('font-weight:550','font-weight:580')
assert font_frame(woff2_variable(),'font/woff2')==medium_variable
print('ok - CSS intermediate 550/580 weights select the independently validated 550 face')

# Author-provided punctuation outside Latin-1 uses the real glyph and
# advance instead of collapsing to the bitmap question-mark fallback.
from fixtures.font_fixture import ttf_extra_punctuation
variable_doc['html']=variable_doc['html'].replace('font-weight:580','font-weight:400')
latin=font_frame(ttf_extra_punctuation(),'font/ttf')
variable_doc['html']=variable_doc['html'].replace('AAAA','‹‹‹‹')
punctuation=font_frame(ttf_extra_punctuation(),'font/ttf')
assert punctuation==latin
print('ok - author Unicode punctuation uses its exact glyph and advance')

# A raw TTF above the former 512 KiB limit still paints the original
# glyph in the sandbox. The compressed path must retain its smaller cap.
variable_doc['html']=variable_doc['html'].replace('‹‹‹‹','AAAA')
raw=ttf()
large=raw+b'\0'*(600000-len(raw))
assert font_frame(large,'font/ttf')==font_frame(raw,'font/ttf')
print('ok - larger raw TrueType renders identical glyph pixels')

# A source-selected Greek glyph must use the exact original outline and
# advance; the fixed supplemental punctuation set did not cover delta.
from fixtures.font_fixture import ttf_extra_greek
variable_doc['html']=variable_doc['html'].replace('‹‹‹‹','AAAA')
latin=font_frame(ttf_extra_greek(),'font/ttf')
variable_doc['html']=variable_doc['html'].replace('AAAA','δδδδ')
greek=font_frame(ttf_extra_greek(),'font/ttf')
assert greek==latin
print('ok - selected Greek glyph uses matching original pixels')

from fixtures.font_fixture import ttf_extra_bmp
for cjk in ('中','あ','한'):
    variable_doc['html']=variable_doc['html'].replace('δδδδ','AAAA')
    authored=ttf_extra_bmp(ord(cjk))
    latin=font_frame(authored,'font/ttf')
    variable_doc['html']=variable_doc['html'].replace('AAAA',cjk*4)
    assert font_frame(authored,'font/ttf')==latin, cjk
    variable_doc['html']=variable_doc['html'].replace(cjk*4,'AAAA')
print('ok - selected Han, kana and Hangul glyphs use matching original pixels')

# No font resource is supplied: the trusted portable subset must render
# distinct actual Han and kana glyphs, not one repeated replacement mask.
def portable_frame(value, weight=400):
    doc={'html':f'<style>body{{margin:0;font-family:sans-serif;font-size:48px;font-weight:{weight}}}</style><p>{value}</p>','styles':[]}
    p=start()
    try:
        send(p,stream_load(json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode(),flags=3))
        _,_,pixels=reply(p,1,21)
        p.stdin.close();assert p.wait(timeout=5)==0
        return pixels
    finally:stop(p)
for weight in (400,700):
    frames=[portable_frame(cp,weight) for cp in ('中','日','あ','ア','?')]
    assert len(set(frames))==len(frames), 'portable CJK glyphs must be distinct'
print('ok - portable CJK raster differs for Han, hiragana and katakana without author font')
assert portable_frame("&#x4E2D;&#26085;&#x3042;")==portable_frame("中日あ")
# An unrelated comment, raw script and attribute cannot consume the 32-glyph
# selection budget before the visible body text.
noise='АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдежз'
assert portable_frame(f'<!--{noise}--><script>/*{noise}*/</script><span data-unused="{noise}">中日あ</span>')==portable_frame("中日あ")
print('ok - decoded character references and body text share literal glyph pixels')




# SVG image data remains isolated from the HTML and JavaScript context.
# Render original pixels, then reject a script-bearing SVG to the alt path.
def svg_frame(payload):
    svg_asset={'src':'/shape.svg','url':'https://example.com/shape.svg','mime':'image/svg+xml','data':base64.b64encode(payload).decode()}
    doc={'html':'<style>body{margin:0;background:#112233}</style><img src="/shape.svg" width="80" height="60">','styles':[],'images':[svg_asset]}
    p=start()
    try:
        send(p,stream_load(json.dumps(doc,separators=(',',':')).encode(),flags=3))
        _,_,pixels=reply(p,1,21)
        p.stdin.close();assert p.wait(timeout=5)==0
        return pixels
    finally:stop(p)
svg=b'<svg width="20" height="20"><rect width="10" height="20" fill="#ff0000"/></svg>'
pixels=svg_frame(svg)
assert rgb(pixels,10,20)=='ff0000' and rgb(pixels,70,20)=='112233'
hostile=b'<svg width="20" height="20"><rect width="20" height="20" fill="red"/><script>bad()</script></svg>'
pixels=svg_frame(hostile)
assert rgb(pixels,10,20)=='112233'
print('ok - inert SVG raster renders separately; active SVG is not painted')

# End-to-end raster oracle for the main-axis geometry: gaps are fixed,
# remaining space is distributed, and reversed columns retain source order.
flex=b"""<style>
body{margin:0;background:#ffffff}
.row{display:flex;width:300px;column-gap:12px;justify-content:space-around}
.row div{width:60px;height:20px}
.col{display:flex;flex-direction:column-reverse;width:80px;height:190px;row-gap:10px;justify-content:space-evenly}
.col div{width:40px;height:30px}
.red{background:#ff0000}.green{background:#00ff00}
</style><div class=row><div class=red></div><div class=green></div></div><div class=col><div class=red></div><div class=green></div></div>"""
p=start()
try:
    send(p,frame(1,1,37,body=flex))
    _,_,pixels=reply(p,1,37)
    points={(10,10):'ffffff',(45,10):'ff0000',(195,10):'ffffff',(200,10):'00ff00',
            (10,65):'00ff00',(10,105):'ffffff',(10,145):'ff0000'}
    assert all(rgb(pixels,x,y)==expected for (x,y),expected in points.items()), {
        (x,y):(rgb(pixels,x,y),expected) for (x,y),expected in points.items()}
    p.stdin.close();assert p.wait(timeout=5)==0
    print('ok - flex main-axis distributed spacing and column-reverse reach expected renderer pixels')
finally:stop(p)

# Exact cross-axis colors for two wrapped lines, including a nested subtree.
# On a 140px container, two 20px lines plus a 10px gap leave 90px.
wrapped=b"""<style>
body{margin:0;background:#ffffff}
.row{display:flex;flex-wrap:wrap;width:100px;height:140px;gap:10px;align-content:space-between;align-items:flex-start}
.row div{width:45px;height:20px;background:#ff0000}
.row div:last-child{background:#00ff00}
.row span{display:block;width:10px;height:10px;background:#0000ff}
</style><section class=row><div></div><div></div><div><span></span></div></section>"""
p=start()
try:
    send(p,frame(1,1,38,body=wrapped))
    _,_,pixels=reply(p,1,38)
    points={(20,10):'ff0000',(75,10):'ff0000',(20,35):'ffffff',
            (20,119):'ffffff',(20,120):'00ff00',(5,125):'0000ff',
            (20,139):'00ff00',(20,140):'ffffff'}
    assert all(rgb(pixels,x,y)==expected for (x,y),expected in points.items()), {
        (x,y):(rgb(pixels,x,y),expected) for (x,y),expected in points.items()}
    p.stdin.close();assert p.wait(timeout=5)==0
    print('ok - flex align-content distributes wrapped cross-axis lines and nested paint geometry')
finally:stop(p)
