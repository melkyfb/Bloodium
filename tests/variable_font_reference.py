"""Generate ephemeral Blood differential tests from a broker JSON font bundle.

Requires optional test-only fonttools[woff]. Pass a trusted JSON captured by
the broker and a new temporary .blood path in gfx/raster. Do not commit the
generated font fragments. Run blood test, then remove the generated file.
"""
import argparse
import base64
import io
import json
import struct
from pathlib import Path
from fontTools.misc.fixedTools import floatToFixed
from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import WOFF2Reader
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.varLib.models import normalizeValue

def ints(values):
    return '['+','.join(str(int(v))+'i64' for v in values)+']'

def generate(bundle):
    out=['namespace gfx.raster']
    checked=0
    for no,f in enumerate(bundle['fonts']):
        raw=base64.b64decode(f['data'],validate=True)
        if len(raw)>524288: raise ValueError('font exceeds runtime resource cap')
        reader=WOFF2Reader(io.BytesIO(raw))
        if 'fvar' not in reader or 'gvar' not in reader: continue
        font=TTFont(io.BytesIO(raw))
        if len(font['fvar'].axes)!=1 or font['fvar'].axes[0].axisTag!='wght':continue
        axis=font['fvar'].axes[0]
        gvar=reader['gvar']
        _,_,axes,nshared,shared_at,nglyphs,flags,base=struct.unpack_from('>HHHHIHHI',gvar)
        assert axes==1
        offsets=struct.unpack_from('>'+('I' if flags&1 else 'H')*(nglyphs+1),gvar,20)
        if not flags&1:offsets=[x*2 for x in offsets]
        shared=gvar[shared_at:shared_at+nshared*2]
        for weight in (400,700):
            instance=instantiateVariableFont(font,{'wght':weight},inplace=False,optimize=False)
            norm=floatToFixed(normalizeValue(weight,(axis.minValue,axis.defaultValue,axis.maxValue)),14)
            for ch in 'Aag':
                name=font.getBestCmap()[ord(ch)];gid=font.getGlyphID(name)
                glyph=font['glyf'][name]
                if glyph.numberOfContours<=0:continue
                points,ends,_=glyph.getCoordinates(font['glyf'])
                target,_,_=instance['glyf'][name].getCoordinates(instance['glyf'])
                expected=[(tx-px,ty-py) for (px,py),(tx,ty) in zip(points,target)]
                blob=gvar[base+offsets[gid]:base+offsets[gid+1]]
                sub=struct.pack('>HHHHIHHI',1,0,1,nshared,28,1,1,28+len(shared))+struct.pack('>II',0,len(blob))+shared+blob
                ends_b='['+','.join(str(v)+'u64' for v in ends)+']'
                out.append(f'''test "reference font {no} glyph {ch} at {weight}" {{
    let raw=std.enc.hex_decode_vec("{sub.hex()}")?
    let .Some(idx)=parse_gvar(raw,1u64) else {{assert false;return}}
    let .Some(d)=apply_gvar(raw,idx,0u64,{norm}i64,{ints(p[0] for p in points)},{ints(p[1] for p in points)},{ends_b},false) else {{assert false;return}}
    let ex={ints(p[0] for p in expected)}
    let ey={ints(p[1] for p in expected)}
    for n in 0u64..ex.len {{assert std.f64.abs(d.x[n]-ex[n].to_f64())<=1.01 && std.f64.abs(d.y[n]-ey[n].to_f64())<=1.01}}
}}''')
                checked+=1
            if 'HVAR' in reader:
                lines=[f'test "reference HVAR font {no} at {weight}" {{',
                       f'    let raw=std.enc.hex_decode_vec("{reader["HVAR"].hex()}")?']
                for ch in 'AagM ':
                    name=font.getBestCmap()[ord(ch)];gid=font.getGlyphID(name)
                    expected=instance['hmtx'][name][0]-font['hmtx'][name][0]
                    lines.extend([f'    let .Some(d{gid})=hvar_advance(raw,{gid}u64,{norm}i64) else {{assert false;return}}',
                                  f'    assert std.f64.abs(d{gid}-{float(expected)})<=1.01'])
                lines.append('}')
                out.append('\n'.join(lines));checked+=1
    if not checked:raise ValueError('no supported variable font reference')
    return '\n'.join(out)+'\n',checked

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    result,checked=generate(json.loads(args.bundle.read_text()))
    with args.output.open('x') as output:output.write(result)
    print(f'Generated {checked} reference tests at {args.output}')
