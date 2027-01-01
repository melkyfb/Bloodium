# BLS1 persistent local document session

## Scope and topology

A new `app.session_renderer` entrypoint is separate from the existing BLDM
one-shot renderer and CLI. The browser starts one dedicated child per document,
using the same seccomp filter before reading its first byte. Both sides are
written in Blood. The browser shell never receives DOM pointers, code,
credentials, file paths or network authority from the child.

```
Trusted chrome → private pipe → sandboxed document renderer
                Load HTML     → parse HTML, run scripts only if explicitly enabled
                Click (x,y)   → hit test represented boxes, dispatch click, re-layout, typed link intent
                Scroll (y)    → clamp document offset, repaint fixed viewport
                ← typed 800×600 RGBA frame
```

Only two registered local addresses exist. `about:demo` is supplied by the
operator at launch, capped at 4,072 bytes by the interactive broker so the
initial frame fits the Linux 4,096-byte atomic pipe write; the direct
session protocol accepts up to 64 KiB. No arbitrary URL, file, or external
resource acquisition. The browser allows one outstanding command; a successful
new navigation creates a new child and disposes of the old one. Failed
navigation keeps its previous frame/history. Failed event retains the last
frame, reaps the failed process and offers Reload to restore the renderer.
Closing the window aborts/reaps the child. State is intentionally reset on
reload, back/forward, or another navigation. The UI is synchronous and uses a
five-second absolute response deadline, ten-minute child lifetime, and a
maximum of 256 requests per document (including Load). Reload to restore an
expired or exhausted session.

## Wire format

Little endian, exactly 24-byte header plus body. Magic BLS1, version 1,
reserved byte zero. Every request ID is nonzero and strictly increasing from 1,
bounded to 256. Epoch is nonzero and fixed for the document. Invalid fields,
out-of-order inputs, wrong epoch, partial frames or invalid UTF-8 fail closed.
The header is validated before any body allocation; only Load has a body.

| Offset | Size | Field |
| --- | --- | --- |
| 0 | 4 | BLS1 |
| 4 | 1 | Version 1 |
| 5 | 1 | Kind 1 Load, 2 Click, 3 Scroll, 4 Frame |
| 6 | 1 | Load flags: bit 0 = script opt-in; Frame: 0/1/2/3 typed link intent; commands zero |
| 7 | 1 | Reserved zero |
| 8 | 4 | Request ID, echoed in response |
| 12 | 4 | Document epoch, echoed in response |
| 16 | 2 | Click x 0..799; Frame actual scroll; zero otherwise |
| 18 | 2 | Click y 0..599; Scroll absolute desired y ≤16,384; Frame maximum scroll |
| 20 | 4 | Load UTF-8 byte length ≤65,536; commands zero; Frame exactly 1,920,000 |

Frame body is tightly packed RGBA bytes (800×600×4). Frame flag 0 means no navigation, 1 means about:home, 2 means about:demo, 3 means blocked destination; any other value is rejected. The broker accepts nonzero navigation flags only on a response to a user click, never Load or Scroll. Only the trusted chrome resolves the two typed destinations. All other schemes, arbitrary files, external addresses, downloads and new-window navigation are blocked. The renderer never sends an arbitrary URL to chrome. Actual scroll is never
greater than maximum. Both are validated; output length, type, request ID and
epoch must match. No pointer or executable command payload. EOF at a complete
boundary closes the session; partial or malformed input exits nonzero.

## Engine and bounds

The JS interpreter retains its global scope, listeners, DOM and originating
AST program IDs. Closures call the program that created them rather than
whatever script happens to be active; this also fixes cross-script function
calls in the one-shot path. The runtime has cumulative expression/statement
step and call depth limits plus 512 retained programs. This is not full
ECMAScript or an audited memory/CPU quota solution.

Pointer hit testing walks represented layout boxes in reverse paint order,
skips hidden/non-painted boxes and validates viewport coordinates; it does not
yet support inline fragment identities, full stacking contexts, transforms,
pointer-events, and most default actions. Represented anchor boxes support exact registered local links after click dispatch, honoring preventDefault and rejecting download/non-self target. Inline-only fragments still have no individual hit boxes. Scroll is clamped to document
height capped at 16,384px. Painting translates y coordinates into a fixed-size
raster and clips fill loops before conversion, preventing enormous off-screen
rectangles from driving huge paint loops. No full-document raster is allocated
for scrolling. Keyboard DOM events, input controls, text selection, focus,
resize/reflow, native Wayland/Win32 and real network navigation remain pending. Both renderers lower RLIMIT_AS to at most 512 MiB, RLIMIT_CPU to 15 cumulative CPU seconds, and RLIMIT_CORE to zero before reading input, preserving stricter inherited values.

## Reproduction

```sh
blood build --offline --release app.session_renderer.main -o build/hemato-session-renderer
blood build --offline --release app.browser.main -o build/hemato-browser
build/hemato-browser --trusted-session-ui "$PWD/build/hemato-session-renderer" --script < examples/interactive.html
SESSION_RENDERER="$PWD/build/hemato-session-renderer" python3 tests/session_integration.py
BROWSER="$PWD/build/hemato-browser" SESSION_RENDERER="$PWD/build/hemato-session-renderer" python3 tests/session_gui_integration.py
SESSION_RENDERER="$PWD/build/hemato-session-renderer" python3 tests/link_integration.py
BROWSER="$PWD/build/hemato-browser" SESSION_RENDERER="$PWD/build/hemato-session-renderer" python3 tests/link_gui_integration.py
BROWSER="$PWD/build/hemato-browser" SESSION_RENDERER="$PWD/build/hemato-session-renderer" python3 tests/link_policy_integration.py
```

Tests verify persistent state on two actual clicks, clamped scroll and reverse
scroll, stale epoch, replay, malformed/truncated frames, no-script default,
kernel seccomp and inherited FD closure before input, actual X11 events,
child replacement on reload and reap on window close. Python is test
instrumentation only, not runtime. No remote browsing or complete security
claim. Existing release gates still require finer-grained resource quotas, authenticated
principal/channel policy, deeper sandbox review, TLS/PKI and web standards.
