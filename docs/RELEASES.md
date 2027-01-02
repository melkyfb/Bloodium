# Bloodium laboratory distributions

Independent engine releases are Linux x86-64 (headless CLI, renderer, broker, network and laboratory tools) and Windows x86-64 (headless CLI only). No GUI is shipped here: HematoBrowser implements the GUI separately. Archives include source commit, examples and font notices. The pinned Blood runtime is unaudited; public static HTTPS is experimental, remote scripts disabled. Do not enter credentials or browse hostile content. Archives are unsigned; SHA-256 provides integrity, not authentication.


Linux standalone engine archives also include the native
`bin/bloodium-embed-demo` example consumer for the trusted local BEF
session API. It uses the packaged `bloodium-session-renderer` and is
verified against real and malformed synthetic IPC workers. It does not
ship a native GUI or claim a CEF ABI. The Windows archive remains
headless-only and does not include this Linux-only session example.

The same Linux binary accepts `--trusted-local-pair` to exercise independent
local views and correlated input. The native integration validates cross-view
rejection and per-view failure/close behavior.


### Concrete Grid column geometry

Linux native gate now includes `grid_percentage_reference.py`, exercising
bounded fixed pixel/percentage columns, remaining fractional space, legacy
gap aliases and percentage shorthand, and overflow geometry using trusted
local fixtures. Optional Firefox comparison is test-only. No general CSS
Grid conformance or new web privileges.
