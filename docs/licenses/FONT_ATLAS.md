# Bloodium portable sans raster asset
The embedded regular and bold raster atlases are derived from the unmodified
Liberation Sans TrueType source files in Debian/Ubuntu package fonts-liberation
1:2.1.5-3build1. No external font library executes in the browser. The offline
Blood generator `app/font_atlas_tool` converts Latin-1 and selected Unicode punctuation/symbol glyph outlines and
advance widths into compressed 32×48 antialiased masks. The generated asset
is named Bloodium portable sans, not the upstream reserved font name.

Digitized data copyright (c) 2010 Google Corporation (Reserved Font Names
Arimo, Tinos and Cousine). Copyright (c) 2012 Red Hat, Inc. (Reserved Font
Name Liberation). Derived font data in the generated Blood source files is
distributed under the SIL Open Font License 1.1. See
[Liberation-OFL-1.1.txt](Liberation-OFL-1.1.txt) for full license and notices.
Upstream: https://github.com/liberationfonts/liberation-fonts.

Input SHA-256:
- regular: 075e71be4c58beda172ecb574a799308f04c3d054c6a5b7434954d3b0f1b28d8
- bold: b72c65e551d653b54217ffad0d1454ce0657e4e8d4a28bcc79e0acd2598f4bf3

To reproduce on a developer computer with these exact input files:
```sh
blood build --offline --release app.font_atlas_tool.main -o /tmp/hemato-font-atlas-tool
/tmp/hemato-font-atlas-tool /usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf regular > gfx/raster/bundled_regular.blood
/tmp/hemato-font-atlas-tool /usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf bold > gfx/raster/bundled_bold.blood
```
Both fixed input hashes were reverified for the punctuation update. Each generated
atlas adds 26 supported punctuation/symbol glyphs to the original 224 slots.
The compressed format keeps the original base records byte-identical, followed
by bounded, explicitly coded extra records. The reader validates their whitelist,
length and uniqueness.

The browser does not read these inputs at runtime. Author TrueType remains
separately bounded. Explicit generic monospace fallback preserves the old
bitmap profile; arbitrary external font-family hashes cannot override
reserved bundled keys.
