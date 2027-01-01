"""Optional offline real-font differential test; no native codec in product.

Run with SESSION_RENDERER=/path/to/hemato-session-renderer and a locally
available licensed static TrueType font (e.g. Liberation Serif Regular).
By default the test-only independent system Brotli encoder omits transforms.
Pass --transformed to use the optional fontTools[woff] reference encoder.
"""
import base64
import ctypes as C
import ctypes.util
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

KNOWN = [
    b'cmap',b'head',b'hhea',b'hmtx',b'maxp',b'name',b'OS/2',b'post',
    b'cvt ',b'fpgm',b'glyf',b'loca',b'prep',b'CFF ',b'VORG',b'EBDT',
    b'EBLC',b'gasp',b'hdmx',b'kern',b'LTSH',b'PCLT',b'VDMX',b'vhea',
    b'vmtx',b'BASE',b'GDEF',b'GPOS',b'GSUB',b'EBSC',b'JSTF',b'MATH',
    b'CBDT',b'CBLC',b'COLR',b'CPAL',b'SVG ',b'sbix',b'acnt',b'avar',
    b'bdat',b'bloc',b'bsln',b'cvar',b'fdsc',b'feat',b'fmtx',b'fvar',
    b'gvar',b'hsty',b'just',b'lcar',b'mort',b'morx',b'opbd',b'prop',
    b'trak',b'Zapf',b'Silf',b'Glat',b'Gloc',b'Feat',b'Sill',
]
HEADER=struct.Struct('<4sBBBBIIHHI')

def base128(n):
    a=[n&127]
    n >>= 7
    while n:
        a.insert(0, 128 | (n&127))
        n >>= 7
    return bytes(a)

def wrap_static(ttf):
    flavor,count,*_=struct.unpack_from('>IHHHH',ttf)
    assert flavor==0x10000 and 0<count<=64 and len(ttf)<=524288
    entries=[struct.unpack_from('>4sIII',ttf,12+16*i) for i in range(count)]
    directory=bytearray()
    payload=bytearray()
    sfnt_size=12+16*count
    for tag,_,offset,size in reversed(entries):
        assert size>0 and offset+size<=len(ttf)
        flag=(KNOWN.index(tag) if tag in KNOWN else 63)|(192 if tag in (b'glyf',b'loca') else 0)
        directory.append(flag)
        if tag not in KNOWN:
            directory+=tag
        directory+=base128(size)
        payload+=ttf[offset:offset+size]
        sfnt_size+=(size+3)&~3
    assert sfnt_size<=524288
    name=C.util.find_library('brotlienc')
    if not name:
        raise RuntimeError('Optional test requires a reference Brotli encoder')
    enc=C.CDLL(name).BrotliEncoderCompress
    enc.argtypes=[C.c_int,C.c_int,C.c_int,C.c_size_t,C.c_void_p,C.POINTER(C.c_size_t),C.c_void_p]
    enc.restype=C.c_int
    out=C.create_string_buffer(len(payload)*2+1024)
    n=C.c_size_t(len(out))
    assert enc(9,19,2,len(payload),bytes(payload),C.byref(n),out)
    length=48+len(directory)+n.value
    pad=(-length)%4
    return struct.pack('>4sIIHHIIHHIIIII',b'wOF2',flavor,length+pad,count,0,sfnt_size,n.value,1,0,0,0,0,0,0)+directory+out.raw[:n.value]+b'\0'*pad

def frame(renderer, resources, weight=400):
    html='<style>body{margin:0;color:#172c44;background:#f6f8ff;font-family:referenceface;font-size:24px;font-weight:'+str(weight)+'}</style><p>Ação · João · Gestão — ABC123</p>'
    doc={'html':html,'styles':[]}
    if resources: doc['fonts']=resources
    d=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode()
    chunks=[d[i:i+4072] for i in range(0,len(d),4072)]
    wire=HEADER.pack(b'BLS2',2,1,3,0,1,17,0,0,len(d))+b''.join(HEADER.pack(b'BLS2',2,5,0,0,1,17,i,0,len(c))+c for i,c in enumerate(chunks))
    p=subprocess.run([renderer],input=wire,capture_output=True,timeout=20,check=True)
    h=HEADER.unpack_from(p.stdout)
    assert h[:7]==(b'BLS1',1,4,0,0,1,17) and len(p.stdout)==HEADER.size+1920000
    return p.stdout[HEADER.size:]

def resource(raw, ext):
    return {'family':'referenceface','base':'https://example.com/','href':'/f.'+ext,'url':'https://example.com/f.'+ext,'mime':'font/'+ext,'data':base64.b64encode(raw).decode()}

if __name__=='__main__':
    font=Path(sys.argv[1]).read_bytes()
    renderer=os.environ['SESSION_RENDERER']
    if '--transformed' in sys.argv[2:]:
        import io
        from fontTools.ttLib import TTFont
        from fontTools.ttLib.woff2 import WOFF2Reader
        face=TTFont(io.BytesIO(font), recalcTimestamp=False)
        face.flavor='woff2'
        output=io.BytesIO()
        face.save(output)
        woff2=output.getvalue()
        tables=WOFF2Reader(io.BytesIO(woff2)).tables
        assert tables['glyf'].transformed and tables['loca'].transformed
        print('Transformed tables:', [tag for tag,t in tables.items() if t.transformed])
    else:
        woff2=wrap_static(font)
    assert len(woff2)<=524288
    print('Input SHA256:',hashlib.sha256(font).hexdigest())
    print('TTF bytes:',len(font),'WOFF2 bytes:',len(woff2))
    a=frame(renderer,[resource(font,'ttf')])
    b=frame(renderer,[resource(woff2,'woff2')])
    c=frame(renderer,[])
    assert a==b and a!=c, 'Named author face must render, not matching fallback frames'
    print('PASS: actual static face TTF == WOFF2 pixels, both differ from fallback')
