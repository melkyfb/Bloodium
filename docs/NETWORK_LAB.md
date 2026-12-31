# Bloodium strict HTTP and loopback acquisition laboratory

## Purpose and boundary

Prepare a separate network service without enabling arbitrary Internet browsing.
All product source is Blood. The current GUI is unchanged. The operator supplies
an absolute trusted network executable path and a canonical literal URL
`http://127.0.0.1:<explicit canonical port>/<path>`. No third-party host is
requested by this feature. The worker strictly validates this URL before
connecting; the broker checks it independently before spawning. Host aliases,
credentials, port zero, noncanonical ports, control characters, spaces,
backslashes, alternate IP spellings and other schemes are rejected. The
operator must authorize the actual local server: being on loopback is not
itself an authorization to access arbitrary services.

```
operator URL → broker ── bounded subprocess ── network worker
                         empty environment     literal 127.0.0.1 (no DNS)
                         five-second deadline  HTTP/1.1 strict parser
                         capped stdout         same-origin redirect checks
                         ← UTF-8 HTML ≤4,072 bytes
                         optional separate renderer → seccomp, scripts opt-in
```

Every redirect is checked before opening the next socket against the registered
scheme/host/port. Cross-port, external, file and other scheme redirects fail;
at most five redirects. Only HTTP 200 with explicit `text/html` (optional
`charset=utf-8`) and valid UTF-8 is handed onward. No sniffing, cookies,
credentials, proxies, or external resource loading. The network worker shares
per-process CPU (15 seconds), address space (512 MiB), disabled core dumps,
inherited FD closure and no-new-privileges limits. Unlike renderer processes,
it is **not kernel network-sandboxed**: code policy restricts the destination,
not Landlock/network namespaces. The renderer retains its closed syscall
allowlist with no network capability. The broker launches directly, not via a
shell; output is bounded to the interactive fixture budget and partial
responses discarded when the worker fails or stalls.

## HTTP framing and content hardening

The HTTP/1.1 parser now uses a bounded 32 KiB header scan, 8 KiB per line,
128 fields, and at most 16 MiB decoded entity body. Accepts exact HTTP/1.0
or HTTP/1.1 final status 200–599; interim responses are not implemented.
Header names must be HTTP tokens with no whitespace before the colon;
control bytes and obsolete folded lines are rejected. Reject duplicate critical
headers (including Content-Length, Transfer-Encoding, Content-Encoding,
Location, Content-Type), conflicting CL/TE, nonnumeric lengths, short or extra
body bytes, unsupported transfer codings, unknown content encodings, malformed
or truncated chunks, incomplete final chunk and disallowed framing trailers.
A complete chunk sequence requires CRLF after every chunk and a bounded trailer
section ending exactly at message end; bounded non-framing trailers are ignored.
For this strict one-response, connection-close laboratory subset, no pipelining
or extra bytes after completion are allowed. Content-Length can be descriptive
for 304 but no body, and 204 must have no body or Content-Length. Gzip and
deflate use Blood's bounded output APIs at decode time; decompression above
16 MiB is rejected. Invalid UTF-8 scalar sequences in legacy text decoding fall
back safely byte by byte, without creating surrogate code points. Worker HTML
requires valid UTF-8.

The origin equality helper refuses comparing serialized opaque "null" origins:
two opaque documents are not granted same-origin access merely because
serialization is equal. URL helper searches and normalization preserve UTF-8 scalar boundaries; percent encoding uses raw bytes without slicing inside a multibyte scalar. Non-ASCII hosts remain rejected pending IDNA. No full WHATWG URL compatibility is claimed.

## Verification

```sh
blood build --offline --release app.network.main -o build/hemato-network
blood build --offline --release app.broker.main -o build/hemato-broker
blood build --offline --release app.renderer.main -o build/hemato-renderer
NETWORK="$PWD/build/hemato-network" BROKER="$PWD/build/hemato-broker" RENDERER="$PWD/build/hemato-renderer" python3 tests/network_integration.py
```

Synthetic loopback HTTP and trap servers verify normal HTML, gzip/deflate,
same-origin redirect, cross-origin refusal with no trap request, external/file
refusals, MIME/UTF-8 filtering, HTML size bounds, decompression bombs,
truncated/ambiguous framing, non-200 response, malformed URLs, network worker
limits and actual stalled-server termination/reaping at five seconds.
A fetched fixture is passed to the isolated renderer with scripts disabled.
No live Internet endpoint is used.

## Remaining gates

The legacy direct headless HTTP client retains its original unrestricted
operator-directed HTTP transport and is trusted-lab-only; its read deadline
is not the broker-enforced network worker deadline. No arbitrary GUI URL
navigation or remote page scripts. Next: incremental bounded socket framing,
cancellable transport, kernel connection confinement, authenticated origin
and response context, audited TLS/PKI with certificate/hostname validation,
cookies and Fetch/origin/CSP controls; then controlled real website testing.
