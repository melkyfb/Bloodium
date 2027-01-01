# Four-part browser delivery
One feature branch and one final PR after all four acceptance groups. No new
extension work. This is an incremental usable-browser slice, not a claim of
complete Chromium-equivalent web standards or a security audit.

1. User-clicked HTTPS links: isolated renderer issues a bounded intent, chrome
   resolves it against the committed URL, transport enforces origin policy at
   every hop. History/cancel and stale/forged response negative cases.
2. External resources: independently bounded safe HTTPS resources (CSS, images,
   fonts) with MIME, origin, redirect, count and total bytes restrictions;
   renderer remains networkless; demonstrate actual stylesheet/image rendering
   and measurable font or explicit fallback.
3. Web engine: improve actual HTML/CSS/DOM behavior with deterministic fixtures
   demonstrating real-page layout. JS stays trusted-only until the security
   preconditions are met; no credentials, no claim of full ECMAScript.
4. Security and interface: strengthen process/IPC policy, modern responsive
   native UI with usable address/navigation/loading/error states and accessible
   shortcuts; measure rather than invent performance. Verify Linux GUI,
   Windows headless, and state platform limitations.

Track each group's checked evidence in this document. No PR until all four
have demonstrable implementation and passing local regressions. No merge or
release without separate authorization.

## Status
- 1 implemented: BLS2 static-public load mode and bounded href response, epoch/id validation, user-click only, strict same-origin URL resolution, same-origin-only redirects at worker and broker, local GUI verified. 139 Blood tests passed; full regression to rerun at final gate.
- 2 implemented (bounded first slice): linked static CSS implemented with four same-origin resources, 128 KiB per sheet / 256 KiB total, 2.5s aggregate, MIME/redirect checks and BLS2 separated canonical bundle. Cascade order verified; forged cross-origin/oversized/duplicate payloads rejected. Real IANA (8,673 HTML + 123,648 CSS bytes), melky.tech/en (32,470 HTML + 33,611 CSS bytes) returned HTTP 200 and isolated 800×600 RGBA after UTF-8 scanner fix. Raster images implemented: PNG/JPEG/WebP, same-origin, four attempts, 128 KiB per file/256 KiB aggregate, capped decode pixels, never SVG/active formats. GUI verified actual PNG and mismatch rejected. melky.tech/en received two WebP resources (111,454 and 33,074 bytes) and renderer returned a full frame. TrueType: direct same-origin @font-face URLs, typed bundle and sandboxed pure Blood outline parser/8×16 supersampled glyph atlas, CSS family selection and fallback. Original deterministic TTF fixture changes actual raster; a local 343,140-byte TrueType font changed 1,326 pixel channels versus fallback. melky.tech received CSS plus two WebP assets; no eligible direct TTF, fallback used. WOFF/WOFF2, full shaping, SVG and responsive image features remain. 147 tests and targeted GUI suites passed.
- 3 implemented (first compatible slice): bounded inherited CSS custom properties and var() fallbacks/cycles, source order across sheets, viewport media ranges and min/max/clamp/calc, fractional grid tracks, direct-parent absolute positioning, min/max height and image ratio/2 MP cap. Trusted-only JS DOM dataset/toggleAttribute/getAttributeNames with proxy/node guards. 154 Blood tests; multiple GUI/IPC regressions passed. Actual melky.tech returned 200, CSS+two WebP, full frame with portrait/text/hero visible; observed screenshot still differs from full browser (SVG, gradients, accurate typography, complete layout, remote JS pending).
- 4 implemented (desktop/security first slice, final regression below): distinct public X11 dark chrome, URL and status separated, clear navigation affordances, Ctrl+L/Ctrl+R/Alt+Left/Right/Escape, adaptive chrome and clipping on resize. Up to four tabs with independently bounded navigation histories and verified pixel snapshots; Ctrl+T, Ctrl+W, Ctrl+Tab, Ctrl+Shift+Tab and a clickable tab strip. Inactive tabs retain no renderer process or pending acquisition; switching cancels and reaps old work, shows only the selected tab’s last verified frame, and reloads using a fresh generation. Native GUI regression demonstrated independent addresses/pixels, fresh reload, and cancellation during tab switch. The 800×600 verified content frame remains fixed; no negotiated viewport reflow yet. Legacy trusted fixture geometry unchanged. XImage bulk BGRX transfer is allowed only when the LP64 ABI, format, data pointer, stride and RGB masks match; otherwise XPutPixel is used. Synthetic startup-to-first-pixel, five alternating samples on Pop!_OS/XWayland: before median 9.77 ms, after 9.99 ms (no measured improvement; mapping and polling dominate). The broker rejects forged trusted-local link intents from a remote renderer before repainting, and explicitly owns renderer process groups. Regression first reproduced the forbidden red frame, then verified the previous correct pixels survive and no navigation occurs. Public GUI tests and resize passed on Pop!_OS. Actual melky.tech/en rendered in native window (800×656 compositor-assigned size). No security audit, Windows GUI, remote JavaScript, credential browsing or complete standards conformance is claimed.

## Next, before extensions

Continue independent Blood implementation guided by Chromium's component boundaries, not a Chromium dependency. Prioritize proportional font shaping and WOFF/WOFF2, correct CSS inline line breaking and text overflow, gradients and SVG, standards-driven Flexbox/Grid and viewport reflow, then persistent tab document state and asynchronous renderer scheduling. Add selected WPT/Test262 cases with exact provenance and explicit coverage. Trusted JS remains distinct from public navigation until security gates are met. For ported reference code, preserve applicable licenses, pinned source and attributions.
