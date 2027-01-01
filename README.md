# HematoBrowser and Bloodium

HematoBrowser is an experimental browser built in Blood. **Bloodium** is its reusable web engine and, eventually, its standalone browser platform. Both live in this monorepo; they are not Chromium forks and do not embed Chromium, Blink, V8 or WebKit. Chromium's architecture is a reference, while web standards and reproducible conformance suites define behavior.

**Status: pre-alpha laboratory software.** Only trusted local fixtures and loopback HTTP are supported for laboratory testing. No HTTPS, site isolation or production security claim. Renderer children install a preliminary Linux x86-64 seccomp filter plus per-process CPU/address-space/core-dump limits; direct headless mode remains trusted-only. A fixed-size X11/XWayland laboratory viewport now supports two explicitly registered local pages, an address field, history, reload, page clicks, registered internal links and wheel scrolling with a persistent sandboxed document renderer. This is not a general web browser or native Wayland backend. No Windows build is verified.

## Pre-alpha distributions

The native distribution pipeline produces a Linux X11/XWayland laboratory
archive and a Windows x86-64 headless-only archive after their independent CI
checks pass. See [distribution instructions](docs/RELEASES.md). Neither package
is a production web browser; Windows has no GUI/sandbox implementation yet.

## Build and test

The verified compiler is Blood v0.0.28. The workspace currently has no external Blood package dependencies; the Linux preview links the system X11 client library.

```sh
blood check --offline
blood test --offline
mkdir -p build
blood build --offline app.headless.main -o build/hemato-headless
BIN="$PWD/build/hemato-headless" python3 tests/integration.py
build/hemato-headless --dump-dom examples/hello.html
build/hemato-headless --no-js --screenshot /tmp/hemato.png examples/hello.html
```

Always rebuild from source before testing: the initial repository included a historical executable. Python is only a fixture/test harness, not part of the browser implementation.

## Repository layout

| Path | Role |
| --- | --- |
| `bloodium/` | Reusable engine facade, pure already-acquired HTML rendering API |
| `engine/` | URL, DOM, HTML, CSS, JS subset, layout and paint |
| `gfx/raster/` | Software RGBA raster and PNG encoding |
| `net/http/` | Strict experimental HTTP/1.1 client, separate from rendering |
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

The GUI still has no arbitrary web URL navigation. An explicit operator-selected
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


## Chrome extension compatibility foundation

Manifest V3 compatibility is an explicit target. The current Blood-only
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
