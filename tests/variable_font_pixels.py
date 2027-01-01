"""Differential raster test for trusted broker JSON font assets.

Requires optional fonttools[woff] and SESSION_RENDERER pointing at a current
Bloodium renderer. This test never runs FontTools in the product.
"""
import base64
import io
import json
import os
from pathlib import Path
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from woff2_reference_integration import frame, resource

if __name__=='__main__':
    renderer=os.environ['SESSION_RENDERER']
    bundle=json.loads(Path(sys.argv[1]).read_text())
    checked=0
    for item in bundle['fonts']:
        woff2=base64.b64decode(item['data'],validate=True)
        font=TTFont(io.BytesIO(woff2))
        if 'fvar' not in font or len(font['fvar'].axes)!=1 or font['fvar'].axes[0].axisTag!='wght':
            continue
        font.flavor=None
        prev=None
        for weight in (400,550,700):
            ref=instantiateVariableFont(font,{'wght':weight},inplace=False,optimize=False)
            out=io.BytesIO()
            ref.save(out)
            actual=frame(renderer,[resource(woff2,'woff2')],weight)
            expected=frame(renderer,[resource(out.getvalue(),'ttf')],weight)
            fallback=frame(renderer,[],weight)
            assert actual!=fallback, 'variable face unexpectedly fell back'
            assert actual==expected, 'variable face differs from static reference'
            if prev is not None:assert prev!=actual, 'weights produced identical frames'
            prev=actual
            checked+=1
            print(f"PASS {item['family']} {weight}: exact non-fallback pixels")
    if not checked:raise RuntimeError('No compatible variable reference font in bundle')
