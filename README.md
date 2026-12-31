# HematoBrowser and Bloodium

HematoBrowser is an experimental browser built in Blood. **Bloodium** is its reusable web engine and, eventually, its standalone browser platform. Both live in this monorepo; they are not Chromium forks and do not embed Chromium, Blink, V8 or WebKit. Chromium's architecture is a reference, while web standards and reproducible conformance suites define behavior.

**Status: pre-alpha laboratory software.** Only trusted local fixtures and loopback HTTP are supported for laboratory testing. No HTTPS, site isolation or production security claim. The broker renderer installs a preliminary Linux x86-64 seccomp filter; direct headless mode remains trusted-only. The native desktop shell is a placeholder; its current Blood UI dependency has a platform build blocker. No Windows build is verified.

## Build and test

The current dependency lock is based on upstream Blood v0.0.28. Use a compatible compiler and a locally installed dependency cache.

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
| `net/http/` | Experimental HTTP/1.1 client, separate from rendering |
| `app/headless/` | CLI and host resource acquisition/output |
| `app/browser/` | Future desktop embedder (currently UI spike) |
| `core/ipc/`, `app/broker/`, `app/renderer/` | Experimental one-shot subprocess protocol, trusted laboratory only |

See the canonical [technical specification v2](docs/SPECIFICATION_V2.md) ([PDF](docs/Bloodium_HematoBrowser_Technical_Specification_v2.pdf)), [architecture](docs/BLOODIUM.md), and [current status](docs/STATUS.md). The [original specification v1](Blood_Browser_Especificacao_Tecnica_v1.pdf) is retained as historical context. All development and canonical technical documentation use English.

## Experimental process boundary

The new [IPC v1 protocol](docs/IPC_V1.md) launches a dedicated renderer for a trusted local HTML fixture. The renderer installs the preliminary [Linux seccomp sandbox](docs/SANDBOX_LINUX.md) before reading input; other platforms fail closed. See the protocol document for build and negative tests. It is not a complete browser safety boundary.
