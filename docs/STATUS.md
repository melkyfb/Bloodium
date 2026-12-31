# Compatibility status — pre-alpha

Canonical requirements and gates: [technical specification v2](SPECIFICATION_V2.md).

Scope: trusted local/loopback laboratory only. This is not a standards-conformance or production-readiness report. Original specification phases P0/A are incomplete. B is partial. C/D are pending.

| Feature | Current scope | Missing or blocked |
| --- | --- | --- |
| HTML/DOM | Tolerant tokenizer, implied tags, common entities, arena IDs with generations, DOM mutations | Full WHATWG insertion modes, streaming, Encoding Standard, WPT |
| CSS | Subset of selectors, shorthands, cascade, inline styles and UA defaults | Complete CSS syntax and CSSOM, dynamic pseudo-classes, external styles, broader properties |
| Layout/paint | Blocks, inlines, wrapping, simple flex, CPU text/background/border | Grid, tables, floats, margin collapse, images, Unicode shaping, transforms, compositor |
| JS | AST tree-walking subset, functions, closures, arrays, DOM queries and listeners; step/depth budgets | ECMAScript grammar/semantics, bytecode, GC, real timers/jobs, Promise, modules, Test262 |
| Wasm | None | Decoder, validator, interpreter, isolated memory and tests |
| Network | HTTP/1.1 GET, chunked, redirects, gzip/deflate, 16 MiB body limit | TLS/PKI, HTTP/2/3, Fetch policies and streams, response deadline, cookies/cache |
| Browser UI | Real fixed 800×600 X11/XWayland viewport; exact binary RGBA transport from sandboxed child; direct system ABI with no C shim | Native Wayland/Windows adapters, live navigation, tabs, resize/reflow, scroll, input bridge |
| Security | Bounded one-shot broker/renderer IPC, trusted-lab mode, child deadline and mandatory Linux seccomp filter with negative probes | Complete audited sandbox, Windows containment, persistent authenticated broker, origin enforcement, quotas, security policies, privacy, audited TLS |
| Release | Linux headless source build, selected app tests | Windows build, CI, dependency/SBOM audit, signed distribution and updates |

Direct use of `bloodium.render` retains explicit script opt-in and requires trusted, bounded input; it is not a policy-enforcing API. No external pages or real credentials until the security gates are proven. The Python integration fixture executes only against loopback and does not form part of the browser runtime.

## Verification of initial Bloodium extraction

31 December 2026, Linux x86-64 / Blood 0.0.28: clean source build of `app.headless.main`, 51 unit tests (including 3 new engine facade tests), and 24 loopback/file integration checks passed. Workspace `blood check` passed. Lint of the new engine/test files returned zero findings; existing CLI lint warnings predate the extraction. The rebuilt headless ELF declares only `libc.so.6` in DT_NEEDED (not proof of transitive source purity). GUI and Windows were not validated by this change.

## Latest implementation: IPC v1

55 unit tests, 24 headless integration checks, 21 IPC integration checks; Linux source builds of headless, broker and renderer passed. IPC lint and workspace check passed. See [protocol details and limitations](IPC_V1.md). No OS sandbox or Windows/GUI claim. The v2 PDF is an architecture baseline, not a live test report.

## Latest implementation: Linux seccomp filter

The dedicated renderer installs a closed x86-64 Linux syscall filter with no_new_privs, TSYNC and inherited FD closure before input. Tests validate kernel-level denial of file/network/fork/exec, executable mmap/mprotect, actual FD closure and continued rendering. Direct headless remains trusted-only. See [sandbox architecture and current blockers](SANDBOX_LINUX.md).


## Latest implementation: graphical laboratory preview

58 Blood unit tests, 24 headless, 21 IPC, 4 sandbox, 7 raster transport and 3 live X11/XWayland checks passed (117 total aggregated checks). Linux release builds and workspace check passed. The preview displays verified RGBA pixels from the isolated renderer; test samples a pixel from the app's own live window and verifies window-manager close. The external UI package and its failed C shim were removed. This is not a production GUI. See [desktop preview](DESKTOP_PREVIEW.md).
