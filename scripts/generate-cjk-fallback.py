#!/usr/bin/env python3
"""Offline, deterministic font-asset generation; not browser runtime code."""
import argparse
import base64
import hashlib
import io
from pathlib import Path
import zlib

from fontTools import subset
from fontTools.ttLib import TTFont

SOURCE_SHA256 = "acb6440a713d880a13a21b468ba7cd43f5a2b2934972e51be791c880730777b8"


def repertoire():
    codes = set(range(0x3000, 0x3020)) | set(range(0x3041, 0x3097))
    codes |= set(range(0x309D, 0x309F + 1)) | set(range(0x30A1, 0x30FB))
    codes |= set(range(0x30FC, 0x3100)) | set(range(0xFF01, 0xFF61))
    codes |= set(range(0xFF66, 0xFF9E))
    # GB2312 level 1, JIS X 0208 level 1 (EUC-JP rows 16–47).
    for codec, start, stop in [("gb2312", 0xB0, 0xD8), ("euc_jp", 0xB0, 0xD0)]:
        for lead in range(start, stop):
            for trail in range(0xA1, 0xFF):
                try:
                    codes.add(ord(bytes([lead, trail]).decode(codec)))
                except UnicodeDecodeError:
                    pass
    return codes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.font.read_bytes()
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
        raise SystemExit("Pinned Droid font hash mismatch")
    font = TTFont(io.BytesIO(source), recalcTimestamp=False)
    codes = repertoire() & font.getBestCmap().keys()
    options = subset.Options()
    options.hinting = False
    options.recalc_timestamp = False
    sub = subset.Subsetter(options=options)
    sub.populate(unicodes=codes)
    sub.subset(font)
    buffer = io.BytesIO()
    font.save(buffer)
    raw = buffer.getvalue()
    encoded = base64.b64encode(zlib.compress(raw, 9)).decode("ascii")
    if len(raw) > 1048576 or len(encoded) > 1048576:
        raise SystemExit("Embedded asset exceeds trusted data bound")
    lines = [
        "/// Generated modified Apache-2.0 font subset; see docs/licenses/CJK_FALLBACK.md.",
        "namespace gfx.raster",
        "",
        "pub fn bundled_cjk_source()->str {",
        '    let out=""',
    ]
    lines.extend('    out.push("' + encoded[i:i+4096] + '")' for i in range(0, len(encoded), 4096))
    lines += ["    out", "}", ""]
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(codes)} glyph mappings, {len(raw)} TTF bytes, SHA256 {hashlib.sha256(raw).hexdigest()}")


if __name__ == "__main__":
    main()
