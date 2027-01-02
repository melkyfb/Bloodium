# Bloodium

![Bloodium — The web, rendered in Blood.](docs/assets/readme-banner.svg)

[![Native Linux / Windows CI](https://github.com/melkyfb/Bloodium/actions/workflows/distributions.yml/badge.svg?branch=main)](https://github.com/melkyfb/Bloodium/actions/workflows/distributions.yml)

[Releases](https://github.com/melkyfb/Bloodium/releases) · [Embedded framework](docs/EMBEDDED_FRAMEWORK.md) · [HematoBrowser](https://github.com/melkyfb/HematoBrowser)

Bloodium is an independent browser engine and platform implemented in Blood, inspired by Chromium's architecture and driven by web standards. It is not a Chromium fork, and does not embed Chromium, Blink, V8 or WebKit. [HematoBrowser](https://github.com/melkyfb/HematoBrowser) is the first embedder.

**Pre-alpha laboratory software.** Remote scripts are disabled. The HTTPS provider is experimental and unaudited; do not use for personal or untrusted browsing or enter credentials. Linux renderer sandboxing is preliminary; Windows currently supports only headless execution.

## Components

- `engine/`: URL, DOM, HTML, CSS, JavaScript subset, layout and paint.
- `gfx/raster/`: CPU raster, glyphs, images and retained scrolling.
- `bloodium/`: reusable render and session API.
- `core/`: typed IPC, broker and preliminary sandbox.
- `net/`: HTTP and experimental bounded web resource acquisition.
- `extensions/`: experimental MV3-compatible labs, not full Chrome extension support.
- `app/`: headless CLI, isolated renderer, network and broker workers, test tools.
- `tests/`: native integration, reference fixtures and raster benchmarks.

The engine has no dependency on HematoBrowser or its UI. Its workspace exposes the existing package names and entry points; the host is responsible for windowing, browser chrome, user permissions and agent consent. See [architecture and limitations](docs/BLOODIUM.md) and [status](docs/STATUS.md). Native Grid now supports bounded concrete pixel/percentage columns mixed with fractional and intrinsic-auto tracks, and definite-axis percentage gaps. See the [rendering fidelity report](docs/RENDERING_FIDELITY.md) for actual portfolio and W3C geometry evidence.

## Build and verify

Use the pinned Blood 0.0.28 toolchain and package lock.

```sh
blood pkg fetch
blood pkg fetch --frozen
blood check --offline
blood test --offline
mkdir -p build
blood build --offline --release app.headless.main -o build/bloodium-headless
BIN="$PWD/build/bloodium-headless" python3 tests/integration.py
build/bloodium-headless --no-js --screenshot /tmp/bloodium.png examples/hello.html
```

On Linux, `bash scripts/release-linux.sh dist` produces the standalone engine and workers with integration tests. Windows uses `scripts/release-windows.ps1` for headless-only packaging. Release provenance records the exact commit and archive SHA-256; binaries are unsigned.

## History

This repository retains the original public HematoBrowser commit ancestry up to the extraction. No source was mechanically copied from Chromium. See [migration decision](docs/REPOSITORY_SPLIT.md) and [font attribution](docs/licenses/).


## Bloodium Embedded Framework (BEF)

The experimental `bloodium.embed` package supplies an explicit, linear
session handle and typed local document events to independent Blood hosts.
Multiple views use issuer-scoped identities, independent rendering and explicit
close. See [multi-view API migration](docs/BEF_MULTI_VIEW.md).
See [the bounded embedding API and security boundary](docs/EMBEDDED_FRAMEWORK.md).
An independent Linux CLI example built with the release demonstrates the
native lifecycle without browser chrome:

```bash
./bin/bloodium-embed-demo --trusted-local "$PWD/bin/bloodium-session-renderer" < examples/hello.html
./bin/bloodium-embed-demo --trusted-local-pair "$PWD/bin/bloodium-session-renderer" < examples/hello.html
```

Run only with the trusted installed renderer and trusted local static fixtures.
No CEF ABI, Chromium dependency, production browsing or Windows GUI is claimed.
