# Rendering fidelity — browser-first phase
The browser-first gates provided experimental HTTPS, isolated static resources,
CSS subset, native navigation, and tabs. This phase prioritizes actual web
appearance versus merely improving shell chrome. No embedded Chromium, Blink,
V8 or WebKit; standards and Chromium design documentation guide independent
Blood implementation. Keep remote scripts disabled and resources bounded.

1. CSS Text soft wrapping: ordinary Latin words must move intact to a new line.
   Preserve overflow for unbreakable text under normal; support explicit emergency
   wrapping with overflow-wrap and break-all, without changing nowrap. Use UTF-8
   scalar boundaries; full grapheme, shaping, Unicode line-break, min-content
   distinctions and hyphenation remain separate work.
2. Proportional font advances shared by layout/paint; improve fallback quality,
   WOFF/WOFF2 with audited bounded decompression and deterministic pixel fixtures.
3. Static safe SVG and gradients; no remote SVG script, external references or
   arbitrary URL resolution in the rasterizer.
4. Standards-driven inline box/flex/grid, buttons, viewport reflow, overflow,
   followed by a bounded async renderer and deeper tab state isolation.

Reference: [CSS Text Level 3](https://www.w3.org/TR/css-text-3/). Prefer
synthetic fixtures and selected WPT cases with provenance; check the real public
melky.tech homepage after each visual milestone. Report actual screenshots and
test results, not compatibility percentages. Extension work remains deferred.

## Verified increments (2027-01-01)
- Whole-word wrapping for normal Latin text; break-word/anywhere and break-all
  subsets, inherited controls, nowrap retained. Four regression cases raised
  the workspace from 155 to 159 tests; public melky.tech screenshot confirms
  ordinary title and body words no longer split midword.
- Exact bounded CSS font size (4–256 CSS px) now drives both layout and raster
  instead of 1×/2×/3× integer scale jumps. The legacy monospace glyph advance
  remains 0.5 em; bitmap and TrueType atlas use bounded 2×2 coverage sampling
  at fractional sizes. This is not proportional font shaping yet. Two new
  tests bring the workspace to 161 tests. Session, link and headless integration
  passed. With the same captured public document/resources, three alternating
  renderer subprocess samples before/after had median 44.37/38.23 ms
  respectively; this is a local smoke measurement, not a performance claim.
- TrueType face advances now flow through computed styles, intrinsic
  measurement, word wrapping, and paint in normalized 1/1024-em units. Layout
  no longer scans the remaining word repeatedly when emergency wrapping.
  Font fixture verifies the parser's real advance and exact paint advance;
  proportional W/i layout fixture verifies two different glyph widths.
- Added portable regular/bold sans fallback, generated in Blood from pinned
  OFL-licensed Liberation Sans source fonts; 32×48 antialiased masks are
  bundled as compressed data and decoded with an exact output cap, without
  reading system fonts at runtime. Named missing author faces select fallback
  by weight, while explicit generic monospace remains the legacy profile.
  Both font asset license and provenance accompany future Linux/Windows
  distributions; see [font atlas license](licenses/FONT_ATLAS.md).
  Latin-1 only, no full shaping, font-family list resolution, italic face or
  WOFF/WOFF2 yet. Actual melky.tech/en renders with smooth proportional text
  and a proper middle dot/cross; SVG and button labels still missing. 163
  Blood tests plus session/link regressions passed. Three alternating samples
  on the same acquired document had median 36.53 ms (previous renderer) and
  35.68 ms (proportional fallback renderer), including process + IPC; not a
  broad performance benchmark.
- WOFF1 TrueType container subset implemented from [W3C WOFF 1.0](https://www.w3.org/TR/WOFF/).
  CSS discovers WOFF1, dedicated worker retains same-origin/size/time/redirect
  limits, IPC accepts declared WOFF MIME, and renderer validates matching magic,
  sorted unique table tags, nonoverlap, offsets, exact padding and reconstructed
  size, 64-table/512-KiB cap, zlib stream consumption/checksums, then hands a
  reconstructed SFNT to the existing font parser. Metadata/private blocks,
  CFF and WOFF2 are unsupported and fall back. Original synthetic compressed
  fixture renders byte-identical pixels to its TTF, and MIME mismatch and
  malformed directory/checksum/size are rejected. 166 Blood tests passed.
  The official pure Blood Brotli package is discoverable at the pinned
  0.0.28 commit, but WOFF2 transformed glyf/loca reconstruction requires
  separate validation; do not prefer unsupported WOFF2 over working WOFF1.
