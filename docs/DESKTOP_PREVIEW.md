# Bloodium graphical laboratory preview

## Scope and platform
Linux x86-64, Blood 0.0.28, X11 or XWayland, standard 24-bit TrueColor RGB visual.
All project runtime source is Blood; direct FFI calls the operating system's
X11 client ABI and libc. No project C shim, external UI package, Chromium,
browser toolkit or foreign-language helper is used. The shell ELF depends
directly on libX11.so.6 and libc.so.6; the renderer depends on libc.so.6 only.
This is a portable-engine integration milestone, not native Wayland or Windows.

## Design and data boundary

Trusted local fixture → broker (one-shot) → sandboxed renderer →
validated frame (800×600×4 RGBA bytes) → Blood X11 window.

The renderer uses the pre-input seccomp policy and clips raster allocation
to the requested viewport. Raster requests are bounded to 800×600; type,
dimensions, byte count and IDs are validated by the broker. Text/error limits
stay unchanged. The display shell accepts only exact-size raw pixels after an
explicit --trusted-local-rgba switch; it does not parse HTML/JS or acquire
page resources. The X11 shell is trusted, not itself sandboxed. X11 does not
provide compositor-level isolation between clients. Unsupported visuals fail
closed; no unsafe fallback. Only use trusted fixtures, with scripts opt-in.

## Implementation
X11 window creation, close protocol, expose redraw and RGB rendering are direct
Blood FFI. The original UI spike and its external Blood dependencies were
removed from the workspace lock. The fixed viewport does not yet respond to
page clicks, keyboard, scroll, links or resize/reflow. It is not a screenshot
viewer for a file: each invocation receives a newly rendered frame directly
through the sandboxed child and broker. Closing the window does not affect
other applications.

## Verification
Use the README build commands, then:
```sh
RENDERER="$PWD/build/hemato-renderer" BROKER="$PWD/build/hemato-broker" python3 tests/raster_integration.py
BROWSER="$PWD/build/hemato-browser" python3 tests/browser_integration.py
```
The latter requires DISPLAY and xwininfo, opens only its own test window,
samples its pixel via XGetImage, and sends a window-manager close to that
window. Python is test instrumentation only. Tests reject truncated/oversize
frames, wrong dimensions, mismatched type and stale correlation, and verify a
tall HTML fixture clips to the requested viewport and preserves CSS color.

## Next
Add a long-lived navigation/session broker, authenticated document IDs, resource
quotas, viewport resize and scroll, then input events and repaint. Implement
native Wayland and Win32 adapters in Blood without project C shims; preserve
the renderer's denied display access. Real remote browsing remains gated on
sandbox, networking, TLS/PKI, web security and compatibility tests.
