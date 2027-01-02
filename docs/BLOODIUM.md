# Bloodium architecture decision

**Historical ADR-001; superseded by [ADR-003](REPOSITORY_SPLIT.md).**

Bloodium is an independent Blood implementation of browser-platform behavior, inspired by Chromium's process and layering architecture. It is not Chromium translated mechanically and makes no compatibility, affiliation, or ABI claim. HematoBrowser is the first embedder. HematoOS may later embed Bloodium through a constrained host interface after the portable contract stabilizes. The engine now owns its own source and test suite; HematoBrowser pins it as a submodule.

The full [historical v2 engineering specification](https://github.com/melkyfb/HematoBrowser/blob/main/docs/SPECIFICATION_V2.md) defines 32 requirement domains, release gates, and verification evidence.

## Working boundary

```
app/headless        app/broker → sandboxed renderer → app/browser
      |                    |
      +---- Bloodium API --+
                |
      HTML → DOM → JS subset → CSS → Layout → Paint → CPU RGBA/PNG

Resource acquisition, files, and current HTTP/1.1 remain outside Bloodium.
```

`bloodium.render(html, width, height, run_js)` accepts already-acquired trusted HTML at caller-validated viewport dimensions. It returns a `Page` containing document, computed styles, layout, script diagnostics and step count. `serialized_dom`, `rendered_text`, `layout_tree`, `raster`, and `screenshot_png` are reusable outputs without filesystem, network or window permissions. The API is experimental and exposes internal types; do not freeze an external ABI. Existing headless flags and behavior are retained. The experimental GUI displays a validated fixed-size RGBA frame after a one-shot broker/renderer exchange; no HTML or JavaScript enters the shell. The render call has no direct external resource access but is **not** an OS sandbox, and this API must not be used for hostile content. No concurrent mutation, incremental reload, remote resource fetching, or interactive event loop is claimed.

## Chromium reference mapping and incremental delivery

| Chromium concept | Bloodium direction | Current evidence |
| --- | --- | --- |
| Blink | HTML/DOM/CSS/layout modules behind renderer boundary | Partial static subset including linked CSS, bounded viewport media queries, custom properties and basic grid |
| V8 | Own ECMAScript and Wasm runtime | AST interpreter, ES5-like subset only; no Wasm |
| Skia / compositor | CPU raster then validated display lists and GPU compositor | CPU bitmap font and bounded TrueType atlas, static PNG/JPEG/WebP, RGBA |
| Mojo / content | Versioned typed IPC and broker-owned renderer lifecycle | One-shot BLDM plus persistent BLS1/BLS2/BLS3 per-document typed click/scroll/resize/RGBA and bounded document/resource stream; no authenticated multi-origin channel |
| Network Service | Separate process with Fetch, DNS, HTTP, TLS/PKI | Strict HTTP/1.1 subset, dedicated bounded acquisition worker, experimental public HTTPS with pinned unaudited TLS and restricted same-origin resources |
| Browser shell | HematoBrowser (Linux/Windows) | Linux X11/XWayland public laboratory with adaptive chrome, keyboard shortcuts, fixed 800×600 compatibility mode plus bounded responsive viewport, verified HTTPS address/history/same-origin clicks; four bounded tabs with independent history and snapshots; no production browsing |

The first [one-shot broker/renderer protocol](IPC_V1.md) has now been implemented, verified in the laboratory. It is supplemented by the preliminary [Linux renderer seccomp filter](SANDBOX_LINUX.md), not a complete audited sandbox or persistent service layer. The next milestone is not feature parity: split navigation coordination from rendering, add a deny-by-default renderer process with bounded IPC and authenticated document epochs, and implement Blood platform adapters in Linux/Windows. Require tests proving a hostile renderer cannot access files or network, malformed IPC is rejected, and a crash leaves the shell alive. Then connect CPU surface, address bar, tabs and local navigation. Only after those gates extend HTML/CSS, script & event-loop semantics, external resources, Wasm, and TLS. Continue reference-driven standards tests and fuzzing; defer JIT, GPU, HTTP/3 and advanced APIs. Never port a C shim as a shortcut; fix missing Blood capabilities upstream or in the fork.

See [the historical four-part delivery](https://github.com/melkyfb/HematoBrowser/blob/main/docs/BROWSER_VERTICAL_SLICE.md) for current verified milestones. Next prioritize actual page fidelity (font metrics/shaping, higher-resolution font rasterization, complete variable-font selection, SVG, CSS line wrapping and responsive layout), then deeper tab/document isolation, asynchronous renderer scheduling and native platform adapters, before additional extension work.

## Native agent interface (accepted direction, not implemented)

[ADR-002: Hemato Agent Bridge](https://github.com/melkyfb/HematoBrowser/blob/main/docs/AGENT_BRIDGE.md) defines a first-party MCP
server in Blood with scoped, revocable agent grants, headless or visible
presentation of a shared live session, and exclusive human handoff for
login or other user-required interaction. An agent may propose a mode;
the user's restrictions and browser broker always have authority.
MCP belongs to the browser's trusted host/broker boundary, not the
portable engine or page renderer. The initial implementation is a
fixture-only read-only lab; production browsing and credential-handling
gates remain unchanged. Extension support is independent.

## References and provenance

- [Chromium source tree](https://github.com/chromium/chromium)
- [Chromium process architecture](https://www.chromium.org/developers/design-documents/multi-process-architecture/)
- [Chromium process model and site isolation](https://chromium.googlesource.com/chromium/src.git/+/HEAD/docs/process_model_and_site_isolation.md)
- [Chromium Mojo and services](https://github.com/chromium/chromium/blob/main/docs/mojo_and_services.md)
- [WHATWG HTML](https://html.spec.whatwg.org/), [WPT](https://web-platform-tests.org/), [ECMAScript](https://tc39.es/ecma262/), [Test262](https://github.com/tc39/test262), [Wasm specification](https://webassembly.github.io/spec/)

No Chromium source was copied. If later porting code rather than implementing from standards, record source file, pinned commit, applicable license, attribution, and review before incorporation; do not assume the top-level license covers every third-party dependency.


## CSS white-space wrapping profile

The inline layout now distinguishes `pre-line` (collapse horizontal
whitespace, preserve segment breaks and permit soft wrapping) and
`pre-wrap` (preserve horizontal whitespace and segment breaks, allow
soft wrapping after spaces). The simple per-text-node intrinsic width
uses the longest forced line. CRLF is treated as one break. This is
not complete CSS Text whitespace: precise hanging-space alignment,
tab stops, cross-node intrinsic line measurement, break-spaces and
international line breaking remain outside this profile.

## Extension platform direction

Chrome Manifest V3 compatibility is now an explicit requirement. Keep extension
principals, permission decisions and worker lifecycle outside the page
interpreter. A separate trusted profile module owns durable snapshot I/O;
renderers never acquire filesystem capabilities or restore grants from disk.
A synthetic isolated realm now exposes bounded native Chrome API calls
through a browser-owned, document-bound capability snapshot; no storage or
manifest data is passed to an ordinary page realm. The transaction lab
requires successful execution and a second broker validation before changing
its own storage and the DOM; durable disk snapshots remain broker-owned.
See the [MV3 compatibility roadmap](EXTENSIONS_MV3.md).


### Future embedder focus policy

A user-initiated link open may activate HematoBrowser; background agent-driven
navigation defaults to preserving the user's current foreground application.
Validate on the real desktop with a focused text editor, a synthetic background
navigation that must not steal focus, then an explicit user-opened link that
must activate the intended browser. No global focus policy changes are required
for this milestone; visual redesign remains deferred.

Grid and flex presentation advances are tracked in
[rendering fidelity](RENDERING_FIDELITY.md), with explicit subset limits.

The post-alpha.5 laboratory renderer prioritizes two visible author faces
within existing acquisition budgets and rasterizes Latin-1 external glyphs
to bounded 64x96 cells. Atomic inline margins and exact-fit wrap tolerance
improve real-site layout without any additional product-language runtime.

## Distribution and updates

Installers are packaging around the same native binaries, never a separate
browser implementation. Linux system packages use the package manager's
ownership and privilege boundary; the portable installer is per-user and
non-overwriting. Windows Installer manages the headless CLI, with the EXE
wrapping the same MSI. The [update architecture](https://github.com/melkyfb/HematoBrowser/blob/main/docs/UPDATES.md) keeps release
discovery separate from privileged installation and prohibits unsigned
automatic execution. The engine remains independent of GitHub, package
managers and native installer tooling.

The post-alpha.6 typography milestone adds bounded inherited CSS
letter-spacing resolved with the final font size, sharing the measured
advance with raster placement. Full shaping and line balancing remain
future work.

Balanced text wrapping preserves greedy line count and containing-block
alignment while optimizing legal whitespace breaks within fixed word and
line budgets; other inline formatting contexts retain ordinary wrapping.

A test-only Firefox reference renderer now exercises the exact acquired
resource bundle with scripts disabled; Bloodium does not depend on it.
Font vertical metrics, flexible height alignment, positioned padding boxes,
and font-relative size constraints are implemented in Blood.

Variable author faces now expose a bounded three-weight (400/550/700)
profile with nearest-weight selection and unchanged resource download quotas.

The layout engine now supports positive main-axis flex auto margins and
bounded flex basis, plus short mixed intrinsic/fractional grids with
anonymous text and auto-placed row spans.

Font-dependent CSS lengths are resolved after the cascade determines
font size; computed absolute line height remains fixed when inherited.

Block auto margins and adjacent sibling margin collapse improve internal
article layout; a bounded author glyph extension renders up to 29 common
Unicode punctuation/symbol characters beyond Latin-1 when present.

Generated literal before/after content is isolated from the DOM and
cascade-limited. Arrow fallback masks, column flex alignment and bounded
leaf quarter-turn transforms improve responsive content; general
pseudo-element boxes and transform composition remain future work.

Native rectangular HTML tables use bounded shared column sizing and
row/group layout; spans, captions and full table sizing/border rules
are outside this first profile.

CSS math supports bounded scalar products/division before sums. Flex
row-reverse preserves source order and improves the automatic minimum
for definite preferred widths. OKLCH uses clipped 8-bit sRGB conversion
and modern RGB accepts slash alpha. Full standards coverage remains open.

The bounded font-source selector prefers upright faces on equal
coverage, and an unsized unavailable image can render its HTML alt
text. Full font-style matching, complex-script shaping and external SVG
remain outside this profile.

The raw TrueType input cap is 2 MiB, with 2.5 MiB aggregate and two
resources; compressed WOFF profiles retain 512 KiB reconstructed caps.
Up to 32 source-selected simple-script scalars supplement the existing
fixed glyph set. No change to process authority or sandbox limits.

An initial inert external SVG profile uses the pinned Blood XML scanner
to build a separate allowlisted tree and rasterize it under fixed shape
and image budgets. It does not import DOM or execute scripts, resolve
references, expand entities or process DTDs.

A bounded float-only row formatting profile supports physical
left/right, clear and wrapping for groups of floated siblings; full
float exclusion around prose remains outside this profile.

Decorated single-word inline leaves retain width, paint and a real DOM
hit target while vertical decoration does not expand the parent line.
General fragmented inline formatting remains outside the profile.

The float-only profile distinguishes normal block height from enclosing
formatting-context overflow containment. Normal line height resolves
from the selected author face ascent/descent/line-gap while explicitly
specified values and bundled fallback metrics remain unchanged.

Horizontal LTR logical properties resolve before the cascade. Relative
positioning offsets the visual subtree without relocating normal-flow
siblings. Provably empty clips suppress painting and hit targets while
leaving DOM/layout intact. RTL/vertical writing modes and full clipping
geometry are not implemented.

The inert SVG path renderer supports reflected smooth cubic/quadratic
controls and bounded scanline nonzero winding for compound fills. The
existing point, shape, work and static raster limits remain in force;
no external references or active SVG constructs are enabled.

The portable sans fallback atlases now include 26 supported Unicode
punctuation/symbol glyphs each, generated from the original pinned OFL
inputs. Their bounded extension preserves the base Latin-1 records
and introduces no runtime font-file access.

Uniform circular corner geometry is shared by the bounded background,
solid uniform border ring and direct replaced-image mask. Elliptical
and per-corner radii, mixed-width borders and ancestor overflow
clipping remain outside this profile.

Ordinary represented overflow-clipping boxes now establish bounded
nested padding-edge paint and descendant hit-test regions, with
circular corner masks for uniform borders and cumulative viewport
bounds. Independent scrolling, positioned escape and full transform/
overflow-axis semantics are not yet implemented.

Author face coverage now participates in both layout and painting.
Missing scalars use the corresponding trusted bundled regular/bold face
when covered and proportional fallback is requested. Explicit monospace
and uncovered replacements retain their previous profile; no font-file
authority or general script shaping has been added.

The bounded source-selected author font profile now also recognizes
BMP East Asian text scalars where the acquired face contains their
glyphs. It does not increase resource budgets, infer arbitrary
complex shaping or probe OS font directories.

A compile-time Apache-2.0 TrueType subset supplies portable selected
Chinese/Japanese glyphs when an author face is missing them. The subset
uses GB2312 and JIS X 0208 level 1 plus bounded kana and punctuation/forms,
not an arbitrary site-specific list. It is decompressed only on demand
(1 MiB bound) and contributes only up to 32 selected scalars using the
existing regular/bold atlas profile. The same regular CJK masks are used
for both weights with portable sans line metrics. No host files,
arbitrary fallback discovery, extra author bytes or language-specific
shaping are introduced. See [asset provenance](licenses/CJK_FALLBACK.md).

Initial renderer sessions now select candidate supplemental glyphs from
the decoded DOM in document order, not from raw HTML bytes. Comments,
head, script, style, title, template and arbitrary attributes no longer
consume the selection budget; image alt text participates. The same
parsed DOM is passed to session opening. The 64 KiB source limit,
32-scalar selection and separate author/trusted font resource caps
remain unchanged. This is an initial-tree selection, not computed
visibility, CSS generated content, dynamically changing glyph caches
or general text shaping.


### Native page presentation

The laboratory X11 shell maintains a bounded server-side pixmap for
the validated raster. Uploads target that drawable, never the visible
window; presentation uses one XCopyArea and redraw fills only uncovered
margins. The wheel queue coalesces rapid input into an absolute offset
and can display up to three renderer-validated intermediate steps.
No renderer authority, protocol limits or sandbox rules changed.
This is CPU raster presentation with a retained backing drawable, not
Chromium-style GPU layer composition or incremental tile rasterization.


### Initial incremental vertical raster

The document session retains one bounded previous viewport only when its
paint tree is scroll-reusable. An overlapping integer scroll moves
unchanged RGBA rows and renders the exposed document-space strip; a
non-overlapping jump, resize, or JavaScript mutation invalidates reuse.
Fixed-position content, inline SVG and rotated scratch layers
conservatively retain the full-render path. This preserves the existing
renderer/broker boundary and native protocol; each response remains a
complete correlated frame. Tiled damage tracking, fixed-layer
composition and incremental upload are not yet implemented.


### Fixed-position and SVG row damage

The renderer retains the same bounded previous viewport, plus a small
per-layout damage profile. During a scroll, both real and shifted old
fixed positions are invalidated, and visible inline SVG spans are
repainted at their original logical viewport coordinates. The updated
document is painted in normal order into complete disjoint row bands,
so clipping, overlapping content and transparency do not depend on a
separately reordered fixed layer. No changed protocol or renderer
capabilities; entire correlated RGBA frames still go to the broker.
Rotated scratch layers, an exhausted planning bound, and a fully damaged
viewport retain full rasterization.

### Compact scroll IPC

The renderer returns either the existing full raster or a bounded BLS4
set of changed row bands for an explicitly requested scroll. The
trusted broker validates the prior frame identity, dimensions, scroll
delta and complete exposed-row coverage before reconstruction. UI
painting, isolation, URL/link authority and size limits remain
unchanged. See [Session protocol](SESSION_PROTOCOL.md) for the layout
and validation rules. This is a reduction in pipe traffic, not
incremental GPU presentation.

### Main-axis flex alignment

Positive free space is distributed after fixed main-axis gaps and auto
margins, using shared row/column calculations for around/evenly spacing.
Column-reverse retains the measured source-order tree and translates
item subtrees rather than reversing paint order. See the
[verification and scope in STATUS.md](STATUS.md#flexbox-main-axis-alignment-and-column-reversal).


### Wrapped-row cross-axis flex alignment

Explicit non-stretch `align-content` positions wrapped horizontal flex
lines after natural layout using the clamped content height, fixed
row gaps and shared positive-space distribution. The entire measured
subtree moves with its line; a single-line nowrap container is unaffected.
See [reference pixels, regressions and limits in STATUS.md](STATUS.md#flexbox-wrapped-line-cross-axis-alignment).


## Optional Bloodium Embedded Framework

[ADR-004](EMBEDDED_FRAMEWORK.md) adds the separate trusted
`bloodium.embed` package: an opaque linear handle for one bounded broker
session, synchronous frame tokens, transactional replacement and typed
input. Existing pure engine and direct broker APIs remain available.
The Linux example is independent of HematoBrowser and never executes
page scripts, fetches a URL, or commits navigation.

[ADR-005](BEF_MULTI_VIEW.md) adds explicit application-scoped view identities;
independent renderer sessions reject cross-view input regardless of generation
and sequence. The host must allocate unique issuer namespaces. No new privileges
or renderer wire formats are introduced.

### Multiple text decoration lines

The CSS cascade preserves a bounded list of underline, overline and
line-through as independent flags through layout and paint; `none` clears the
list. The shorthand is parsed as one declaration rather than competing
single-line declarations. Native painting uses the existing solid,
current-color stroke approximation. This is not the full CSS Text Decoration
module: authored decoration style, color, thickness, skip-ink and standard
descendant propagation are intentionally outside this checkpoint.

### Replaced image object sizing

For explicitly sized decoded image elements, `object-fit` implements all five
basic modes while leaving the CSS content box and surrounding layout unchanged.
`object-position` supports one or two basic axis keywords and bounded lengths
or percentages; percentages resolve against box minus concrete object size.
Paint clips to the content rectangle (including the existing uniform radius)
using the viewport-bounded raster sampler. The Linux release gate exercises
real PNG resources through the sandboxed BLS2 worker, and an optional Firefox
reference checks the same geometry. Responsive source selection, full
intrinsic sizing, complex position syntax and higher-quality resampling remain
outside this milestone.


### Concrete Grid columns and definite-axis gaps

The explicit column parser accepts up to eight fractional, intrinsic-auto,
fixed pixel, or percentage tracks, including bounded single-track repeat.
Percentage tracks resolve against the grid content width, not the remainder
after gaps. Fixed tracks are reserved before distributing positive available
space to fractional tracks, and only intrinsic-auto tracks stretch when no
fractional tracks remain. Over-constrained fixed tracks retain positive
sizes instead of shrinking or assigning negative fractional widths. A
zero-length fixed track is distinct from intrinsic auto.

Column/row gaps retain px or bounded percentages through the cascade. Legacy
grid-column-gap, grid-row-gap and grid-gap aliases share the same properties;
shorthand changes both axes atomically, and resets do not inherit by default.
Percentage horizontal gaps resolve against laid-out content width; percentage
row gaps use the definite preferred/explicit height available to the existing
grid/flex path, or zero when that base is indefinite. Full cyclic percentage
row-gap handling, named grid lines, complex repeat/minmax, complete
intrinsic track sizing and definite row sizing remain outside this subset.
Existing sparse placement bounds and old large-grid fallback are preserved.

### Named Grid template areas

The laboratory supports quoted `grid-template-areas` rows (including adjacent
quoted rows in minified CSS), dot-only null cells, and single ASCII custom
identifiers in `grid-area`. The template is bounded to eight rows, eight
columns, eight distinct names and 24 bytes per exact case-sensitive name.
All named areas must be rectangular; malformed, disconnected or oversized
templates are rejected without overwriting the preceding valid declaration.
`none`, `auto` and supported CSS-wide resets retain a non-inherited default.

All definite named items reserve their cells before sparse row-major
auto-placement, even if later in source order. Multiple items may occupy
the same area, preserving order-modified document paint order. Rectangular
areas can span columns and auto-sized rows. Additional unsized columns
created by a template use intrinsic auto tracks; concrete existing columns
retain their sizes. The existing 128-item/256-row advanced placement budget
continues to apply, with the existing large-grid fallback outside that bound.

Native and isolated Firefox headless screenshots agree on 22 exact interior
geometry samples. The fixture exercises out-of-order items, auto placement
into a hole, overlapping items, row/column spans, template-only implicit
auto columns, invalid declarations and resets. Named-line syntax, numeric
`grid-area` shorthand, mixing named areas with overriding numeric lines,
unknown-name implicit line creation, escape/non-ASCII identifiers,
comprehensive intrinsic sizing and definite row tracks are not implemented.
An unresolved named area follows the existing bounded auto-placement path.

### Bounded DOM click dispatch

Trusted-local scripts now observe document/element capture, at-target and
bubble phases for native and programmatic click dispatch. The ancestor path
is captured before callbacks, so moving a target does not redirect an
ongoing dispatch. Each target/phase snapshots its listener extent; removed
entries are skipped, registrations during that invocation are deferred, and
`once` retires before callback reentry. Duplicate identity includes node,
event type, function and capture flag; removal uses the same identity.
Boolean or supported dictionary options provide `capture`, `once` and
`passive`. The dispatcher exposes canonical `target`, `currentTarget`,
`eventPhase`, `bubbles`, `cancelable` and `defaultPrevented`; native state is
not writable through page assignments. Current target/phase reset after
dispatch. `stopPropagation` preserves other callbacks within an invocation,
whereas `stopImmediatePropagation` stops them; passive callbacks cannot
cancel the default action. Browser-owned navigation is unchanged.

Bounds: 2,048 listener registrations (including stable tombstones), 4,096
dispatches, 16 nested dispatches, 64 ancestor nodes, 128-byte event types and
shared VM step accounting for native scans, per document session. Exceeding
a bound fails the script closed; no new privileged or network API, no public
web-JavaScript enablement. Inline HTML handlers retain previous ordering
within the noncapture phase rather than full HTML handler registration
ordering. Window/lifecycle events, `Event`/`CustomEvent` constructors,
listener objects with `handleEvent`, abort signals, composed/shadow-DOM
paths and full dispatchEvent semantics remain unsupported.

The persistent sandboxed local renderer processes three actual native
coordinate clicks and paints the expected status pixels; isolated Firefox
headless runs the same source with programmatic clicks and matches all three
states. The previous renderer fails the first paint assertion. This is a
focused semantic comparison, not a claim of complete DOM or JS fidelity.
