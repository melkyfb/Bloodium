# Bloodium / HematoBrowser — Technical Specification v2.0

**31 December 2026 | Engineering baseline | Linux and Windows x86-64 | Blood-only product**

Bloodium is the reusable web engine and browser platform. HematoBrowser is its first native desktop embedder; the existing headless CLI is a laboratory embedder. HematoOS is a potential future host, not a present dependency. All remain independently identifiable products in one HematoBrowser monorepo. Chromium is an architectural reference, not an embedded engine, source dependency, fork, or compatibility claim.

**Release status:** PRE-ALPHA / trusted local fixtures and loopback only. This specification updates the original 35-page v1: sections 01–32 retain the original requirement domains, now with a concrete implementation baseline, revised interfaces, test gates and a Bloodium roadmap. Original v1 remains available as a historical reference; v2 governs new work. All technical documentation and code use English by default; localization and user/test data can retain their languages.

## 01. Scope, constraints and success criteria

**Status: architecture accepted; product incomplete.**

- R-01: render local and HTTP(S) documents with a native HTML/CSS/DOM engine; no external engine. R-02: execute ECMAScript and Wasm in isolated contexts, conforming to a declared tested feature profile. R-03: security and privacy by design with independently verified containment. R-04: native Linux and Windows builds with equivalent semantics. R-05: reproducible performance measurements, not speculative speed claims.
- All shipped product implementation must be Blood, including parsers, runtimes, codecs, services and platform adapters. Direct OS ABI and driver interfaces are permitted; tools, compilers, OS libraries and test fixtures are infrastructure. No Chromium, Blink, V8, WebKit, Electron, Skia, QuickJS, OpenSSL/AWS-LC, SQLite C, or shipped C/C++/Rust shims as shortcuts. Shader data and HTML/CSS/JS/Wasm inputs are not product source.
- Verify dependency closure, compiled symbols, ELF/PE imports, license records and build provenance. The existence of a Blood wrapper is not proof that its transitive implementation is Blood-only. A necessary missing capability must be built in Blood, or in the Blood toolchain, not hidden behind a native shim.
- Initial scope is desktop Linux/Windows x86-64; ARM64, HematoOS integration, WebGPU, WebRTC, DRM, extensions and cloud sync are later work. Browser architecture and standards behavior take precedence over mechanical Chromium translation.

**Acceptance:** G0 and G1 before unsafe inputs; G2–G5 before beta/stable. No claim of parity with Chromium or general browsing before those gates.

## 02. Verified baseline and Blood enablement

**Status: headless verified; platform spike incomplete.**

| Evidence | Result |
| --- | --- |
| Baseline `d00ea880` | Headless built from source; 48 unit tests + 24 integration checks passed. |
| Bloodium PR #1 `e7e21c2` | 51 unit tests (3 new facade tests), 24 integration checks, workspace check, new-file lint passed. |
| Test environment | Pop!_OS Linux x86-64, Blood 0.0.28; UI dependencies pinned to upstream `c3b7430...`. |
| Native ELF | Headless DT_NEEDED reports libc.so.6 only; not a full SBOM or purity proof. |
| GUI | Hello/button placeholder; native link rejected `ui/linux/wayland_stubs.c` for header outside package root. No GUI validation. |
| Windows | Not built or tested. No release artifact. |

- P0 must pin compiler version/commit and validate native UI, ABI, sockets TCP/UDP, DNS, memory mapping/protection, subprocesses, IPC, threads/atomics, monotonic clock, CSPRNG and persistence on both platforms. Validate callbacks, struct alignment, handles, cancellation, bounds, error codes and native mitigations.
- Evaluate Blood libraries individually: std, ui/gpu/text/font, html/xml/svg/image, compression, regex, http/quic/tls/cache and bsqlite may be useful, but semantics, dependencies, maturity and licensing are not assumed. Blood TLS/crypto is unaudited. Keep real credentials out until independent audited remediation.
- Bloodium is the portable hosted engine; Blood freestanding/HematoOS are parallel research, not release prerequisites. Do not wait for a native kernel to finish Linux/Windows work.

**Acceptance:** compile from a clean pinned checkout; repeat test results; document actual toolchain limitations and close GUI/ABI obstacles without C shim fallback.

## 03. Process architecture and trust boundaries

**Status: target architecture; current headless is single-process, not sandboxed.**

```text
HematoBrowser / Headless / future HematoOS embedder
                         |
           Browser broker + navigation authority
        /                |               \
Network service     Renderer(s)       Storage service
HTTP/TLS/Fetch      Bloodium           Profile/quotas
        \                |               /
            Validated IPC + scoped handles
                    GPU / utility / updater
```

- Browser broker owns chrome, tabs, document commits, navigation IDs, origin identity, profiles, permissions and capabilities. Network service owns DNS, TLS, Fetch and cache, never general profile access. Storage service owns origin-scoped data and transactions, never general network access.
- Each renderer receives a document-scoped authorization token, immutable preferences and bounded streams. It parses HTML/CSS, executes JS/Wasm, lays out and emits display lists. Renderer may not access sockets, filesystem, clipboard, secrets or unrestricted native handles. Site instances and out-of-process cross-site iframes are target requirements after baseline isolation.
- GPU/compositor validates commands and buffers; use CPU fallback. Decoder utility receives limited inputs, no credentials. Update service verifies signatures independently of content. Closing/crashing a renderer revokes capabilities and releases resources without killing browser chrome.
- Explicit trust model: compromised renderer, hostile documents, network and decoders. Authority comes from authenticated process/channel + broker-maintained origin/epoch; never from a renderer claim. No pointer exchange across processes.

**Acceptance:** block file/network access of a compromised sandbox process, reject forged context tokens, abort old document messages, survive renderer crash. Fail closed if sandbox unsupported.

## 04. Monorepo structure and contracts

**Status: accepted, implemented facade; service interfaces planned.**

| Path | Owner / direction |
| --- | --- |
| `bloodium/` | Reusable public engine facade, experimental Page contract. |
| `engine/{url,dom,html,css,js,layout,paint}` | Existing semantic pipeline. Future encoding/wasm/webapi subpackages. |
| `gfx/raster` | Existing CPU RGBA, PNG; future fonts/image/compositor. |
| `net/http` | Existing host-side HTTP. Future DNS/TLS/QUIC/Fetch. |
| `app/headless`, `app/browser` | Embedders; CLI complete for subset, GUI spike only. |
| `core/{platform,ipc,memory,scheduler}` | Planned portable contracts and Linux/Windows adapters. |
| `services/{storage,permissions,privacy,update}` | Planned privileged services. |
| `tests/` | Unit, integration, conformance, fuzz and benchmark fixtures. |

- The unprivileged `bloodium.render(html, width, height, run_js)` accepts already-acquired trusted HTML and validated dimensions; returns `Page` with DOM, styles, layout, diagnostics, step count and viewport height. `serialized_dom`, `rendered_text`, `layout_tree`, `raster`, `screenshot_png` expose results. No direct window/file/network effects; NOT a security sandbox. Internal types exposed for now; not a frozen ABI. Host must bound input and explicitly decide script execution.
- Next typed contracts: NavigationRequest (navigation/frame IDs, URL, initiator, credentials), ResponseHead (validated headers, MIME, redirect/security state), BodyStream (credits/chunks/cancel), DocumentToken/NodeId (generation), Origin/SiteKey/StorageKey, RenderFrame (viewport, display list, epoch), ExecutionContext (realm, tasks, quota, policy).
- Dependency rules: lower packages never depend on app; JS uses broker-mediated Web API; layout never executes scripts; paint uses immutable inputs. Errors typed, cancellation explicit. Separate process protocol rather than raw object serialization.

**Acceptance:** maintain facade tests and acquire/render split; add API contract and dependency audits before external embedder release.

## 05. Native platform, ABI and build

**Status: Linux CLI built; GUI and Windows blocked/unverified.**

- Define `Platform` interfaces for window/surface, input, process spawn/wait/sandbox, virtual memory reserve/commit/protect/map, async I/O, files, clocks, entropy, accessibility, clipboard, IME and certificate store. Brokers own sensitive APIs; return typed handles with lifetimes and least privileges.
- Linux: Wayland native first, X11 fallback after validation; epoll/eventfd/timerfd, mmap/mprotect, Unix sockets/FD passing, sealed memfd, wl_shm CPU first, optional Vulkan through audited direct Blood ABI. Use no_new_privs, namespaces/seccomp-bpf/Landlock where available; fail closed without required containment.
- Windows: Win32/DWM, per-monitor DPI, UTF-16 and IME, IOCP, VirtualAlloc/VirtualProtect, file mapping, named pipes, reduced token/AppContainer, Job Objects, allowlisted handle inheritance and process mitigation flags. Direct D3D/DXGI optional; CPU presentation first; UI Automation.
- Current UI package's C Wayland stub violates the strict product constraint if shipped. Resolve the header-policy failure and replace distributed non-Blood adapter with Blood or a valid direct OS ABI. Do not disable package checks. Build using pinned SDK/toolchain and native CI on each target. Verify PE/ELF import allowlists; no root execution.

**Acceptance:** 1,000 handle open/close cycles without growth; cancel async read; zero inherited handles by default; atomic interrupted file write; native resize/focus, 100/125/150/200% DPI, Unicode/IME, multiple monitors and sandbox negative tests.

## 06. Memory, ownership and lifetimes

**Status: DOM generation and sample bounds present; quotas and isolation pending.**

- Ownership unique by default; opaque ID + generation for DOM and document leases. Arenas for per-document parse/style/layout transient data, reset after job leases; reusable slots for mutable DOM. Bounded buffer pools, checked slices, move for transfers, prove zero-copy lifetime. Shared buffers use handles and lengths, not pointers.
- JS heap is a distinct graph: object slots and roots, tracing and barriers; Wasm linear memory isolated. Bounds, overflow checks, recursion and allocation-failure tests for all inputs. Protect stacks/heaps with guard pages and validate cleanup after navigation and process death. Never equate language memory safety with sandbox.
- Laboratory budgets from v1: renderer target 256 MiB active, ceiling 768 MiB; JS heap warning 128 MiB; global RAM cache 128 MiB; IPC envelopes 1 MiB, stream window 256 KiB; Wasm linear memory 256 MiB initial cap. Images/fonts budget decoded cost; adaptive eviction/suspension based on global pressure; quotas are policy limits, not conformance.
- Current JS step/depth limit 2,000,000/64; current HTTP body limit 16 MiB; paint height cap 16,384 pixels. These are partial controls. Validate width, total pixel budget, nesting, decoded size, deadline and cancellation at entry; current facade requires trusted bounded caller input.

**Acceptance:** measure RSS/PSS and private working set, GC live bytes/arenas/GPU/shmem without double counting; 10,000 navigation/closure cycles and allocation failure injection; no monotonic post-GC growth or wrong-generation access.

## 07. Concurrency, scheduler and IPC

**Status: planned.**

- One nonblocking browser UI thread. Network reactor with bounded workers, deadlines, cancellation and backpressure. Renderer main event loop owns DOM mutations; workers isolate JS state; parse/layout may work from immutable snapshots. Prioritize input/frame work above prefetch and hidden tabs.
- IPC header: protocol version, type, request ID, process epoch, document/context token, payload length and capabilities. Typed message families Navigate/Commit/Abort, FetchStart/Headers/Chunk/Credit/Cancel, StorageGet/Set, PermissionRequest, RenderFrame, InputEvent, CrashReport. Strict schemas, unknown enums rejected, authenticated OS channel and no PID trust. Large buffers via sealed/minimal-rights shared handles, separate bounded control lane.
- Request state machine: Created → Sent → Accepted → Streaming → Completed; nonterminal → Cancelled/Failed exactly once. Revocation closes handles, returns credits, drops stale epochs. Reject oversized messages before allocation. No UI synchronous wait for renderer; no locks across IPC.
- Provide deterministic test scheduler, monotonic clock, per-origin quota, task aging, cooperative safepoints and watchdog termination. Renderer death revokes contexts, aborts I/O, clears permissions and reports redacted error; broker-owned history survives.

**Acceptance:** race reorder, close during decode, Cancel/Commit, replay/flood/corrupt messages, crash/timeout, interrupted storage, stale response. Measure p95 UI recovery and verify no handle leaks.

## 08. Navigation, URL and origin

**Status: URL subset and redirects present; broker navigation pending.**

- WHATWG URL algorithm, canonical IDNA/punycode and percent encoding, default ports, path and fragments; scheme-specific rules for http/https, about, data/blob/file. Unknown external schemes require consent. Separate input/pending URL from committed trusted UI; page text cannot spoof chrome.
- Generate unique NavigationId/FrameId, resolve initiating Origin/SiteKey (schemeful registrable domain/PSL), credentials/referrer, reload/history/form semantics. Validate every redirect and scheme, MIME sniff, disposition; apply CSP/frame headers, mixed content and download policies before commit. Special origins about:blank/srcdoc inherit only as specified; data opaque, blob bound to creator; local file never mixes with remote origin.
- States: Created → Resolving → Connecting → Fetching → Provisional → Committed → Interactive/Complete. Fetch redirects loop through resolution only after validation; any pending navigation can abort/fail. Commit atomically swaps document token and stops old callbacks. Back/forward, fragment, same-document versus new-document and eventual BFCache/session restoration.
- Implement GET/POST, form encoding and redirects per Fetch; never silently replay non-idempotent forms after failure. Current headless `file` or `http://` input, simple URL parser and port/relative resolution; no broker-enforced origin policies or history.

**Acceptance:** WPT URL/encoding subset, cross-origin identity and redirect tests, cancellation during commit, reload/history and trusted address bar; invalid scheme rejection.

## 09. DNS, transport and HTTP

**Status: HTTP/1.1 GET subset, loopback validated.**

- DNS A/AAAA via OS first; IDNA, TTL/negative cache keyed by network isolation, Happy Eyeballs and later optional DoH with no unsafe downgrade; proxy settings and local network access policy. Avoid DNS rebinding, prohibit arbitrary private-network requests from untrusted web contexts.
- TCP streaming with connect/read/total deadlines, cancellation and bounded buffers. HTTP/1.1 framing per RFC 9110/9112: Content-Length, chunked, trailers, keepalive; reject TE/CL ambiguity and CRLF injection. Current client handles basic GET/redirects, gzip/deflate and chunked, connection-close reads; no hardened full framing/profile. Add negative smuggling fixtures and bounded decompression during expansion.
- HTTP/2: ALPN, HPACK, frame validation, multiplexing, per-stream/connection flow control, bounded tables, GOAWAY and safe retry. HTTP/3: QUIC/TLS, QPACK, congestion/loss recovery, Alt-Svc validation and secure fallback. Later WebSocket/SSE after broker Fetch.
- Connection pooling keyed by NetworkIsolationKey, origin/proxy/credentials, coalescing only when secure and permitted. Range/content negotiation, proxy CONNECT, authentication, compression bombs, retry idempotency, backpressure and cancellation.

**Acceptance:** local server matrix valid/malformed framing, slow responses, delayed chunks, gzip bombs, redirects and cancellation; h2/h3 interoperability gates after implementation. Current 24 checks cover loopback success and selected negative cases only.

## 10. TLS, X.509 and HTTPS

**Status: absent; HTTPS explicitly rejected. Critical release blocker.**

- Implement or audit Blood-native TLS 1.3 handshake, transcript, CSPRNG, HKDF, AEAD, SNI/ALPN, constant-time primitives and secret lifecycle. Disable 0-RTT initially (replay); resumption partitioned. TLS 1.2 only if justified and independently reviewed, no obsolete downgrade. No unaudited native crypto or external OpenSSL/AWS-LC shortcut.
- Validate X.509 chain/signatures, issuer constraints, EKU, key usage, hostname (RFC 9525), dates/trust stores, clock/errors; revocation/CT where required, HSTS and secure contexts. Do not let renderer set TLS status; show trusted browser interstitial and explicit, policy-bounded decisions. Never bypass validation on certificate failures.
- Use OS trust-store interface, not platform crypto as an engine replacement under the strict Blood-only constraint. Define IPC boundary for certificate state and untrusted fields, sanitize diagnostics; no secrets in logs/crash reports.
- Upstream Blood TLS/crypto remains experimental until proven otherwise; pin versions, verify test vectors, malformed certificates, downgrade, time/entropy failure and interoperability. Independent audit of relevant compiler/runtime and crypto implementation required for G3.

**Acceptance:** local trusted/untrusted PKI, expired/mismatched certificates, malformed handshake, vectors and peer interoperability; no real login/payment use until G3 verified.

## 11. Fetch, cache and resource policies

**Status: planned; external scripts not fetched.**

- Define broker-issued ResourceRequest (mode, credentials, destination, integrity, referrer, initiator, origin, redirect/abort, priority, partition). Fetch determines headers, cookies, CORS/preflight, cache, response visibility/opaque state and service-worker participation. Renderer cannot forge prohibited headers or obtain opaque body.
- Enforce SOP and CORS separately; exact ACAO/credentials, preflight cache keyed by partition, safelisted headers/methods; apply CORP/COEP/COOP and local network policies. Mixed-content downgrade blocked, CSP/SRI verified before resource execution. Bind resources to document epoch; abort on commit/navigation.
- Cache key includes NetworkIsolationKey, method/URL/Vary and appropriate credentials. Freshness, validators ETag/Last-Modified, no-store/private, age, stale/error semantics and quotas. Revalidate and evict by decoded/encoded budget without tracking leaks; future service worker cache separate by StorageKey.
- External scripts/styles/images fetched only through this service; no direct network calls from JS or CSS. Streaming chunks with credits; bounded MIME and decompression prior to allocation; handle resource cancellation and errors visibly.

**Acceptance:** WPT Fetch/CORS/SRI and browser broker forged requests; credential/origin matrix, cache partition, stale/conditional responses and abort races. Keep unsupported features explicit.

## 12. HTML, encoding and DOM

**Status: partial tolerant tokenizer/tree builder and arena DOM.**

- Decode bytes per WHATWG encoding sniffing (BOM, header, meta), limits and permitted restart. Tokenizer incremental across chunks: data, RCDATA, RAWTEXT, script data, PLAINTEXT, tags/attributes/comments/doctype, entity tables, error recovery and source positions. Current input string parsing supports common entities, raw text and subset of implied tags; no complete HTML algorithm.
- Tree builder insertion modes before html/head/body, table/select/template etc.; adoption-agency algorithm and foster parenting, foreign content and namespaces, parser reentrancy and script blocking. Incremental scheduler and document generation, DOM node identities with generations (already partially implemented).
- DOM event propagation and mutation, attributes/text/innerHTML, fragments, selectors, serialization; preserve standards semantics for stale handles and disconnected documents. WebIDL conversions, exceptions, lifetime, mutation observers and events connected to the real event loop. Limit depth, token sizes and node count before exotic processing.
- Security: parser has no direct privileged effects, scripts/resources routed by policy, inert contexts not accidentally executed, malformed encodings/pathological structures terminate safely.

**Acceptance:** WPT tokenizer, tree construction and DOM mutation fixtures; differential corpus with malformed chunks; budget and stale-generation tests. No full HTML claim until selected profile passes 100%.

## 13. CSS parser, cascade and selectors

**Status: partial selectors and cascade with UA/inline styles.**

- CSS Syntax tokenizer (escapes, strings, numbers, units, URL, functions, error recovery) then rules/declarations and CSSOM. At-rules @import/media/supports/layer/font-face/keyframes, via Fetch/CSP; bounded recursion and import graphs. Existing computed styles and basic shorthand expansion are a starting point.
- Implement cascade importance/origin/layer/order/specificity, user and UA styles, inheritance/initial/revert, custom properties/var() cycle detection, lengths/font-relative/percent and calc. Selector matching type/class/id/attribute, combinators, pseudoclasses/pseudoelements incl :is/:where/:not/:has/nth, namespaces, dynamic state; index rules by key and invalidate incrementally.
- Preserve semantic computed vs used values, logical properties, direction, writing modes, unit conversions, media queries, container/invalidation triggers. Supported styles must be declared even when unknown properties ignored normatively.
- Current static selectors support many simple cases but pseudo-elements rejected; dynamic hover/focus/visited not engine behavior. External styles, modern layout properties and full CSSOM pending.

**Acceptance:** WPT CSS subset, selector specificity/important tests, reftests (tolerance documented), malformed tokenizer/fuzz, invalidation and pathological selector budgets.

## 14. Layout, geometry and hit testing

**Status: block/inline, box model, wrapping and simple flex; no grid/tables/floats/margin collapse.**

- DOM/style to formatting tree (display:none, display:contents, anonymous/replaced/pseudo boxes); intrinsic and min/max, percent sizing, aspect ratios and containing blocks. Block/inline and line boxes, whitespace, bidi, baseline, line breaking, floats/clear/margin collapse; absolute/fixed/sticky, overflow/scroll/clipping.
- Flexbox algorithm including shrink/grow, min/max clamp, wrapping/alignment. Grid tracks, fractional units, implicit/explicit, auto placement, spans and minmax; later subgrid, multicolumn and fragmentation. Tables use actual table algorithm rather than block approximation.
- Layout result holds stable node handles, CSS-space geometry, text runs, transforms/clip/scroll regions and epoch. Produce hit-test regions in paint ordering, mapped via inverse transforms, reliable pointer dispatch and focus. Recalculate dirty subtrees from immutable snapshots; never call JS within layout.
- Viewport resize, zoom/DPI, RTL/writing mode, accessibility geometry, replaced content intrinsic dimensions. Current PNG path has no interactive hit testing; connect through broker and OS surface.

**Acceptance:** static and interaction reftests, hit-test and event coordinate fixtures, scroll/zoom/DPI, incremental layout equality, measuring p95 and memory; no unbounded recursion/size.

## 15. Raster, compositor, fonts and GPU

**Status: verified software RGBA with embedded ASCII bitmap font and PNG encoder.**

- Produce immutable display list: fills, border, glyphs/images, gradients/shadows, clip, transforms, opacity and blending in valid stacking order. CPU first, tiles/dirty regions, premultiplied alpha/sRGB and antialiasing; preserve correct background propagation. Current raster handles solid backgrounds/borders and text, not full compositing/security.
- Fonts via Blood shaping/raster or audited pure-Blood library; Unicode, fallback, OpenType, bidi (UAX #9), line break (#14), grapheme (#29), CLDR/locale, glyph caches partitioned where necessary. Font parser isolated and bounds checked. No rasterizer C dependency bundled. User installed fonts may be accessed via constrained host policy.
- Compositor holds layers/scroll/animation, presents vsync, validates shared buffers and command dimensions/strides, texture budget and epoch. GPU path after correctness: direct Blood ABI for platform driver (Vulkan/D3D/DXGI), generate shader data, no hidden C shim; CPU fallback on device loss.
- Use deterministic display list/reference images for reftests, cross-platform tolerances, image decoded-size budget, reject invalid geometry. Never expose renderer-owned pointer to driver.

**Acceptance:** pixel assertions, PNG roundtrip, complex script shaping, clip/paint-order, GPU crash fallback and viewport resize; 60 Hz profile benchmarks only after correct behavior.

## 16. ECMAScript runtime

**Status: AST tree-walking ES5-like subset. Not a full JS engine.**

- Existing tokenizer/parser, closures, functions, arithmetic/control flow, arrays, basic builtins and selected DOM APIs. No prototype chain, classes, modules, async/await, generators, regexp or eval; current future implementation cannot claim modern SPA compatibility.
- Standards-first lexer Unicode escapes/identifiers, templates and regexp lexical goals; script/module grammar, early errors and strict mode, var/let/const/TDZ, class/private fields, destructuring, optional chaining, import/export, generators and async. Resolve scopes/hoisting/closure capture into typed AST/IR, then bytecode register/stack VM, constants, exception tables, source locations and checked stack effects.
- Implement types and abstract operations (ToPrimitive, ToNumber/ToString, equality, BigInt, Symbol), objects/prototypes/property descriptors, arrays, maps/sets, promises, regexp semantics, Intl where approved. Host WebIDL binding typed to realm/document; no direct FFI exposed to JavaScript. Module resolution through Fetch/CSP.
- Interpreter first, execution quotas and watchdog; JIT only after correctness, W^X/CFG mitigations, audit and explicit design approval. Use differential execution and Test262 by feature; avoid importing external runtime.

**Acceptance:** Test262 subset 100% by declared features, no unsupported feature silent success, exception/location consistency and bounded execution; independent review before expanding hostile JS exposure.

## 17. JS heap, event loop and DOM integration

**Status: current timers synchronous; no production GC or asynchronous event loop.**

- Implement nonmoving mark-and-sweep independently of hosted ownership: realm heap slots with generations, roots (frames/globals/closures/promises/modules/DOM handles), iterative mark and bounded sweep; JS-DOM cycles require unified trace or cycle collector. WeakMap/WeakRef and finalization semantics only after tracing correct; generational/incremental collector and barriers later based on profiling.
- Per-context task queues, microtask checkpoints, Promise jobs, timers, input, network/DOM callbacks and requestAnimationFrame lifecycle. Timer IDs and cancellation real, not synchronous stubs. Event path/capture/target/bubble, default actions, focus, input, mutation observer. No script reentrancy while layout/paint state inconsistent.
- Maintain realm isolation, structured clone and transferable buffers; workers use own heap/queues and broker permissions; terminate/cancel frames and tasks on document epoch change. Quotas and safe points to prevent long-task lockup, watchdog process kill.
- DOM wrappers map IDs to live generation; stale wrappers fail predictably; no direct native handles. Current basic event tests demonstrate script-subset behavior, not a real browser event model.

**Acceptance:** GC reachability/cycles, pressure and low memory, task ordering including microtasks and timers, DOM mutation/reentrancy and worker cancellation; no leaked realms after navigation.

## 18. WebAssembly runtime

**Status: not started.**

- Own Blood binary decoder for magic/version, sections/LEB128, types/imports/exports, functions/code/data/elements/tables/globals/memory and custom sections. Check section size/index/type, stack typing and branch depths, feature flags, alignment/immediates; fail validation before instantiate. Begin declared core MVP subset then extend against pinned spec.
- Instantiate only broker-authorized imports with exact signatures. Initialize globals/tables/memory/segments with bounds; start function and runtime fuel/deadline. Implement i32/i64/f32/f64, control flow, calls/indirect type checks, traps, integer division overflow and float semantics; memory ops with checked offset+length and grow policy, tables and bulk memory later.
- Linear memory separate from JS heap and host pointers, quotas and zero/init handling; per-instance memory ownership. JS WebAssembly API wrappers and conversions, compilation/streaming after validation, no arbitrary WASI host access from web content. Execution sandbox remains process-level even if validator correct.
- JIT/AOT is deferred until interpreter conformance, native mitigations and profiling; generated code W^X, ensure teardown and cache key includes version/features/origin policy.

**Acceptance:** pinned official Wasm spec tests for declared subset, malformed LEB/indices, out-of-bounds/overflow, bad imports, fuel exhaustion, isolation and JS binding tests. No unsupported WASM silently interpreted.

## 19. Web APIs and compatibility exposure

**Status: DOM subset only; browser APIs planned.**

| Area | Initial/next profile | Later |
| --- | --- | --- |
| DOM and HTML | Events, forms, URL/history, selection/focus | Shadow DOM, custom elements |
| Async/data | Promise, Fetch, Headers/Request/Response, AbortController, Blob/File, streams | WebSocket, SSE, BroadcastChannel |
| Viewport | CSSOM View, rAF, matchMedia, scroll/resize | Worklets, transitions |
| Storage | Cookie broker, local/sessionStorage, quotas | IndexedDB, CacheStorage, service workers |
| Workers | Dedicated workers with explicit capabilities | Shared/service workers |
| Graphics/media | Canvas subset, image decode | WebGL, media, WebRTC/WebGPU deferred |

- Generate or implement Blood WebIDL conversion and exceptions, promise scheduling, secure contexts and per-feature origin/permission exposure. API must never appear available if only a stub lacking semantics; return normative unsupported behavior and report limitations. Isolation key includes top-level site and private profile.
- Document feature/version, test IDs, status, limits and platform differences. Current timers call callbacks synchronously, location/cookie are limited stubs; do not advertise corresponding full APIs.

**Acceptance:** WPT tests per exposed interface, permissions denied/default, exception order, stale epoch, same-origin/cross-origin behavior. Publish denominators, skips and unsupported list.

## 20. Images, audio, video and files

**Status: PNG encoder only; page image decoding and media absent.**

- Blood decoders PNG/DEFLATE/filter/alpha, JPEG baseline/progressive, GIF/LZW/animation and WebP; AVIF later with explicit license review. Decode incrementally, bound header sizes/dimensions/decoded megapixels, frame count/time, recursion, EXIF orientation/ICC and alpha. Isolated decoder process with minimal rights and validated RGBA output; lazy decode/subsampling and partitioned cache.
- SVG is structured active content: parse with safe mode, restrict scripts/external references per context, limit filters and recursion. Font data must use same hostile-input isolation. CPU fallback and no native C decoder bundled; audit any Blood package reused.
- Media container parsing, timestamps, demux/decode, bounded queues/AV sync, seek, autoplay and permission policy, platform audio output via direct OS interface. Start with safe fixtures and documented codecs, add formats only with compliance/licensing. No proprietary DRM promised.
- Broker downloads stream to sandbox/staging, validates name/path, MIME/signature and user destination; never execute automatically. File chooser user gesture, handles scoped and revocable, read/upload explicit; clipboard/media device permissions mediated.

**Acceptance:** malformed/huge images, animation timing, SVG sandbox, decoder crash survives, canceled downloads and path traversal, codec conformance and audio/video timing only after implementation.

## 21. Storage, profile and recovery

**Status: no persistent web storage/profile store.**

- Data model: Profile(id, prefs version, private flag); HistoryEntry(profile, URL, title, transition/time); TabSession(profile, tab, navigation/scroll); Cookie(partition/domain/path/name, flags/expiry); PermissionGrant(requesting/top origin/feature, expiry); OriginBucket(StorageKey, usage/quota); HttpCacheEntry(NetworkIsolationKey, URL/method/Vary, metadata/body hash).
- Store mediated by storage process, scoped to opaque broker context and StorageKey. Transactions/WAL with checksums, versioned schema, atomic rename/fsync, crash recovery and migration; use Blood storage implementation (evaluate bsqlite only after dependency and semantics audit), not C SQLite. Secrets via authorized OS facilities; separate private profiles with ephemeral state, no sync by default.
- Cookie domain/path/SameSite/Secure/HttpOnly/expiry rules, partitioning and public suffix checks; script reads only allowed cookies. localStorage/sessionStorage semantics, IndexedDB transactions, eviction under quota and user data deletion. Partition caches and worker stores; avoid storing credentials in logs/crash files.
- Session restore retains safe committed history, never automatically replay POST; password/autofill separate trusted opt-in. Deleted/expired private entries should not persist after exit; explain filesystem limits.

**Acceptance:** transaction crash/power failure, corrupt schema, concurrent writers, quota, origin/partition access and cleanup, private leak tests and migration/rollback. No storage permission based on renderer claims.

## 22. Threat model, sandbox and mitigations

**Status: no OS sandbox; critical blocker.**

- STRIDE: spoofing → trusted chrome, process credentials, TLS; tampering → authenticated IPC/versioned input, signed updates, WAL; repudiation → minimal consented audit; information disclosure → SOP/site isolation/partitioned storage/secrets broker; DoS → quotas/timeouts/cancellation/watchdog; elevation → process sandbox/reduced token/least rights and syscall restrictions.
- Treat HTML/JS/Wasm, fonts/media, network, renderer and IPC peers as hostile. Broker authenticates origin, process, epoch; renderer lacks network/files/native privilege. Per-site renderer separation and cross-site OOPIF when implemented; validate shared memory handles/offsets and GPU commands. Utility process isolated from profile/secrets.
- Apply ASLR/PIE, NX/W^X, stack guards, checked ABI/overflow and platform mitigations; validate binary flags and runtime rather than assume Blood eliminates memory corruption. No executable heap or arbitrary native extension; JIT separate risk gate. Block privileged URL spoofing, forged messages, arbitrary file reads and trust bypass.
- Audit compiler/runtime relevant paths, crypto/TLS/PKI, sandbox/IPC/update before beta; fuzz all untrusted parsers with containment, minimize crashes, patch and retest. Security policy privately reports findings; no high/critical unresolved release.

**Acceptance:** sandbox negative proof on both platforms, forged context and cross-site tests, mitigation verification, independent audits and remediations. G3 mandatory before sensitive traffic; no bypass flag.

## 23. Web security policies and permissions

**Status: pending broker enforcement.**

- Same-origin policy governs DOM/JS/Storage/data response; cross-origin WindowProxy limited, postMessage origin/target validation and sandbox inherited flags. CORS/preflight, CORP/COEP/COOP/OAC, site isolation, iframe/frame ancestors and credential partitioning required, not replaced by broad string checks.
- CSP directives and multiple policies, nonce/hash, SRI, secure contexts, mixed content, referrer policy, X-Content-Type-Options, X-Frame-Options and permissions policy. Enforce at relevant navigation/subresource/worker and script execution points; parse policy defensively and fail according to defined semantics.
- Permissions centrally stored by requesting/top origin and feature; user gesture where required, one-time/expiry, revoke on navigation/private session, never renderer-generated UI spoof. Camera/mic/location/clipboard/files/notifications/downloads mediated by trusted UI; no standing blanket permission granted by web content.
- External navigation protocols, certificate policies, popup limits and file URLs handled in broker; parental/admin/user policies explicit. DevTools must not grant persistent privilege to page scripts.

**Acceptance:** WPT policy matrices; spoofed permission prompts and token replay, revoke while request pending, mixed content, cross-origin read/write, iframe restrictions and policy combination tests.

## 24. Anti-tracking, fingerprinting and private mode

**Status: not implemented.**

- Default balanced profile: block unpartitioned third-party cookies and partition storage/cache/DNS/connection pools/service workers by schemeful top site plus requesting origin/profile. CHIPS and Storage Access conditional exceptions (explicit gesture, expiry, user-visible controls). Private sessions ephemeral and separate; do not claim anonymity.
- Blood rule parser with URL/domain/type/third-party conditions, exceptions, suffix trie/automaton and bounded work; block requests before network. Cosmetic filters are isolated CSS rules, no untrusted scripts. Signed/versioned lists, attribution, update/rollback, configurable per-site exceptions; avoid breaking core functionality silently.
- Fingerprinting minimization: reduce exposed entropy for UA/device/platform, canvas/WebGL/audio/timers/fonts/locale where compatible; preserve accessibility and site functionality. Stable privacy policy and declared limitations; do not promise randomization eliminates tracking. GPC optional; no telemetry by default and only opt-in redacted diagnostics.
- Clear history/cookies/cache/site data by scope; private cleanup tested incl crashes, downloads explicitly preserved where user requests. Network requests and logs must not encode hidden identifiers.

**Acceptance:** synthetic tracker corpus, third-party cookie/partition rules, cross-site re-identification regressions, list parser stress, private exit/crash cleanup, compatibility and opt-out controls.

## 25. Native UI, accessibility and DevTools

**Status: headless tooling partial; GUI Hello/button placeholder and native link blocker.**

- Native HematoBrowser trusted chrome: omnibox with committed/pending URL, tabs, new tab, back/forward/reload/stop, loading/security/crash/recover, zoom, find, history/bookmarks, downloads, settings, permission controls. Single instance per profile via authenticated IPC; session restore without POST replay; configurable search and keyboard shortcuts.
- Embed Bloodium CPU RGBA surface first. Broker owns viewport, focus, pointer/keyboard/IME, clipboard and drag/drop, contextual prompts and document epochs. Native window must not execute JS or parse hostile responses directly. Headless remains independent and testable in CI; no UI dependency in engine facade.
- Accessibility tree, ARIA roles/labels/actions, focus/tab order, keyboard navigation, screen readers (Linux/Windows interfaces), high contrast, reduced motion, dark mode, DPI/zoom, RTL/Unicode. Add native surface lifecycle and browser locale PT/EN while code/technical docs remain English.
- DevTools: DOM/styles/layout inspector, console, redacted network waterfall/storage viewer, debugger/step/source refs, perf/memory snapshots. WebDriver initial then BiDi; headless viewport/screenshot deterministic, navigation/wait. No remote debugging exposed by default; authenticated opt-in loopback and dedicated profile. Privileged about pages isolated from remote HTML.

**Acceptance:** local page rendered inside native window, typing, scroll/click/reload, keyboard/input/IME/reader, multi-monitor, crash/tab recovery and cross-platform automation; no external engine/shim.

## 26. Performance, budget and observability

**Status: targets only, no measured performance claim.**

| Laboratory metric | Initial target (v1 retained) |
| --- | --- |
| Cold start / warm start | p95 <= 1.5 s / <= 500 ms |
| Idle one blank tab | Private/PSS working set <= 180 MiB |
| Incremental layout + paint | p95 <= 12 ms at 60 Hz light scroll |
| Input to paint | p95 <= 100 ms local corpus |
| 20 tabs, 5 active | No OOM; record adaptive memory discard |
| 100 navigations | Post-GC within 10% baseline, no monotonic growth |
| Renderer crash recovery | Chrome responsive; p95 <= 2 s |

- Benchmark 30 repetitions, fixed hardware/toolchain/viewport/network/corpus; cold/warm caches separated, p50/p95/p99, CPU wall time, RSS/PSS/GPU, drops/GC, power where measured. Compare references only with compatible workloads; report unsupported features. Do not claim Blood faster than Chromium without controlled evidence.
- Optimize measured parse/style/layout/JS/GC/raster/IPC/network costs; intern nodes/strings, dirty invalidation, tile/compositor scroll, streaming/preload, connection reuse. GPU/JIT only after correctness/security/perf evidence.
- Trace by nav/frame ID, redact URL/body/tokens, local histograms/watchdog, export opt-in. >10% p95 regression triggers triage and ADR.

**Acceptance:** reproducible benchmark receipts and profiles on both platforms, resource ceilings, no security trade-offs for unproven speed.

## 27. Tests, conformance and quality

**Status: verified unit + loopback, no conformance certification.**

- Verified 51 unit tests (three facade tests after extraction) and 24 integration checks against freshly compiled headless on Linux; workspace check passed, new engine lint clean. Existing CLI warnings and GUI link error not hidden. No WPT/Test262/Wasm suite, no Windows validation, no secure-context or site-isolation proof.
- Unit: URL, tokens/tree, style/geometry, VM values, framing, TLS/PKI/IPC/schema/storage/validator as implemented. Property/bounds/roundtrip tests; integration local login synthetic, form/redirect/Fetch, tabs/renderer crash, workers, OOPIF and permissions. Negative tests mandatory for policy and untrusted parsers.
- Pin WPT SHA and selected profile, reftest rendered pixels with tolerances; Test262 subset and official Wasm spec tests. Store test IDs, pass/fail/skip reason, denominator and feature flags. Never count unsupported as pass or equate selected suite with full conformance.
- Fuzz structured/mutated corpus with budget and crash minimization, coverage or Blood instrumentation; subprocess containment for liveness, differential vs reference only in lab. Test sanitizers only if available; fuzzing not substitute for review/audit. Record exact compiler commit, command and artifact.

**Acceptance:** CI per commit unit+smoke; nightly conformance/fuzz/perf; clean native matrix. Zero open high/critical severity for release; publish failure/skip counts and compatibility manifest.

## 28. Build chain, distribution and updates

**Status: headless local build; no CI/release/updater.**

- Monorepo English, review owners per UI/net/JS/Wasm/security. Protect main and require two reviewers for crypto, parser, IPC, sandbox/update and ABI in production. Pin compiler/SDK/lock and download hashes/signature; hermetic builds when possible. Compare builds on independent hosts, publish divergence; SBOM/provenance, licenses and ELF/PE import policy. Do not commit new binaries, caches or secrets; rebuild tracked historical executable before tests.
- Linux DEB/tar with .desktop/icon/MIME registration, no root browser; validate Pop!_OS/Ubuntu first, other distributions after sandbox proof. Windows signed installer/MSIX if compatible with isolation, native EXE, protocol registration through OS, no unverified DLL. Two clean VMs and rollback/uninstall coverage.
- Update process manifest: product/channel/platform/arch/version monotonic/build ID/min OS/length/hash/expiry/key ID/signatures. Verify signatures and root rotation, anti-rollback, expiry, target and path traversal; staged atomic A/B or installer transaction. Offline segregated keys, key revocation and signed recovery; channels stable/beta/nightly.
- Security report private, triage critical within 24h target, patches/advisories/revocation, redacted opt-in crash reports and upstream/standards/CVE monitoring.

**Acceptance:** tampered update, replay/downgrade/expiry, key rotation, power loss and schema migration; native clean install, binary provenance and no prohibited product dependencies.

## 29. Roadmap, dependency graph and release gates

**Status: P0 incomplete, A partial, B exploratory, C/D not started.**

```text
P0 toolchain/ABI + sandbox/IPC/memory proof
     -> A broker + real local/loopback renderer + native shell
         -> B JS/GC/event loop + Fetch + Wasm + HTTP/2/TLS lab
             -> C PKI & independent audits + site isolation + privacy
                 -> D performance & advanced APIs
```

- P0: version/lock, native Linux/Windows CI, pure-Blood UI, IPC/sandbox denial, async TCP/UDP, shared memory/quotas, fuzz harness. G0 requires proof on both target SOs, not just compiler check.
- A: reusable engine facade (done in PR), sandboxed local renderer, typed navigation/abort, headless/GUI CPU output, HTML/DOM/CSS subset, parser/reftests. G1 requires sandbox and robust trusted-lab use; no real credentials.
- B: modern VM and event loop, real web APIs, Fetch/security hooks, layout flex/grid, Wasm interpreter, HTTP/2 and experimental TLS. G2 tested declared profiles across WPT/Test262/Wasm suite, published gaps. C: audited TLS/crypto/runtime, site isolation/OOPIF, storage/privacy, workers/media/a11y and signed update. G3 independent audits remediated; G4 restricted beta with performance and rollback proved. D: HTTP/3, GPU, JIT, advanced APIs and security/maintenance. G5 stable after monitored beta and zero open high/critical issues.
- Original v1 durations were multi-person planning estimates, not contracted or evidence of AI acceleration. Rebaseline from measured velocity after P0; do not promise future dates or use test-count percentage as feature completion.

**Acceptance:** every gate has test receipts/artifacts, responsible reviewer and exception decision. Security work starts in P0 and is not postponed until C.

## 30. Backlog and decisions

**Status: architecture accepted; execution order revised.**

| Priority / ID | Deliverable and exit condition |
| --- | --- |
| P0-01 | Pin toolchain/lock; native Linux/Windows CI, dependency audit. Linux partial. |
| P0-02 | Blood-only native UI/input/surface; remove C adapter blocker; resize/IME/DPI tests. |
| P0-03 | Renderer process without FS/network, typed IPC, forged request/crash negative tests. |
| P0-04 | Async TCP/UDP + bounded deadlines/backpressure + loopback server. HTTP partial. |
| P0-05 | Map/protect/share, quota/bounds/overflow and failure injection. |
| P0-06 | Fuzz runner, coverage/instrumentation and minimized crashes. |
| A-01 | URL/Origin/Fetch contract and redirects/cancel; URL subset present. |
| A-02 | HTML incremental tree construction + DOM generations, selected WPT. Partial. |
| A-03 | CSS/cascade, block/inline/flex, reftests/pixels; partial. |
| A-04 | Connect Bloodium CPU raster surface to desktop shell; click/scroll/tab/reload/crash. |
| B-01 | Modern ECMAScript, bytecode, GC, tasks/DOM, Test262. Subset exists. |
| B-02 | Wasm validator/interpreter, isolated memory, official core tests. |

- ADR-001 Blood-only product; ADR-002 multiprocess target from outset; ADR-003 interpreters before JIT; ADR-004 CPU before GPU; ADR-005 central Origin/StorageKey/site isolation; ADR-006 solve missing Blood features without hidden native shim; ADR-007 no production HTTPS before audit; ADR-008 monorepo, English, locked dependencies; ADR-009 Bloodium shared facade, HematoBrowser embedder, no duplicate engine; ADR-010 Chromium architecture reference, standards as truth, record provenance if code adapted.
- Highest risks: Blood pre-alpha ABI/toolchain, unaudited crypto, missing OS sandbox/GUI, broad ECMAScript/CSS/Wasm scope, codecs/licensing, privacy trade-offs. Track owner, severity, reproducer, gate, decision and remediation; no silent waiver.

## 31. Primary references — Blood, Chromium and web platform

**Read standards at pinned versions and record commit/date in compatibility registry.**

- Blood: https://github.com/anomalyco/blood ; https://github.com/anomalyco/blood/security ; https://github.com/anomalyco/blood/releases ; https://github.com/anomalyco/blood/blob/dev/docs/windows-bootstrap.md ; https://github.com/anomalyco/blood/blob/dev/docs/blood-defaults.md ; https://github.com/anomalyco/blood/blob/dev/pkg/README.md
- Chromium architecture: https://github.com/chromium/chromium ; https://www.chromium.org/developers/design-documents/multi-process-architecture/ ; https://chromium.googlesource.com/chromium/src.git/+/HEAD/docs/process_model_and_site_isolation.md ; https://github.com/chromium/chromium/blob/main/docs/mojo_and_services.md ; https://github.com/chromium/chromium/blob/main/LICENSE
- HTML/DOM/URL/Encoding/MIME: https://html.spec.whatwg.org/ ; https://dom.spec.whatwg.org/ ; https://url.spec.whatwg.org/ ; https://encoding.spec.whatwg.org/ ; https://mimesniff.spec.whatwg.org/
- Fetch, WebIDL and Streams: https://fetch.spec.whatwg.org/ ; https://webidl.spec.whatwg.org/ ; https://streams.spec.whatwg.org/
- CSS specifications, ARIA and WebDriver: https://www.w3.org/Style/CSS/specs ; https://www.w3.org/TR/cssom-view/ ; https://www.w3.org/TR/wai-aria/ ; https://www.w3.org/TR/webdriver/ ; https://www.w3.org/TR/IndexedDB/
- JavaScript: https://tc39.es/ecma262/ ; https://tc39.es/ecma402/ ; https://github.com/tc39/test262
- Wasm and conformance: https://webassembly.github.io/spec/ ; https://github.com/WebAssembly/spec ; https://web-platform-tests.org/ ; https://github.com/web-platform-tests/wpt ; https://wpt.fyi/

No Chromium source copied in the facade refactor. If adapting code later, record original path, commit, license and attribution per component before incorporation; do not assume one license covers all third-party source. Reference architecture alone does not establish compatibility or affiliation.

## 32. Primary references — networking, security, platform and traceability

- IETF RFC Editor: https://www.rfc-editor.org/ ; HTTP RFCs 9110/9111/9112, HTTP/2 9113 and HPACK 7541, HTTP/3 9114, QUIC 9000/9001/9002 and QPACK 9204, Happy Eyeballs 8305, DoH 8484, WebSocket 6455, TLS 1.3 9846, PKI 5280, service identity 9525, CT 9162, HSTS 6797, applicable cookie revisions. Confirm RFC status at each implementation gate.
- Security: https://www.w3.org/TR/CSP3/ ; https://www.w3.org/TR/secure-contexts/ ; https://www.w3.org/TR/SRI/ ; https://www.w3.org/TR/permissions-policy/ ; https://publicsuffix.org/ ; https://globalprivacycontrol.org/
- Platform: https://docs.kernel.org/userspace-api/ ; https://docs.kernel.org/userspace-api/landlock.html ; https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation ; https://learn.microsoft.com/en-us/windows/win32/winauto/entry-uiauto-win32 ; https://www.unicode.org/reports/
- Project verification: https://github.com/melkyfb/HematoBrowser/commit/d00ea880ed3778e027775a05973cb77ec6df20b1 ; https://github.com/melkyfb/HematoBrowser/pull/1 ; https://github.com/melkyfb/HematoBrowser/commit/e7e21c2ed17ac6e9f1608a8256f969bc6f16fb4c

**Traceability format:** requirement ID → standards version/SHA → Blood module → test IDs → status (not started, experimental, supported, deferred) → latest pass/fail/skip and platform → remaining risks → reviewer/decision. Update after each gate. Current coverage is an implementation snapshot, not security or standards certification. Source v1 is retained in `Blood_Browser_Especificacao_Tecnica_v1.pdf`; v2 supersedes architecture/naming/status and is the working engineering specification.
