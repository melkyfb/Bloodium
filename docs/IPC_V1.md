# Bloodium IPC v1 — one-shot trusted-laboratory broker

Status: experimental implementation on Linux x86-64, validated with Blood 0.0.28. This closes only the first process-boundary subtask of P0-03. The renderer now installs the preliminary [Linux seccomp filter](SANDBOX_LINUX.md); this is not complete origin enforcement, a persistent renderer, or a secure browser. Do not use arbitrary remote content. The broker requires `--trusted-local`, defaults scripts off, and accepts only trusted UTF-8 HTML over stdin. The absolute renderer executable path is trusted operator configuration, never page data. No shell is invoked. Windows has not been validated.

## Implemented topology

```
CLI operator (trusted fixture)
        | stdin: <= 64 KiB UTF-8
app/broker (Env, Stdio, Process)
        | private stdin pipe, BLD v1 request
app/renderer child (Stdio only, dependency: Bloodium)
        | private stdout pipe, BLD v1 response
app/broker validates response and returns text or raw RGBA pixels
```

The renderer gets an already acquired document, viewport and explicit script flag. It declares only the `Stdio` capability and has no direct filesystem, network or process package dependency. This is a Blood compile-time boundary, supplemented by the mandatory Linux x86-64 closed syscall filter. It is not proof of complete security. The broker launches an absolute Linux path using `std.sys.spawn_io`, gives the child an empty environment (verified with a test sentinel), discards stderr, uses a private owned process group and a five-second command budget. It validates correlation and kills/aborts on timeout, write/read failure or excess output. Seccomp installation and basic FD denial are now proven; deeper sandbox review, Landlock/namespaces defense-in-depth and handle-inheritance audits remain required for P0/G1. Do not enable remotely loaded content because this process boundary exists.

## Wire format

All integers little-endian. Exactly one request and one response per child. Mandatory 24-byte header before a UTF-8 text or binary raster body. `BLDM` (ASCII) is the magic. Frames with unknown version, kind or flags, reserved byte, invalid IDs, excessive limits, ininvalid UTF-8 in text messages, truncation or trailing bytes must be rejected. Response flags must be zero. Text/error dimensions must be zero; raster dimensions must match the request.

| Offset | Size | Field | Requirement |
| --- | --- | --- | --- |
| 0 | 4 | magic | `BLDM` |
| 4 | 1 | version | `1` |
| 5 | 1 | kind | `1` request, `2` text success, `3` error, `4` RGBA success |
| 6 | 1 | flags | request bits: 1 = script opt-in, 2 = raster; response: 0 |
| 7 | 1 | reserved | zero |
| 8 | 4 | request_id | nonzero; broker-owned, response must match |
| 12 | 4 | epoch | nonzero document epoch; response must match |
| 16 | 2 | width | text request 1..2048; raster 1..800 (width) / 1..600 (height); raster response matches; text/error zero |
| 18 | 2 | height | text request 1..2048; raster 1..800 (width) / 1..600 (height); raster response matches; text/error zero |
| 20 | 4 | payload_len | request <= 65,536; text/error <= 262,144; raster exactly width × height × 4 <= 1,920,000 |
| 24 | N | payload | exact-length valid UTF-8 for text; RGBA bytes for raster; no trailing data |

The one-shot broker uses IDs 1/1 only; correlation protects against malformed/stale frames in this fixture, not authentication. A production multi-document broker must allocate unique monotonic IDs, authenticate channels and bind context tokens to broker-owned origin/epoch. Output size is checked as chunks arrive; the local renderer still needs separate memory, CPU and parser quotas. The raster variant delivers a clipped, tightly packed RGBA viewport with no renderer-originated pointers, decoded only after correlation and exact dimension/size validation. The broker CLI --rgba selects this variant. Text mode retains the original budget. Persistent DOM/raster frame multiplexing and cancellation remain future work. Errors are generic; child stderr is discarded and malformed messages never forwarded to trusted chrome.

## Reproducible tests

```sh
blood check --offline
blood test --offline
blood build --offline app.headless.main -o build/hemato-headless
blood build --offline app.renderer.main -o build/hemato-renderer
blood build --offline app.broker.main -o build/hemato-broker
BIN="$PWD/build/hemato-headless" python3 tests/integration.py
RENDERER="$PWD/build/hemato-renderer" BROKER="$PWD/build/hemato-broker" python3 tests/ipc_integration.py
build/hemato-broker --trusted-local "$PWD/build/hemato-renderer" < examples/hello.html
```

Historical initial IPC verification: 55 Blood unit tests (4 protocol tests, 3 facade tests, 48 initial tests); 24 original integration and 21 new IPC integration checks. Workspace check and new-file lint clean; freshly linked Linux headless, broker and renderer. Native ELF `DT_NEEDED` for broker/renderer lists `libc.so.6`; not proof of transitive source purity. Local integration covers static/script-opt-in, malformed/truncated/oversized UTF-8 frames, invalid flags/viewport, stale epoch and request ID, child failure, invalid reply, stdout budget, hung-child timeout, and environment sentinel denial. Python creates local test doubles only, not product implementation.

## Next steps

1. Extend and independently review the implemented Linux pre-input seccomp and FD closure; add resource limits, namespaces/Landlock defense-in-depth and a Windows restricted-token/Job/AppContainer adapter. Test fail-closed behavior across kernels. Do not use a C shim or an unsafe no-sandbox fallback.
2. Persistent broker protocol with authenticated channel identity, per-document tokens, monotonic IDs/epochs, frame types and credit-based streaming; cancellation/revocation and process failure recovery.
3. Native UI surface and typed rendered frame transport; no untrusted renderer pointers; test local document chrome/resize/click and crash recovery. Keep GUI build blocker and TLS/PKI release gates explicit.
