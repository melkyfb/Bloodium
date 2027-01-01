# Bloodium portable East Asian font subset

The generated `gfx/raster/bundled_cjk.blood` contains a modified,
compressed TrueType subset derived from Droid Sans Fallback Full in
Debian/Ubuntu package fonts-droid-fallback 1:8.1.0r7-1~1.gbp36536bbuild1.
Copyright © 2006, 2007, 2008, 2009, 2010 Google Corp.
Droid is a trademark of Google Corp. The generated asset is distributed
under the [Apache License, Version 2.0](Droid-Apache-2.0.txt);
no sponsorship or endorsement is implied.

Upstream: https://android.googlesource.com/platform/frameworks/base/

Changes: subset to GB2312 level 1 and JIS X 0208 level 1 ideographs,
selected kana, East Asian punctuation and fullwidth/halfwidth forms;
retain only covered scalar mappings, remove hint instructions, compress
to zlib and encode in Blood source. The union contains 5,361 cmap
mappings. It does not include a Korean Hangul font or the full Han
repertoire. Source input SHA-256:
`acb6440a713d880a13a21b468ba7cd43f5a2b2934972e51be791c880730777b8`.
Modified TTF: 816,564 bytes; SHA-256:
`3a8cd317b912528507ac0ac7e30751c7c054dc50022459ed9dc70776096881bc`.

Reproduce with Python 3.14.4, fontTools 4.69.1 and zlib 1.3.1:
```sh
python3 scripts/generate-cjk-fallback.py \
  /usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf \
  gfx/raster/bundled_cjk.blood
```

Generation tooling is not a browser dependency. The Blood renderer
decodes this fixed compile-time asset only on demand and only rasterizes
up to 32 source-selected scalars. No host font discovery, font files,
additional network access or widening of author-font budgets is needed.
