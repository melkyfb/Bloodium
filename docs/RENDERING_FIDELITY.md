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
