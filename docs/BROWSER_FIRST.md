# Browser-first development gates

**Decision (2027-01-01):** finish a useful, responsive browser first. Pause
Chrome MV3 development; preserve its tested laboratory implementations but
do not spend additional development effort on extensions until all five
acceptance gates below are satisfied. Bloodium remains a Blood-written
engine; HematoBrowser is its native Linux/Windows embedder. No Chromium,
WebKit or V8 runtime substitution. Approved system FFI stays narrowly scoped.

The current pre-alpha is not a finished browser. This roadmap supersedes
extension-first sequencing, not the technical architecture or safety
constraints. Each gate needs reproducible tests and an observed user
workflow; a prototype, a screenshot, or passing unit tests alone is not a
claim of completion.

| Gate | Required outcome | Evidence required |
|---|---|---|
| 1. Real navigation and transport | Public HTTPS, correct URL/address/origin, certificate and hostname validation, redirects, bounded/cancellable resource fetch; no secret leakage | Real public HTML, deterministic valid/invalid TLS fixtures, downgrade/private-address/SSRF denials, stalled server, GUI navigation; isolated network worker and no bypass |
| 2. Web engine | HTML tokenizer/tree building, CSS cascade/box model/grid/flex/tables/images/fonts, ECMAScript+DOM/events/promises/modules, accessibility and resource policies | Curated WHATWG/WPT and Test262 subsets with explicit pass/total, real site interaction, layout screenshots; no engine substitution |
| 3. User browser state and WASM | Cookie opt-in policy, origin-scoped storage, HTTP cache, downloads with consent, history/session restore and sandboxed validated WebAssembly | Cross-origin/expiry/credential/same-site/privacy tests; offline/cache behavior, download traversal checks; Wasm spec tests and traps |
| 4. Isolation and platforms | Multi-process site identity, strict IPC, permission/capability gates, independent renderer and network confinement, audited TLS/crypto before sensitive browsing, native Linux and Windows GUI | Adversarial negative cases, resource caps, crash recovery; cross-platform package/GUI CI, SBOM and security review |
| 5. Fast, modern interface | Native responsive tabs, address/search, navigation, favorites/history, downloads/settings, clear loading/security states, light/dark mode, keyboard accessibility and high-DPI UI | Desktop GUI tests at multiple viewport sizes, keyboard-only workflows, measured cold start, navigation latency, frame pacing and memory on representative hardware; design review with Melky |

## Delivery order

1. **Secure acquisition:** explicit static public HTTPS headless laboratory
   (implemented first in this milestone); then isolated worker, final URL
   metadata and remote static GUI navigation (implemented). Bounded nonblocking
   acquisition, explicit cancel and worker reaping are now implemented in the
   Linux lab; BLS2 raises static HTML to 64 KiB with correlated chunks.
   The deterministic offline TLS 1.3 identity, trust and validity tests
   are now implemented, including default DNS private-address denial.
   External resource streaming, asynchronous rendering, broader PKI/revocation
   policy and independent cryptographic review remain.
   Broaden HTTP semantics only
   under explicit policy. Prohibit remote scripting until isolation is proven.
2. **Web compatibility in vertical slices:** compare reproducible local and
   public fixtures, implement resource loading, CSS and DOM, then JS/WASM
   semantics. Track standards coverage, unsupported cases and regressions.
3. **Session services and containment:** do not introduce persistent
   credentials before storage/network security gates. Windows native UI and
   sandbox must be verified, not inferred from a Windows headless build.
4. **Interface and performance:** establish a responsive native design
   system and instrument real startup/memory/frame measurements. Implement
   loading/cancel/back/forward/tabs before polished personalization.
5. **Acceptance review:** Melky tests real workflows on Linux and Windows;
   only then resume the preserved MV3 laboratory roadmap.

Independent work can overlap where contracts are stable, but no acceptance
gate may be waived. Track actual measurements, never invented benchmark
numbers. No production release until security and usability gates pass.
