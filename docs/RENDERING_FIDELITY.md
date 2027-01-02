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
- Static inline SVG subset: bounded atomic viewport/viewBox with aspect fit,
  rect/circle/ellipse/line/polyline/polygon/groups, ordinary and elliptical
  paths (M/L/H/V/C/Q/A/Z, absolute and relative) with bounded flattening and
  nonzero winding fill; static text via clipped scratch raster. No active
  SVG, external href, script, image, foreignObject, transform/filter or
  animation execution. Unsupported commands invalidate the path, rather than
  drawing partial malformed input. Fixed 128-shape/256-point/2M work budget
  per SVG. Reference [SVG 2 paths](https://www.w3.org/TR/SVG2/paths.html) and
  [arc conversion](https://www.w3.org/TR/SVG2/implnote.html).
- Inline-flex now preserves anonymous text items and shrink-to-fit inline
  placement. Explicit grid full-row (1/-1) and bounded auto span support
  eliminate real portfolio card overlap. Closed HTML dialogs are hidden by
  default UA style; no modal interaction or remote script enabled.
  Public melky.tech shows CTA text, removed closed-menu overlay, and SVG
  Colabora/Robot Fleet illustrations and cards laid out without overlap.
  174 Blood tests passed; synthetic headless/session/link tests and real
  screenshot captures verified. Remaining visual gaps include wrapped/ordered
  flex navigation, skip-link translate, rounded corners and CSS gradients.
  The real site uses data: and same-origin Manrope/Hanken variable WOFF2,
  which still need robust WOFF2 transformed tables and unicode-range selection.

## Next branch — presentation/layout polish (not included in alpha.4)
- Single bounded CSS linear-gradient layer, two to four percentage stops,
  angles/cardinal directions, premultiplied sRGB interpolation, background
  shorthand reset and fallback color. Uniform pixel/percentage border radius
  clips background colors/gradients; border and descendant clipping, shadows,
  radial/repeating gradients and multi-layer composition remain pending.
  Synthetic pixel regression plus CSS parser tests raise total to 176.
  Session integration passed; actual melky.tech shows rounded CTA and
  visible LendLoop/Robot Fleet gradient artwork. This is a separate post-release
  development branch, not the alpha.4 artifact.
- Bounded stable CSS `order` for flex/grid children and row `flex-wrap: wrap`
  with line-local grow/shrink, gaps and positioning; column wrapping,
  wrap-reverse, flex basis/shrink factors and full automatic minimum size
  behavior remain incomplete. Single translateX/translateY/translate
  applied only to positioned boxes, using their own percentage basis;
  flow is unchanged. Real melky.tech shows ordered separate navigation row
  and skip link correctly translated away while unfocused; header sizing,
  word spacing and viewport reflow still incomplete. 178 Blood tests and
  session/link integration passed; real screenshot verified.
- CSS `aspect-ratio` (bounded numeric or width/height) now sets the preferred
  automatic cross dimension, with explicit heights taking precedence and
  nonempty content allowed to expand. Logical padding/margin inline/block
  one/two-value shorthands map to horizontal LTR physical sides; vertical
  writing modes are not supported. Regression for artwork box dimensions,
  179 Blood tests and session integration passed.
- Grid item alignment now supports bounded `justify-items`, `align-items`
  and one/two-value `place-items`; row-local alignment measures children
  first, and one-row artwork honors its preferred explicit/aspect-ratio
  height. Auto-width non-stretch items shrink to measured content.
  Full track sizing, multi-row height distribution and self alignment remain
  pending. Two red/green geometry regressions; 181 Blood tests, session/link
  integration, and actual portfolio artwork alignment verified.
- Explicit `inherit`, `initial` and `unset` are now retained in the
  cascade for the supported typography, color, decoration and visibility
  fields, rather than being dropped before UA rules are applied. This
  fixes default blue underlined project links and incorrect inherited
  button fonts on the actual portfolio. Decoration propagation remains
  a simplified profile; other CSS-wide properties remain incomplete.
  183 Blood tests and session/link integration passed.
- Definite pixel min/max widths now contribute to atomic inline intrinsic
  sizing. The actual navigation's minimum-size PT/EN controls remain on
  the same row rather than wrapping into the header. Regression and
  184 Blood tests, session/link integration and live-page capture passed.
- Bounded viewport-fixed layer: up to 128 fixed elements, document-order
  overlay above normal flow, left/right inset auto width, viewport
  offsets and positioned translations. Scroll paint and click targeting
  share viewport coordinates, tested against an overlapping link. No
  transformed containing blocks, arbitrary z-index stacking, full
  opposing vertical inset sizing or sticky positioning yet. On the
  actual portfolio the header now stays fixed during scroll; its
  transparent CSS state remains because remote scripts that toggle the
  pinned class are disabled. 186 Blood tests plus session/link
  integration passed.

- Opt-in responsive viewport: negotiated BLS3 resize, actual media-query
  reflow without replaying scripts, bounded 1920×1200 RGBA, exact correlated
  dimensions, new-coordinate hit testing and dimension-tagged tab snapshots.
  The earlier BLS1/BLS2 fixture and public load formats remain working;
  prior fixed mode is preserved. 188 Blood tests, legacy session/link/web
  GUI and new process/real X11 responsive regressions passed. Actual
  melky.tech was rendered at 480×800, 1280×720 and 1600×900; layout changes
  rather than merely scaling pixels. Typography at large sizes and flex
  intrinsic spacing still needed polish at this point; see the subsequent
  flex and WOFF2 milestones below.
  Xvfb executable unavailable on this local machine; the release script
  now includes responsive tests in CI. No new release published.

- Flex row max-content measurement now sums participating outer item widths
  and horizontal gaps (column uses the widest item), ignoring whitespace-only
  anonymous nodes and out-of-flow nodes. Distinct nonnegative pixel-resolved
  row/column gaps work for flex and fractional grid. Explicit shrink factors,
  definite min/max constraints and nowrap automatic minima are respected
  with bounded redistribution; full min-content and flex-basis sizing,
  percentage gaps, and the complete Flexbox algorithm remain future work.
  The same public melky.tech capture at 1600×900 and 480×800 now shows the
  navigation as separated single-line labels instead of cramped text.

- Initial static WOFF2 profile based on [W3C WOFF2](https://www.w3.org/TR/WOFF2/):
  pinned pure-Blood Brotli (v0.0.28, no FFI or added capabilities), canonical
  UIntBase128, known/custom table tags, duplicate and range checks, at most
  64 tables and 512 KiB reconstructed SFNT. Exact decompressed length is
  computed from the directory, not trusted from the header; output tables
  are sorted and checksummed, then passed through the existing TrueType
  atlas parser. Unsupported transforms, variable tables, collections,
  CFF, metadata/private blocks, malformed Brotli and MIME mismatches fail
  closed. WOFF1/TTF remain preferred when present; same-origin network and
  IPC resource quotas remain unchanged. The decoder is a deliberately
  narrow laboratory subset, not audited or complete WOFF2 conformance.
  The original synthetic TTF and independently compressed WOFF2 produced
  identical rendered pixels and differed from the fallback. A second
  offline optional test using the installed unmodified Liberation Serif
  Regular (OFL 1.1, SHA-256
  `350f4ffd773cae53560c63dca3d89a5070595614fde12f772bf43feb63d81064`)
  also produced identical TTF/WOFF2 pixels, distinct from fallback:
  393,692-byte TTF, 184,008-byte WOFF2. Reproduce with
  `SESSION_RENDERER=/path/to/hemato-session-renderer python3 tests/woff2_reference_integration.py /usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf`.
  Only this optional test uses the host reference Brotli encoder; no font
  or native codec is included in the product by this test.
  Live melky.tech/en returned HTTP 200 with one same-origin Manrope variable
  WOFF2 resource (Cyrillic subset), which has transformed glyf/loca and
  variable tables; it intentionally falls back. Desktop and narrow
  captures show the improved flex spacing, not Manrope selection.
  Next: bounded reverse glyf/loca transforms, hmtx transform, variable
  glyph/metric interpolation, and CSS unicode-range/weight/source selection.
  194 Blood tests, 8 verified locked dependencies, three session/link/viewport
  process suites, seven X11 GUI suites, and the optional real-font test
  passed on Pop!_OS. No new release published.

## Static WOFF2 glyph transforms

- Reconstruct bounded static TrueType glyf and loca tables using the
  [WOFF2 specification](https://www.w3.org/TR/WOFF2/#glyf_table_format).
  Validate all seven stream extents and exact consumption, 255UInt16 and
  all 128 coordinate flag forms (including off-curve flags), inferred or
  explicit bounding boxes, contour endpoints, optional overlap flags,
  composite argument widths and glyph indices, instruction lengths and
  short/long loca offsets. Reject unsupported or malformed input; never
  execute TrueType instructions. Bound output to 512 KiB, glyphs to 16,384,
  contours to 1,024, points per glyph to 8,192 and components per composite
  to 128; the downstream TrueType renderer remains independently bounded.
- Cross-check head indexToLocFormat, maxp glyph count and loca original
  length. Recompute actual SFNT glyph table length and checksums rather than
  trusting the WOFF2 declared glyf original length.
- 199 Blood tests passed, including a synthetic transformed font, exact
  glyph masks and truncated/substream boundary cases. The session renderer
  produced identical non-fallback pixels for original TTF, null-transform
  WOFF2 and transformed WOFF2.
- Independent FontTools (test-only) transformed Liberation Serif Regular:
  SHA256 `350f4ffd773cae53560c63dca3d89a5070595614fde12f772bf43feb63d81064`,
  TTF 393,692 bytes, WOFF2 147,068 bytes (fixed timestamp); rendered phrase pixels equal to TTF
  and different from fallback. Reproduce in an isolated test venv with
  `fonttools[woff]` installed:
  `SESSION_RENDERER=/path/to/hemato-session-renderer python tests/woff2_reference_integration.py /usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf --transformed`.
- This does not implement transformed hmtx, variable axes, hinting, general
  Unicode shaping or all WOFF2 fonts. The variable Manrope asset on
  melky.tech still falls back. No native font codec is linked into Bloodium.

### Latin-1 resource selection
Before fetching a font, rank same-family CSS declarations by validated
unicode-range coverage of code points 32–255 (including wildcard ranges).
Skip zero-coverage, malformed and embedded data URLs; retain at most four
distinct families per CSS scan and eight candidates in the worker, still
fetching at most two same-origin resources within the original deadlines
and byte budgets. Across stylesheets prefer higher coverage, then later
declaration on a tie. This is not general per-character CSS font matching.
202 tests passed. A fresh HTTPS fetch of melky.tech/en returned HTTP 200
and selected the same-origin Manrope Latin and Instrument Sans Latin
WOFF2 URLs instead of the Cyrillic face. Both remain unsupported variable
fonts until axis/variation handling is implemented.

### Variable-font primitives (not connected to author-font rendering)

Implemented and tested the first bounded one-axis OpenType variation
primitives against the [fvar](https://learn.microsoft.com/en-us/typography/opentype/spec/fvar),
[avar](https://learn.microsoft.com/en-us/typography/opentype/spec/avar),
[common variation formats](https://learn.microsoft.com/en-us/typography/opentype/spec/otvarcommonformats)
and [gvar](https://learn.microsoft.com/en-us/typography/opentype/spec/gvar)
specifications:

- Validate a single registered wght axis, signed fixed 16.16 bounds and
  named instances; normalize CSS weight to F2Dot14 with bounded avar
  segment interpolation. Unsupported axes/versions and malformed maps
  fail closed. The Manrope Latin resource declares 200..800 (default 200);
  independent FontTools normalization gives weight 400 = 5461 and
  700 = 13653 in F2Dot14, matching the tested Blood implementation.
- Decode gvar packed point-number and signed byte/word/zero delta runs,
  including repeated indices and all-points encoding. Reject out-of-range
  points, truncated or overlong runs, and unsupported delta modes; advance
  the caller's cursor only after complete decoding.
- Infer omitted simple-outline deltas contour-by-contour in linear time
  from original coordinates. Test wrapping across contour ends,
  single-reference propagation, equal-coordinate cases, and no-reference
  contours; do not infer phantom/composite point deltas.
- 208 Blood tests pass. This is a validated implementation foundation only.
  The next gate is the gvar header/tuple parser, per-region scalar and
  accumulation, phantom and composite points, HVAR metrics, font-weight
  propagation and independent static-instance pixel comparison. The
  renderer still rejects variable WOFF2; no screenshot claim of Manrope
  instancing is made.

### One-axis gvar and HVAR table application

- Validate gvar header and shared tuple records, short/long monotonic
  glyph offsets, bounded embedded/shared peak and intermediate regions,
  shared/private packed point lists, exact tuple-data consumption and
  fractional region scalars. Accumulate tuple contributions including
  phantom points; only simple contours receive IUP inference.
- Read one-axis HVAR variation-region and item-data tables including
  packed format-0 glyph index maps, implicit indices and signed byte/word
  region deltas. Unsupported formats or out-of-range structures fail closed.
- 211 permanent Blood tests pass. Optional independent FontTools test
  generator `tests/variable_font_reference.py` produced 16 additional
  tests using the actual Manrope Latin and Instrument Sans Latin WOFF2
  resources captured by the broker from melky.tech/en. All 227 passed:
  12 outline comparisons (A/a/g at 400/700 in both faces) and four HVAR
  tests (five glyph advances in each, 20 metrics). Maximum permitted
  deviation is 1.01 design units compared to the independently instantiated
  static face. No font fragments are committed; FontTools is test-only.
- Reproduce from a trusted broker JSON containing those font resources,
  using an isolated test environment with fonttools[woff]:
  `python tests/variable_font_reference.py /path/to/broker.json gfx/raster/gvar_real_reference_tmp.blood`,
  `blood test --offline`, then remove that generated test file.
- These table application routines are not yet connected to author-font
  rasterization. Full variable-font instances still need reconstruction
  of adjusted glyph tables, composite offsets, horizontal metrics and
  bounding boxes; font-weight selection and actual pixel comparisons remain
  gating criteria. No claim of variable-font display support yet.

### Variable WOFF2 author faces now render (bounded one-axis profile)

- Decode transformed TrueType WOFF2 to SFNT, instantiate one `wght` axis
  at 400 or 700. Reconstruct simple outline points and XY-only untranslated
  components, reject unsupported component matrices/point attachment,
  resolve composite bounds with a bounded dependency pass, rebuild long
  loca and hmtx records and check SFNT checksum. Drop instructions and
  variation tables in the internal static instance. Cap at 2,048 glyphs
  and 512 KiB; reject MVAR/VVAR and HVAR side-bearing maps in this profile.
- The renderer creates at most two atlases per variable resource. CSS
  weight >=600 selects the 700 instance, otherwise 400. Static resources
  retain one atlas. Derived keys cannot collide with bundled or author keys.
  Intermediate and multi-axis weight selection, general shaping and higher
  resolution antialiasing remain pending.
- 212 permanent tests pass, including an original synthetic variable
  font against an independently generated static TTF, exact session pixels
  when CSS selects 700, and malformed data regressions. Session, resizing
  and link integration pass.
- Real same-origin Manrope Latin and Instrument Sans Latin from melky.tech:
  at both 400 and 700, each renderer frame was **byte-identical** to the
  equivalent FontTools static instance and different from fallback (four
  differential comparisons). The weights also produced different frames.
  Test-only FontTools was used independently; no native font codec is
  added to Bloodium. Reproduce with `SESSION_RENDERER=/path/to/renderer
  python tests/variable_font_pixels.py /path/to/broker.json` in a test venv
  with fonttools[woff]. Actual responsive website frames were captured at
  1600x900 and 480x800. The low-resolution atlas remains visibly pixelated;
  this is a typography milestone, not full browser conformance.

### High-resolution author typography

The author-font atlas now uses 32x48 coverage cells (12x the 8x16
pixel count), with 2x2 supersampling. Instead of testing every edge for
every pixel sample, the rasterizer collects and sorts scanline edge
intersections and sweeps the same nonzero winding rule; it preserves
sample equality with the former brute-force implementation at both
resolutions, including curves, an oppositely wound hole and sample-aligned
edges. Proportional advances are unchanged. The pinned portable atlas
assets remain unchanged.

214 permanent Blood tests passed. Session, viewport and link integrations
passed; all four real variable-vs-static pixel comparisons passed again
at the higher resolution. Fresh HTTP 200 melky.tech/en fetched Manrope
Latin and Instrument Sans Latin, rendered at 1600x900 and 480x800. The
initial renderer frame completed in approximately 0.061 seconds in this
one local run (not a general performance benchmark). The heading can
still show scaling artifacts and the navigation/CTA layout remains a
CSS fidelity target.

### Author font prioritization and inline spacing

- The same-origin broker still attempts at most two font downloads, under
  its existing 512 KiB aggregate font budget and shared deadline. For
  documents of at most 1,024 DOM nodes and 64 KiB external CSS, it uses
  computed styles at a representative 1600x900 viewport: select the face
  with the most visible text bytes, then the largest distinct visible
  face. Hidden subtrees and unused declarations cannot displace those
  faces. Larger or unused-font documents retain declaration order. This
  is a bounded heuristic, not viewport-dependent font fetching.
- External author glyph masks now have 64x96 cells (four times the
  previous 32x48 pixel count). At most four author atlases are created;
  coverage payloads are bounded to 5,505,024 bytes in aggregate, plus
  metadata. The bundled fallback assets are unchanged. Exact scanline
  comparison with independent brute winding includes the larger profile.
- Atomic inline margin boxes now contribute to line width, height and
  placement; pending whitespace participates in wrapping. A tolerance
  of 1e-7 CSS px prevents exact-fit words from being split by floating
  point noise, without allowing perceptible overflow.
- Fresh HTTPS 200 from melky.tech/en selected Instrument Sans Latin and
  Hanken Grotesk Latin rather than the first two declarations. Four
  independent FontTools 400/700 comparisons produced exact non-fallback
  pixels. Captured actual 1600x900 and 480x800 renderer frames: the CTA
  gap is visible and IA Tools stays on one line at 1600px. The typography
  still has limitations: Latin-1, 400/700 weight snapping, no kerning,
  shaping or CSS letter-spacing, and no complete CSS conformance.

218 Blood tests passed, with no failures or refusals. Session, viewport,
link and public web integration passed. The native Windows GUI and latest
branch's full GUI CI suite remain unverified.

### Post-alpha.6: CSS letter spacing

The renderer now resolves inherited `letter-spacing` as a computed CSS
length after the final font size, including px/em/rem and viewport units,
`normal`, `inherit`, `initial` and `unset`. The same scalar advance
is used for wrapping, intrinsic sizing, line placement and raster painting.
Positive spacing moves the next glyph without stretching its mask;
negative spacing tightens the run. For defensive bounds the accepted length
is clamped to [-64,128] CSS px and a nonzero original advance cannot fall
below one quarter of its width. This remains a simple per-scalar profile
(including the final scalar), not full CSS Text shaping, grapheme clusters,
 kerning, ligatures or balanced text wrapping.

222 permanent Blood tests passed, including final-font-size resolution,
inheritance, exact layout placement, an independent bitmap pixel position
test and extreme negative spacing limits. Session, viewport and link
integration and all four real-font reference comparisons passed. Actual
desktop and narrow frames using the previously verified HTTPS resource
bundle were captured after applying the site's negative heading spacing.

### Post-alpha.6: bounded balanced text wrapping

The text layout supports a laboratory subset of `text-wrap: balance` and
`text-wrap-style: balance` for short normal-whitespace text. It retains
the number of lines from greedy wrapping, then searches legal whitespace
breaks with a dynamic program minimizing squared line-width deviations
and a small penalty for a short isolated final word. The wrapping plan
does not change the containing box, alignment, glyph advances or text
content. Work is bounded to 128 tokens, 4,096 text bytes and six lines.
Atomic inline boxes, hard line breaks, nowrap/pre, adjacent styled
mid-word segments, oversized words, break-all and longer paragraphs
retain ordinary wrapping; pretty/stable are not implemented.

225 Blood tests passed, including exact line count, alignment, guarded
fallbacks and a case where minimizing the widest line alone leaves an
orphaned final word. Session, viewport and link integrations and all four
real-font differential comparisons passed. Actual cached-HTTPS bundle
frames of melky.tech/en at 1600x900 and 480x800 now end the heading with
"and rework?" instead of an isolated last word. This is not full CSS Text
conformance or shaping.

### Post-alpha.6: Firefox differential geometry pass

A test-only Firefox headless reference loads the same previously acquired
HTML, CSS, images and two fonts from a loopback-only server, with all
scripts and unrelated resources forbidden by CSP. Reproduce using
`python3 tests/reference_bundle_capture.py /path/to/broker.json /path/to/output`.
Browsers are never embedded in the product. A live Brave headless reference
attempt timed out; no Chrome/Chromium comparison is claimed.

- Author masks use the font's actual hhea ascender-minus-descender span in
  em units instead of compressing that entire span into one CSS em.
  The bundled source hashes match the pinned Liberation Sans regular/bold
  inputs, both ascender 1854, descender -434, units per em 2048. Horizontal
  advances remain unchanged, HTML layout and paint share the new span, and
  legacy SVG mask rendering retains its original profile. Full mixed-face
  baseline alignment, hinting and shaping remain pending.
- Single nonwrapping flex rows now center/end-align against definite or
  minimum content height rather than only their tallest item. Border-box
  min/max height subtract padding/border, minimum wins, and percentages
  with unresolved containing height are deferred.
- Direct-parent absolute layout uses the padding box, including margin
  offsets for insets. General containing-block ancestry remains pending.
- Numeric font shorthand weight, max-width/max-height none, static
  svh/lvh/dvh and svw/lvw/dvw, and plain ch/lh size constraints are supported.
  The latter resolve after the selected font's zero advance and final line
  height are known; ch ignores letter spacing. Static viewport units share
  the current viewport, not a mobile browser's changing chrome.

Measured at 1600x900, identical cached resource bundle (simple dark/blue
pixel regions; not a general similarity or compliance benchmark):

| Region | Firefox | Before | After |
|---|---:|---:|---:|
| Logo top pixel y | 31 | 7 | 31 |
| Portrait top y | 83 | 160 | 75 |
| CTA blue height | 66 | 78 | 66 |
| Full-width credentials band top y | 784 | absent | 792 |

The actual body paragraph now wraps like the Firefox reference. Remaining
differences include CTA vertical position, exact font weight selection,
kerning and grid/replaced-image sizing. 231 Blood tests passed, source
check and renderer build passed; session, viewport and link integration
and four independent font differential comparisons passed. Real desktop
and narrow viewport frames were captured.

### Post-alpha.6: intermediate variable font weight

The variable resource profile now builds up to three instances (400,550,700)
and selects the closest available CSS weight, consistently for layout and
painting after each reflow. Static fonts retain a single atlas. Collision and
reserved-key checks remain in the renderer. Two resource downloads and the
512 KiB aggregate source budget are unchanged; at most six author atlases
occupy 8,257,536 bytes of 64x96 coverage data plus metadata. This is still a
discrete weight profile, not continuous axis rendering.

231 Blood tests passed, including the expanded three-instance synthetic
font regression. The native session test independently verifies matching
550 and 580 CSS weight frames and distinct 400/700 frames. Both real
Instrument Sans and Hanken Grotesk faces were checked at 400,550,700:
six exact non-fallback reference frame comparisons passed. Session,
viewport and link checks passed. Real reference-bundle desktop and narrow
frames captured.

### Post-alpha.6: flex auto margins and mixed grid tracks

- Positive main-axis free space in row flex layout is consumed equally by
  auto margin sides before justify-content. Numeric flex shorthand resolves
  a zero-percent basis; explicit flex-basis, numeric 2/3-value shorthand,
  auto and none are supported within the bounded row profile. The main
  navigation now positions its links after the logo's auto right margin.
- A short-grid path supports auto intrinsic columns alongside fractional
  tracks, anonymous text grid items, auto-placed column spans and row spans
  up to eight. Placement uses at most 128 items, 256 rows and eight columns;
  non-spanning row heights are measured first, followed by spanning-item
  deficits. Larger/unsupported cases retain the prior row-major fallback.
  General CSS track sizing, dense placement, named lines and percentage
  track constraints are not claimed.
- Missing-image placeholder boxes with explicit aspect ratio keep that
  ratio instead of incorrectly taking a larger HTML height attribute.

234 Blood tests passed, including auto-margin allocation, equal flex:1
card widths and mixed-grid/anonymous-text/row-span placement. Native
session, viewport and link checks passed, as did all six independent
variable-font comparisons. The same static melky.tech bundle now renders
its complete credential labels beside correctly sized circular placeholders;
third-party badge image fetching remains prohibited by the same-origin
laboratory resource policy. The desktop menu positions are visibly much
closer to the Firefox reference. No full standards or production browsing
claim.

### Post-alpha.6: final font-size-dependent cascade

Geometry declarations whose lengths can use em are now applied in their
sorted cascade order after the final font size. This includes margins,
padding, dimensions, border widths, flexible basis, insets and gaps.
Relative and unitless line heights are resolved after font size; absolute
lengths and percentages retain a computed pixel value when inherited.
CSS-wide font shorthand retains the order of its line-height reset.
This fixes a general dependency-order bug rather than adapting to a
particular website.

The same static melky.tech resource bundle now places the hero label,
button and full-width credentials band at the Firefox reference heights
at 1600x900. At 480x800 the navigation, label, four-line heading, button
and portrait placement are closely aligned; glyph weights, line breaks,
antialiasing and some spacing still differ. 235 Blood tests passed,
session/viewport/link integrations and all six independent font frame
comparisons passed. Actual renderer frames captured at both viewport sizes.

### Post-alpha.6: second real-page differential validation

Fresh HTTPS 200 was obtained from melky.tech/en/projects/lendloop/ using
the current network worker. The same bounded resource bundle was rendered
in Bloodium and the offline Firefox reference at 1600x900 and 480x800.
The initial discrepancy was a left-aligned article because auto margins
did not distribute residual width after max-width constrained an auto-width
box. Block auto margins now account for fixed margins and center such boxes.
Adjacent in-flow block sibling margins collapse using the largest positive
plus most negative margin; collapsible whitespace alone between block
siblings no longer produces a line. Parent-child and through-empty-block
margin collapse are still outside this profile.

The article's major headings, centered column, text paragraphs and flow
panel align closely with the reference after the fix. The previously
validated portfolio first fold did not regress. A bounded set of 29
additional punctuation/symbol codepoints can now use an author's actual
glyph outline and advance when present; Latin-1 indices and bundled
asset format are unchanged. At most six author atlases each contain
253 masks, or 9,326,592 bytes of coverage in the worst case plus metadata.
Unsupported glyphs still fall back to the bitmap profile; generated CSS
pseudo-element arrows and full Unicode font fallback are still missing.

237 Blood tests passed; native session tests independently verify an extra
Unicode glyph with identical reference outline/advance and all six real
variable-font differential checks pass. Viewport and link checks passed.
Actual captures exist for both public pages and both viewport sizes.

### Post-alpha.6: generated content and mobile diagram fidelity

Bounded literal `::before` and `::after` content participates in the
cascade and intrinsic/inline layout without introducing DOM nodes. The
profile accepts one quoted string of at most 128 bytes or none/normal;
pseudo-specific geometry, counters, escape sequences and generated flex
or grid items remain outside this profile. Four directional arrow masks
provide a measured fallback when author glyphs are absent. Column flex
cross-axis alignment now honors center, end and stretch for auto widths.
A bounded leaf-only quarter-turn paint and inverse hit-test profile
supports multiples of 90 degrees; arbitrary angles, transform lists and
transform origins are not yet supported.

Both LendLoop viewport captures now show their flow arrows. At 480x800,
the LendLoop article's title, paragraph, panel and centered vertical flow
closely match the exact-bundle Firefox reference. The arrow shapes and
font rasterization differ. The portfolio first fold remains close in
both tested viewports. 242 Blood tests passed, and local session,
viewport and link integrations passed. These are static rendering
comparisons, not general web compatibility or security certification.

### Post-alpha.6: independent real-domain table validation

The IANA reserved domains page returned HTTPS 200 with 8,583 HTML bytes,
one 123,634-byte stylesheet and one acquired font. Its same-bundle Firefox
reference exposed a major generic defect: inline cells flowed horizontally
across unrelated rows. Native rectangular HTML tables now use a bounded
shared intrinsic column plan (up to 16 columns, 128 rows and 512 cells),
with row/group boxes, equal cell row heights and aligned edges. Spans,
captions, irregular grids, CSS border collapse/spacing and full table
intrinsic sizing are not yet supported; unsupported structures retain
the previous flow behavior.

IANA now shows four aligned columns and eleven distinct data rows.
Page-wide layout remains substantially different from Firefox: typed
CSS calc multiplication, reverse flex direction, floats, OKLCH colors,
font acquisition/fallback and complex-script shaping are gaps.
All four previous portfolio/LendLoop captures at desktop/mobile
are byte-identical after the table change. 244 Blood tests, check,
native renderer build and session/viewport/link integrations passed;
repository-wide lint still reports existing warnings.

### Post-alpha.6: IANA CSS arithmetic, reverse flex and color

CSS arithmetic now supports bounded whitespace-separated scalar multiplication
and division with precedence over addition/subtraction, rejecting dimension
multiplication, unitless final results and division by zero. The older
viewport-based mixed percentage calculation profile remains unchanged.

Row-reverse flex positions the source-first item at main-axis start on the
right, preserving source/paint order, physical margins and wrapping.
A bounded min-content approximation for items with definite pixel width
and a distinct flex basis now accounts for fixed-width descendants and
unbreakable text, capped by the preferred width; full flex intrinsic
sizing and column-reverse remain incomplete.

In-gamut OKLCH color conversion follows the [CSS Color 4 specification](https://www.w3.org/TR/css-color-4/)
with rounded 8-bit sRGB output and slash alpha; out-of-gamut colors use
channel clipping rather than perceptual gamut mapping. Space-separated RGB
with optional slash alpha is supported as well.

The IANA reference now aligns the sidebar at x=250 and main article at
x=500, with the table at x=500 and width 850 pixels at 1600x900; the
heading, body colors and header background are much closer. The header
float/spacing profile, missing image alternative, typography, complex
Unicode glyphs and vertical spacing still differ. All four prior
portfolio/LendLoop PNGs are byte-identical. 249 Blood tests, check,
native renderer build and session/viewport/link integrations passed.
Repository lint still reports pre-existing warnings.

### Post-alpha.6: unavailable image alternatives and upright font source

An unsized unavailable image can now contribute its bounded HTML alt
text to intrinsic width and inline layout without creating DOM nodes.
Existing decoded resources and explicitly sized placeholders retain
their existing path. The same-family equal-coverage font candidate now
prefers a normal/upright face over an italic source (within the existing
two-face/512 KiB budget), both inside a stylesheet and across sheets.
IANA's regular IBM Plex Mono is now acquired; the primary Noto Sans
files are approximately 2.04 and 2.30 MB, exceeding the current budget.
Full multilingual glyph fallback, shaping, bidirectional text, larger
font acquisition and external SVG image decoding remain separate work.

Fresh IANA HTTPS acquisition, renderer and broker/worker builds passed,
with the Homepage alternative and upright domain label visible. 251
Blood tests, check, native session/viewport/link and public-web policy
integrations passed. The four prior portfolio/LendLoop PNGs remain
byte-identical.

### Post-alpha.6: bounded large raw TrueType and source-selected glyphs

The uncompressed single-face TrueType profile permits up to 2 MiB per
resource, with a 2.5 MiB combined source budget and two attempts. Larger
raw inputs require the TrueType SFNT signature. Compressed WOFF/WOFF2
retain the 512 KiB per-source and reconstructed SFNT limits. Worker, IPC
and broker share the MIME-specific validation; BLS2's maximum canonical
bundle is 7,983,104 bytes (1,961 chunks), comfortably below the u16 chunk
index limit. The same 2.5-second resource phase, 12-second broker
deadline, 512 MiB address space, 15-second CPU limit, seccomp and
per-glyph outline limits remain unchanged. The pinned text.font parser
has its own parse-work limit. No new host dependencies or authority.

Each author atlas can add up to 32 unique source-selected Latin extended,
Greek and Cyrillic scalars to its 29 fixed supplemental candidates. At
most 285 masks per atlas, or 10,506,240 bytes for six 64x96 author atlases,
plus metadata. Only present glyphs with accepted outlines are kept.
Source selection scans bounded HTML, not a shaping engine; escaped
characters, complex scripts, bidirectional text and unsupplied fonts
remain work. The synthetic Greek fixture maps delta and A to the same
outline and verifies identical renderer pixels. The larger TTF fixture
also renders byte-identically to its original smaller input.

Fresh IANA HTTPS returned both the 2,044,548-byte Noto Sans and 135,580-byte
IBM Plex Mono. The live renderer now shows Russian and Greek domain
labels using Noto's glyphs, and curly quotes render correctly. Arabic,
Hebrew, Indic and East Asian scripts still fall back. All four earlier
portfolio/LendLoop desktop/mobile PNGs remain byte-identical.
253 Blood tests, check, native worker/broker/renderer builds and
session/viewport/link/public-web integrations passed locally.

### Initial static external SVG image profile (next development branch)

The network/IPC envelope now recognizes direct same-origin
`image/svg+xml` resources up to 64 KiB, within the existing image count,
aggregate bytes and deadline limits. Only a simple SVG-root envelope is
accepted; DTD, declarations and processing instructions are rejected.
The sandboxed renderer uses the pinned pure-Blood XML scanner with
duplicate-attribute rejection, token/attribute limits and a separate
allowlisted document. It permits only root SVG, groups, rectangles,
circles, ellipses, lines, polygons, polylines, paths and simple text with
restricted presentation and geometry attributes. Scripts, event
attributes, style sheets, foreign objects, use/image references, URL
paint servers, nested roots, nonmatching tags and entity references are
rejected. No DOM is imported into the containing document, and no URL
resolution, JavaScript or additional I/O occurs.

Rasters are transparent, at most 512 by 512 pixels; markup is bounded to
128 elements, depth 16, 16 attributes per element and 512 token steps.
Existing SVG painter shape/point and work limits apply. Full SVG,
gradients, filters, transforms, DTD-bearing legacy assets and vector
re-rasterization upon zoom remain unsupported. The IANA logo has a
legacy external DTD and remains a text alternative intentionally.

256 Blood tests, check, renderer/worker/broker builds, native session,
viewport/link and public-web policy checks passed. The original fixture
renders red/green shapes with transparent regions; an active script SVG
produces no image pixels. All six previous public-page viewport PNGs
remain byte-identical. This is a laboratory subset, not SVG conformance.

### Initial float-only formatting profile

For bounded groups of up to 128 direct floated children (with only
collapsible whitespace between them), the layout engine now places left
and right floats on their physical edges, shares row width, and starts a
new row when width is exhausted or the applicable clear side is present.
Float-only groups contribute their row intrinsic width and enclosing
height. The CSS cascade parses float, clear and flow-root; flex/grid
remain separate formatting contexts. Auto margins on floats resolve to
zero. General text exclusion, mixed float/block flow, inter-row
irregular exclusion contours and true BFC margin rules remain outside
the profile. Groups not fitting the supported structure retain
ordinary flow rather than pretending to implement full CSS floats.

The IANA header shrank from 123 to 103 pixels in the 1600x900 capture
(Firefox reference about 89 pixels). Header links share one horizontal
row with the Homepage alternative, and the main heading moved closer to
the reference. Inline link decoration spacing and vertical margins
still differ. 258 Blood tests, check, renderer build and native
session/viewport/link integrations passed. The four portfolio/LendLoop
desktop/mobile PNGs are byte-identical.

### Decorated single-word inline fragments

A bounded inline leaf containing one unbroken text word now retains a
real border box when horizontal decoration is present. Margin, padding
and borders contribute to intrinsic and line width; vertical decoration
paints outside the text line without expanding its line height. The box
keeps the originating DOM node, so padding on the link is clickable.
Multi-word and nested inline fragments, split inline backgrounds and
general baseline alignment are still pending.

The same IANA bundle now places the four header labels at the Firefox
reference horizontal positions. 260 Blood tests, check, native renderer
build and session/viewport/link integrations passed. All four earlier
portfolio/LendLoop PNGs remain byte-identical.

### Float formatting context containment and normal text line height

Float-only groups in normal block flow now expose a bounded float overflow
extent instead of adding their floated rows to normal block height.
An enclosing flow-root, float, root, positioned box, inline block or other
supported independent formatting context contains the extent. Ordinary
block margins remain in normal flow; mixed inline/float exclusion
and complete CSS BFC behavior are not implemented.

The author atlas now retains a separate natural line-height ratio from
font ascent, descent and nonnegative line gap, clamped to a safe range.
CSS tracks whether line-height is normal or explicitly specified, and
the session resolves normal using the selected source/weight face after
font mapping. Explicit unitless, percentage and absolute line heights
remain unchanged; the bundled fallback keeps its previous 1.25 ratio.
A font shorthand without a slash resets line-height to normal.

The 1600x900 IANA capture has the header background boundary at y=87
(Firefox y=88) and the table top border at y=477 (Firefox y=479),
measured directly from the captured pixels. The four nav labels line up
horizontally. Complex-script glyphs, exact font weight, table cell
metrics and broader standards remain open. 262 Blood tests, check,
native renderer and session/viewport/link integrations passed; all four
previous portfolio/LendLoop viewports remain byte-identical.

### Horizontal logical sizing, relative offsets and empty clipping

Logical properties now resolve to their horizontal left-to-right physical
equivalents before cascade and custom-property substitution. Relative
positioning shifts the box and its descendant text without changing the
normal-flow allocation for following siblings. Percentage offsets use
the containing width or a definite containing height; vertical writing
modes and RTL logical mapping are not yet implemented.

Provably empty percentage inset clips and empty legacy positioned
rectangular clips suppress subtree painting and hit-testing while
preserving DOM and layout. General nonempty clip geometry remains outside
this profile.

A fresh HTTPS capture of https://www.w3.org/standards/ loaded 27,724 bytes
of HTML, its 116,440-byte stylesheet, two SVGs and one author font.
The reference harness localizes exact bundled same-origin asset URLs,
including query strings, to a loopback snapshot; its regression test
checks the localization and rejects ambiguous or cross-origin aliases.
The desktop screenshot now aligns the main content at x=240, the hero
title near y=221 and the next section near y=583 in both renderers.
Hidden accessibility text no longer appears visually or intercepts
clicks. Font fallback (especially CJK and punctuation), SVG icons,
navigation spacing and rounded borders still differ. The fresh
example.com capture also rendered; a GNU site attempt did not complete.

267 Blood tests, check, native renderer build, session/viewport/link
integrations and the reference-localization regression passed. All six
earlier IANA, portfolio and LendLoop desktop/mobile screenshots are
byte-identical. Lint continues to report warnings; this is not a
general conformance or daily-use security claim.

### Bounded SVG scanline winding and smooth curves

SVG paths now support absolute/relative smooth cubic and quadratic
commands (S/s and T/t), with reflection only within the corresponding
previous curve family. Other segments reset that control state.

Compound path fills accumulate nonzero-winding edge crossings per
scanline instead of repeating every edge test for every pixel. The
existing two-million-unit work ceiling and the 256 flattened-point/path,
128 shape/document and static-image size limits remain; the charged row
cost includes edge traversal and both row initialization and painting.
Clipping, sample-center coverage, opposing contour holes and transparent
backgrounds are preserved. The XML allowlist and rejection of active
constructs are unchanged.

The W3C Standards snapshot now shows both search and account SVG icons;
243 desktop pixels changed, confined to their header regions, with no
other desktop changes. The mobile capture changed 228 pixels. Six
earlier IANA, portfolio and LendLoop desktop/mobile PNGs remain
byte-identical. 269 Blood tests, check, native renderer build and
session/viewport/link integrations passed. Lint still reports existing
warnings. General SVG transforms, CSS integration, clipping paths and
anti-aliasing remain incomplete.

### Portable fallback font punctuation

Regenerated both bundled Liberation Sans-derived raster assets from the
same verified OFL inputs using the Blood generator. Each contains 26
additional punctuation/symbol glyphs (including en/em dash, typographic
quotes, ellipsis and euro) with actual proportional advances. The
original 344,736 decompressed Latin-1 mask/advance bytes in each asset
are exactly unchanged. Additional records are bounded by a 29-code
allowlist, validated for size, uniqueness and valid pixel masks.
No external filesystem or font service is granted to the renderer.

The W3C Standards text now displays its typographic dash characters
instead of question marks. CJK, bidi, complex-script shaping and
per-glyph multi-face fallback remain open. 270 Blood tests, check,
renderer build and native session/viewport/link integrations passed;
six earlier IANA, portfolio and LendLoop screenshots are byte-identical.
Lint retains existing warnings.

### Uniform rounded borders and replaced image masks

A single circular corner radius now clips uniform-width, uniform-color
solid borders to the difference between the outer rounded shape and the
inner inset shape. The background, border and direct image masks share
one sample-center containment predicate. Direct replaced images with
uniform content insets respect the reduced content radius without
changing layout. The zero-radius path preserves previous rendering.
All loops clip to the output viewport before integer conversion.

The W3C primary button now has a clean rounded outline instead of
rectangular border corners. The account avatar's enclosing overflow
clip is still pending; direct image corner masks alone cannot clip
arbitrary descendants. Unequal border widths/colors and elliptical or
per-corner radii remain outside this subset.

272 Blood tests, offline check, native renderer build and
session/viewport/link integrations passed. Portfolio and LendLoop
desktop/mobile PNGs remain byte-identical; IANA and W3C differ only in
the rendered corners in this step (518/440 and 545/187 changed pixels
respectively). Lint retains existing warnings.

### Nested overflow clipping shared by paint and hit testing

Represented boxes with the existing overflow-clipping flag now provide
a padding-edge rectangle plus a bounded circular radius for uniform
borders. The renderer pushes/pops a clip stack around content and
descendants; cumulative viewport bounds reject pixels outside nested
rectangles and circular corner predicates reject the remaining pixels.
This operates through the common RGBA blending path, not temporary
full-viewport layers. Scope depth is bounded at 257; failed pushes
suppress that subtree. Link hit tests apply the corresponding geometry
before descending. Borders and backgrounds are painted before the
descendant clip; siblings retain their own paint/hit scope.

The previously square image inside the W3C account avatar's rounded
overflow container now clips correctly, in addition to the rounded
primary button. Four portfolio/LendLoop desktop/mobile frames remain
byte-identical. IANA frames differ at clipped pixels; no new clipping
authority or remote script execution is enabled. 274 Blood tests,
offline check, native renderer build and session/viewport/link
integrations passed. Lint still reports warnings/advice.

This is a bounded ordinary represented-box profile: independent
scroll containers, overflow-axis distinctions, root overflow propagation,
positioned-descendant escape rules, nonuniform corner radii and
transformed ancestor clipping semantics remain unimplemented.

### Shared per-glyph fallback for author fonts

Computed font metrics now retain a coverage bit matching each glyph
advance and mask. If a selected author face lacks a scalar, the
bounded proportional fallback selects the corresponding bundled
regular or bold face, if available, for both layout advance and pixel
painting. The author face retains precedence for covered scalars.
Explicit monospace fallback and the original bitmap replacement for
still-uncovered characters remain unchanged. The fallback mask is
vertically centered within the primary face's line box. This is not
general font-family list resolution, shaping, language-dependent
fallback or a full baseline model; SVG text retains its prior profile.

A synthetic author font that contains A but omits B now produces the
same B width and pixels as the trusted bundled sans reference, while
its own A stays distinct; explicitly requesting monospace preserves
the legacy missing-glyph width. 275 tests, offline check, renderer
build and native session/viewport/link integrations passed.

Six earlier W3C, IANA and portfolio desktop/narrow captures are
byte-identical. LendLoop's loan-lifecycle arrows now use the actual
bundled arrow glyph and advance instead of the bitmap replacement;
both desktop and narrow renders were checked. This foundation permits
additional bounded script fallback faces later without granting the
sandbox access to host font files or network sources.

### Bounded East Asian author glyphs

The source-selected supplemental glyph allowlist now includes BMP
Han (basic/extension A and compatibility ideographs), precomposed
hiragana/katakana/Hangul syllables, selected East Asian punctuation,
and fullwidth/halfwidth forms. The resource must actually supply each
glyph; deduplication, 32 source-selected scalars, 61 maximum additional
glyphs, byte budgets and raster limits are unchanged. Combining kana
marks, Jamo, supplementary Han, vertical text and general shaping
are not supported by this extension.

A deterministic synthetic TTF fixture maps the same original glyph and
advance to A and individual Han, kana and Hangul codepoints. The native
renderer yields identical RGBA frames, not just matching text dumps.
A separate local synthetic page supplied a small TrueType subset of
Droid Sans Fallback (Apache-2.0; Google Corp., original file SHA-256
acb6440a713d880a13a21b468ba7cd43f5a2b2934972e51be791c880730777b8).
The screenshot shows real Japanese and Chinese glyphs, ideographic
spacing and punctuation. The font file is not bundled or committed;
the sample resource was generated for offline testing only.

276 Blood tests, offline check, native build and session/viewport/link
integrations passed on the merged #12 base. Eight prior W3C, IANA,
portfolio and LendLoop captures are byte-identical. W3C still lacks
Chinese/Japanese glyphs because its bundle has no CJK face. A trusted
portable script fallback remains the next prerequisite; do not use
unrestricted system-font filesystem access.

### CSS pre-wrap and pre-line flow

The bounded inline engine now distinguishes both whitespace modes
from the previous aliases to `pre` and `nowrap`. Pre-line collapses
ordinary spaces and preserves explicit line breaks, including empty
lines; pre-wrap preserves space positions and supports soft wrap after
spaces. CRLF is a single forced segment break. Per-text-node intrinsic
width measures the longest forced line, respecting the selected glyph
advances. Existing four-space tab approximation is retained.

Three new unit regressions check exact line positions, whitespace and
intrinsic widths. A native IPC test observes the red marker block's
actual pixel position after the paragraph (60px for pre-wrap; 100px
for pre-line). 280 Blood tests passed, offline check/build and native
session/viewport/link passed. Eight prior public-site captures were
byte-identical. IANA's acquired CSS includes pre-wrap declarations;
the captured viewport did not change. Complex mixed-font/node
intrinsic line measurement, full hanging-space and break-spaces
semantics, tab stops and Unicode line breaking remain pending.

### Trusted portable East Asian fallback

The licensed embedded subset of Droid Sans Fallback Full covers
5,361 cmap mappings (GB2312/JIS X 0208 level 1, kana and forms).
The compiler embeds compressed source; runtime uses the existing
Blood TrueType decoder and appends only selected glyphs to the portable
32×48 regular/bold atlases, at most 32 additional selected scalars.
It retains portable sans line metrics and uses the same regular CJK
outlines for both weights. Glyph selection is still based on bounded
literal HTML source and has no language-dependent variants or shaping.
Uncovered codepoints, including Hangul without an author face, keep the
legacy replacement behavior. Explicit monospace behavior is unchanged.

The asset regenerates byte-for-byte using documented pinned input and
tool versions; its Apache-2.0 notices travel in the release license
directory. No runtime file authority or author budget is added.
The native integration checks distinct Han/kana pixels without an
author font, and prior author glyph precedence remains pixel-identical.
277 Blood tests and offline check/build/session/viewport/link passed.
W3C Japanese and Chinese labels and IANA Chinese/Japanese table rows
now show real glyphs across both tested viewports. Four portfolio and
LendLoop viewports remain byte-identical. The other scripts in the
IANA table are still incomplete.

### Initial DOM-based glyph selection

Instead of sampling raw source, the session renderer prepares one
parsed document and selects bounded candidate glyphs from its decoded
text nodes and image alt attributes in document order. It ignores
comments and head/script/style/title/template subtrees, plus unrelated
attributes. The same document is used to open the session; no second
HTML parse is needed. Iterative traversal is bounded to 65,536 visited
nodes and pending entries, original HTML to 64 KiB for selection, and
the existing 32 distinct supplemental glyphs globally. No font file,
network or new IPC authority is added.

Unit tests reproduce a head/script/comment that previously consumed the
glyph budget and verify decoded CJK numeric references and alt text.
The native integration compares exact RGBA frames for literal CJK,
decimal/hexadecimal references, and unrelated Cyrillic metadata before
the visible content. 278 Blood tests, offline check, build and native
session/viewport/link suites passed; all eight prior site captures
are byte-identical. This does not evaluate computed visibility or CSS
pseudo-element content, nor dynamically extend the atlas after scripts.

### Initial CSS inter-word justification

The cascade now recognizes and inherits `text-align: justify` in the
existing horizontal left-to-right layout. The line builder distinguishes
soft wraps from explicit breaks and the final line. Only positive free
width on soft-wrapped lines is spread evenly across internal collapsed
word spaces. Both text runs and atomic inline boxes after a space move
by the same cumulative offset; widths, line heights and line-breaking
decisions remain unchanged. Preserved spaces, overflowing words,
single-item lines and forced/final lines are not stretched. The pass
is linear in line items. At this stage, `text-align-last` was still
pending (implemented below); language-specific justification, glyph
expansion, bidirectional and vertical typography remain pending.

Four native regressions cover justified text, explicit line breaks,
inheritance, pre-wrap and overlong words. The optional
`tests/text_justify_reference.py` compares actual native Bloodium PNG
pixels against Firefox headless using a trusted local four-line fixture
with colored atomic inline words. Both engines produced the same
justified marker ranges (x=0–29, 45–74 and 90–119); final/forced lines
were ragged, with expected differences from font metrics. No browser
or additional library is included in the Blood product.

### Initial CSS word spacing

The cascade now recognizes inherited `word-spacing` of `normal` or a
supported absolute/font-relative length (including `px` and `em`),
resolves lengths after font size, and handles inherited and initial
computed values. The existing font-selection metric path adjusts only
ASCII space advance, independently from letter spacing. Normal wrapping,
collapsed whitespace, preformatted spaces, intrinsic width measurement
and justified inline positioning therefore share the same metric without
stretching glyph ink. Lengths are bounded to −64…128 CSS px and combined
advances retain the engine's existing quarter-cell minimum. Percentages,
non-ASCII word separators, shaping-specific spacing and negative total
advances remain outside this subset.

Four native tests cover computed font-relative values and inheritance,
normal reset, signed lengths, unsupported percentages, letter spacing,
collapsed/preformatted spaces, word positions, intrinsic widths and
wrapping. The optional `tests/word_spacing_reference.py` compares actual
native Bloodium and Firefox PNG marker pixels using a local fixture. Both
engines agree on the relative change in marker position `[0, +12, −4,
+12]` pixels (normal, positive font-relative length, negative length,
and inherited spacing); absolute baseline gaps differ by two pixels due
to the selected fonts. No browser or additional product dependency is
introduced.

### Independent final-line alignment

The horizontal left-to-right inline cascade now recognizes inherited
`text-align-last: auto | start | end | left | right | center | justify`
independently of `text-align`. Explicit values apply to the final line
and to lines ending in a forced break; soft-wrapped lines continue to
follow `text-align`. The default `auto` retains ordinary alignment,
except that justified text uses start-aligned final and forced lines.
Explicit final-line justification shares the existing collapsed-space
distribution pass, including atomic inline boxes. No extra glyph
expansion, whitespace shaping or layout pass is introduced. Alignment
continues to distribute only positive free width in this laboratory
subset; bidirectional/vertical alignment, language-specific
justification, overflow alignment and full CSS Text conformance remain
pending.

Four native regressions cover cascade/reset/invalid input, inherited
alignment, explicit forced/final alignment versus soft wraps, explicit
final-line justify and the default auto behavior. The optional
`tests/text_align_last_reference.py` compares actual Bloodium and Firefox
PNG pixels using a trusted local fixture. Both renderers place the
right-aligned final marker at x=90–119, the justified soft-wrapped
markers at x=0–29, 45–74 and 90–119, and the explicit final justified
markers at x=0–29 and 90–119. The initial marker of the right-aligned
two-word forced line differs by two pixels due to the font metrics, as
expected; its right edge matches exactly. Neither Firefox nor any new
library enters the product.

### CSS break-spaces whitespace flow

The cascade now distinguishes inherited `white-space:break-spaces`
from `pre`, which previously aliased the two modes and prevented
wrapping entirely. Preserved ASCII space tokens remain measurable at
the beginning/end of lines and provide a break opportunity after every
separator. The first space after a word participates in its unbreakable
segment for wrapping and min-content measurement. Subsequent preserved
spaces wrap without being discarded; whitespace-only batches retain
their line height. Maximum intrinsic measurement preserves spaces and
resets at explicit line endings. Existing `pre`, `pre-wrap` and
`pre-line` behavior is unchanged. The existing four-space tab
approximation, general Unicode line breaking, exact mixed-node
intrinsic sizing and advanced CSS Text semantics remain incomplete.

Five native regressions verify mode inheritance, separation from pre,
preserved wrapping and trailing spaces, leading spaces on the next
line, forced breaks, whitespace-only lines, first-separator fitting
and intrinsic dimensions. The optional
`tests/break_spaces_reference.py` renders a trusted local fixture
through the native Bloodium entry point and Firefox headless, measuring
the actual colored marker pixels after each paragraph. Both engines
place the markers at y=40, 85, 130 and 155, covering wrapping, trailing
space lines, explicit breaks and the unwrapped `pre` control case.
No Firefox component or new dependency is included in the product.

### Initial CSS case transformation

The cascade now recognizes inherited `text-transform: uppercase |
lowercase | none` independently of font selection, with reset and
explicit inheritance handling. Display strings use the pinned Blood
standard library's simple case mappings when both input/output scalars
are in Latin-1. This covers ASCII and Portuguese accented pairs without
requesting extra glyphs outside the base portable font coverage.
Upper/lowercase presentation never mutates the parsed DOM. Text tokens,
decorated single-word inline leaves, generated content, intrinsic
max/min content sizing, proportional glyph measurement and painted text
share the transformed display strings. The default `none` path retains
the original text without allocating a transformed buffer.

Locale-specific rules, multi-scalar expansions (such as sharp-s to SS),
`capitalize`, other script mappings and cases outside the base glyph
coverage remain unsupported, and out-of-scope scalars remain unmodified.

Four native regressions verify inheritance/reset and invalid values,
original DOM preservation, decorated inline text, proportional font
metrics, wrapping and intrinsic sizing, and out-of-scope scalar behavior.
The optional `tests/text_transform_reference.py` compares actual native
Bloodium and Firefox screenshots of a trusted local portfolio-style
fixture containing Portuguese headings, flex navigation labels, a
decorated inline label, generated text and lowercased body text. In
each renderer, the CSS-transformed raster is pixel-for-pixel identical
to its own literal-case equivalent (zero mismatched channel bytes).
The native headless DOM dump retains the original case; its rendered
text dump displays the transformed case. The comparison does not claim
that the two independent font rasters are themselves identical.

### Concrete replaced-image geometry

Portfolio and LendLoop stylesheets use `object-fit: contain`; the W3C page
also uses `cover`. Previously all decoded images filled the content box
independently along each axis. The paint stage now computes concrete object
size and axis position without changing element layout dimensions. The
native session renderer and Firefox agree on the geometry demonstrated by
`tests/object_fit_reference.py` (21 solid-color interior samples); this does
not claim identical filters, antialiasing, or full CSS Images conformance.


### Fixed and percentage Grid tracks

The real W3C stylesheet defines desktop article/related columns
`67.143% 25%` with a `7.857%` legacy column gap. The prior parser refused
the track list and produced one 560px column in the isolated fixture instead
of the intended 376px and 140px columns. The new bounded concrete sizing
resolves those percentages against the full content box, reserves the
44px gap and positions the second column at x=420px. Mixed physical/fractional
tracks consume only the positive remaining space; fixed widths are not
normalized or shrunk when their total plus gaps exceeds the container.

The user's public consulting page (`https://melky.tech/en/consulting/`)
returned HTTP 200 through the existing bounded public HTTPS worker, with
its 33,607-byte stylesheet. The actual `#prices` section uses
`40% 54%` and `gap:6%`; at a 1280px viewport its 1139.2px content box
previously placed both 1139.2px-wide children vertically at x=70.4.
Against the identical captured HTML and inlined CSS with scripts disabled,
the new layout places the two children at x=70.4 and 594.432, widths
455.68px and 615.168px, on the same row. The page also uses
`52% 41%;gap:7%` for its service-grid and 100% responsive columns.
The service network remains hidden with scripts disabled; no interactive
page parity is claimed. These measurements concern layout geometry, not
font, image or full-page visual identity.

The gated `tests/grid_percentage_reference.py` compares 31 actual native
PNG geometry samples against expected colors, and its optional isolated
Firefox reference matches all 31. Unit regressions include fixed and
fractional mixtures, over-100%/zero fixed tracks, overflow, alias cascade
reset, mixed intrinsic auto and spanning rows, and responsive 100% tracks.
Complex named areas, general track sizing and indefinite cyclic percentage
row gaps remain unsupported; the latter resolve to zero in this profile.
