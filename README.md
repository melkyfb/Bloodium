# HematoBrowser and Bloodium

HematoBrowser is an experimental browser built in Blood. **Bloodium** is its reusable web engine and, eventually, its standalone browser platform. Both live in this monorepo; they are not Chromium forks and do not embed Chromium, Blink, V8 or WebKit. Chromium's architecture is a reference, while web standards and reproducible conformance suites define behavior.

**Status: pre-alpha laboratory software.** Trusted local fixtures and loopback HTTP are supported; an experimental headless HTTPS path now renders static public UTF-8 HTML with the pinned, unaudited Blood TLS 1.3 provider. Remote scripts are disabled. No production security or standards-conformance claim; do not enter credentials. Renderer children use preliminary Linux x86-64 seccomp and resource limits. The X11/XWayland laboratory supports bounded static public HTTPS pages with restricted same-origin resources, native navigation, keyboard shortcuts and up to four independent tabs. The legacy viewport is fixed at 800×600; an opt-in responsive mode supports bounded live reflow up to 1920×1200. Full CSS/JS conformance, general Internet navigation and native Windows GUI remain pending.

**Priority:** complete the five [browser-first acceptance gates](docs/BROWSER_FIRST.md) before resuming work on Chrome extensions.

## Bloodium browser preview

![Bloodium rendering melky.tech at 1600×900](docs/screenshots/melky-tech-responsive-desktop.png)

<details>
<summary>Narrow responsive viewport (480×800)</summary>

![Bloodium rendering melky.tech at 480×800](docs/screenshots/melky-tech-responsive-narrow.png)

</details>

Actual experimental HTTPS renderer frames from Pop!_OS, not mockups or
screenshots of another engine. The alpha.6 rendering preview shows bounded
viewport reflow, gap-aware flex sizing, grid alignment, gradients, rounded
backgrounds, atomic inline margins and subpixel wrap correction. The real
Instrument Sans and Hanken Grotesk Latin variable WOFF2 faces are selected
within the unchanged two-font download budget. Bloodium renders a bounded
single-axis weight profile (400/700) with 64×96 author glyph masks.
Static WOFF2 (null-transform and transformed glyf/loca) and WOFF1 TrueType
are separately verified against equivalent TTF faces.
The [previous project-card capture](docs/screenshots/melky-tech-project-cards.png)
shows the earlier static SVG and grid implementation. Full CSS layout,
active scripts and web standards compliance remain in development.
See [rendering fidelity](docs/RENDERING_FIDELITY.md).

## Pre-alpha distributions

The native distribution pipeline produces a Linux X11/XWayland laboratory
archive and a Windows x86-64 headless-only archive after their independent CI
checks pass. The installer pipeline adds Linux DEB/RPM/per-user BIN and Windows
headless MSI/offline EXE formats to subsequent verified releases. See [distribution instructions](docs/RELEASES.md). Neither package
is a production web browser; Windows has no GUI/sandbox implementation yet.
Installers are unsigned laboratory artifacts. Automatic updates require the
[signed update architecture](docs/UPDATES.md), not blind execution of a GitHub download.

## Build and test

The verified compiler is Blood v0.0.28. The lock pins the first-party pure-Blood HTTP/TLS and Brotli packages to the v0.0.28 source commit and BLAKE3 hashes; the Linux preview links the system X11 client library.

```sh
blood pkg fetch # first checkout: retrieve dependencies already fixed in package.lock
blood pkg fetch --frozen # verify existing cache and provenance
blood check --offline
blood test --offline
mkdir -p build
blood build --offline app.headless.main -o build/hemato-headless
BIN="$PWD/build/hemato-headless" python3 tests/integration.py
build/hemato-headless --dump-dom examples/hello.html
# Experimental public static HTML only, no remote JS or credentials.
build/hemato-headless --dump-text https://example.com/
build/hemato-headless --no-js --screenshot /tmp/hemato.png examples/hello.html
```

Always rebuild from source before testing: the initial repository included a historical executable. Python is only a fixture/test harness, not part of the browser implementation.

## Repository layout

| Path | Role |
| --- | --- |
| `bloodium/` | Reusable engine facade, pure already-acquired HTML rendering API |
| `engine/` | URL, DOM, HTML, CSS, JS subset, layout and paint |
| `gfx/raster/` | Software RGBA raster and PNG encoding |
| `net/http/` | Strict experimental loopback HTTP/1.1 client, separate from rendering |
| `net/web/` | Bounded public HTTPS acquisition, static HTML only |
| `app/headless/` | CLI and host resource acquisition/output |
| `app/network/` | Bounded worker for explicitly registered loopback HTTP acquisition |
| `app/browser/` | Trusted X11/XWayland local navigation (Blood implementation; no HTML parser in the shell) |
| `core/ipc/`, `app/broker/`, `app/renderer/` | Experimental one-shot subprocess protocol, trusted laboratory only |

See the canonical [technical specification v2](docs/SPECIFICATION_V2.md) ([PDF](docs/Bloodium_HematoBrowser_Technical_Specification_v2.pdf)), [architecture](docs/BLOODIUM.md), and [current status](docs/STATUS.md). The [original specification v1](Blood_Browser_Especificacao_Tecnica_v1.pdf) is retained as historical context. All development and canonical technical documentation use English.

## Experimental process boundary

The new [IPC v1 protocol](docs/IPC_V1.md) launches a dedicated renderer for a trusted local HTML fixture. The renderer installs the preliminary [Linux seccomp sandbox](docs/SANDBOX_LINUX.md) before reading input; other platforms fail closed. See the protocol document for build and negative tests. It is not a complete browser safety boundary.


## Open the local GUI preview

On Linux x86-64 with an X11 or XWayland display and the system X11 development library installed:

```sh
mkdir -p build
blood build --offline --release app.renderer.main -o build/hemato-renderer
blood build --offline --release app.broker.main -o build/hemato-broker
blood build --offline --release app.browser.main -o build/hemato-browser
blood build --offline --release app.session_renderer.main -o build/hemato-session-renderer
build/hemato-browser --trusted-session-ui "$PWD/build/hemato-session-renderer" --script < examples/interactive.html
```

Use Home/Demo, Back/Forward/Reload or type about:home / about:demo and press Enter. On Demo, click the button and use the mouse wheel; the count persists until reload or navigation. At the end of the demo use the internal Home link or try the blocked external link. Only these two addresses are allowed. The supplied fixture becomes about:demo; no arbitrary file or web access is enabled. The one-shot navigation mode --trusted-local-ui and direct preview --trusted-local-rgba remain available. The session mode accepts trusted fixtures up to 4,072 bytes; scripts require --script. See [session protocol](docs/SESSION_PROTOCOL.md). Only use trusted fixtures. The shared broker validates type, dimensions, size and request correlation before delivering pixels. The shell receives no HTML or renderer pointers. See [desktop preview](docs/DESKTOP_PREVIEW.md) for limits and tests.


## Trusted loopback HTTP laboratory

The default local GUI still has no arbitrary web URL navigation. An explicit operator-selected
IPv4 loopback origin can now be acquired by the separate network worker, via the
bounded broker, and then passed to the isolated renderer. Tests use synthetic
local servers; never use an arbitrary Internet page with this experimental mode.

```sh
blood build --offline --release app.network.main -o build/hemato-network
blood build --offline --release app.broker.main -o build/hemato-broker
# Replace the URL only with an authorized local server.
build/hemato-broker --trusted-loopback "$PWD/build/hemato-network" http://127.0.0.1:8000/index.html
```

See [network laboratory architecture and limits](docs/NETWORK_LAB.md).


## Experimental graphical HTTPS

```sh
build/hemato-browser --responsive-web-ui "$PWD/build/hemato-session-renderer" "$PWD/build/hemato-network"
# Fixed 800×600 compatibility mode: --experimental-web-ui
```

Type a public HTTPS URL (e.g. `https://example.com/`) or press Ctrl+L. Use Ctrl+T for a new tab, Ctrl+Tab to switch, Ctrl+W to close and Ctrl+R to reload. The separate network
worker supplies a bounded, verified final URL and HTML to the broker, and the
sandboxed renderer runs with scripts disabled. UTF-8 HTML is limited to 64 KiB; same-origin CSS, PNG/JPEG/WebP and direct TrueType resources have separate strict budgets and MIME/redirect checks. The four-tab laboratory reloads the selected document from its verified snapshot; responsive mode reflows the active document; full asynchronous renderer scheduling remains pending. Do not enter credentials or browse private data.


## Chrome extension compatibility foundation

Manifest V3 compatibility is a future target; development is paused until the browser-first gates pass. The current Blood-only
laboratory inspects manifests and requested permissions, evaluates conservative
URL patterns and simulated explicit origin grants, and demonstrates a
sandboxed isolated one-shot content script changing a DOM snapshot. The trusted in-memory registry also models local package identity, explicit
origin/API consent, revocable document tickets, and isolated transactional JSON
storage. A trusted disposable profile lab persists synthetic package settings
across processes using validated snapshots and durable atomic replacement. It
also experiments with native `chrome.runtime.getManifest()` and callback-based
`chrome.storage.local.get/set/remove/clear` in a separate, permission-checked synthetic realm.
No real extension install, production profile management, background
workers, or store compatibility.
See [MV3 architecture, tests, and roadmap](docs/EXTENSIONS_MV3.md).
