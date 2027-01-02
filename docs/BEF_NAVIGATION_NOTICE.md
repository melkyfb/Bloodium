# ADR-015: Typed local navigation notices

The trusted-local BEF already reports `Frame.navigation_blocked` when
a validated renderer click requests a destination. Hosts cannot tell
which of the registered local destinations was requested. Expose a
bounded metadata-only, one-slot notice for the most recently committed
frame without exposing any URL, HTML, script, native handle or remote
navigation authority.

A `NavigationNotice` contains the exact resulting `FrameToken` and
`LocalNavigation` (Home, Demo or Blocked). The original Frame and
navigation_blocked flag remain unchanged. Blocked denotes a rejected
destination, not permission to inspect, resolve or execute it; Home
and Demo are only suggestions for registered trusted-local destination
selection by host policy, not an instruction to navigate. The host
must explicitly choose and supply trusted HTML through the existing
guarded load API if it wants to follow one. No arbitrary href is
returned; the existing local broker denies Href and navigation flags
on anything other than validated clicks.

The session has one bounded slot, overwritten (or cleared on Noop)
by the next verified committed frame. `navigation_notice(session,
token)` is a side-effect-free peek, and
`take_navigation_notice(mut session, token)` consumes once. Fleet
equivalents address a specific view. Only the exact, quiescent Ready
frame may yield a notice. An absent, foreign, stale, busy, parked,
lost or closed view returns None without consuming another notice.
For a candidate pending against an old view, the notice is unavailable
until the candidate terminates; a failed or cancelled candidate may
leave the original exact frame and its notice unchanged. A subsequent
frame (including no-op input), suspension, retirement or loss clears
or replaces the notice. No pending notice is added to a historical
snapshot. Notice consumption does not change frame identity or
ViewSnapshot (this metadata is intentionally separate).

This API is not a queue, retransmission protocol, authorisation token,
persistent event log, liveness or security guarantee. No new protocol
bytes, dependencies, permissions, URL resolution, navigation, scripts
or remote input are enabled. Native verification uses actual typed
local anchor clicks, blocked external/file/javascript/download/new
window, one-shot and peer isolation behavior, pending candidate and
restoration lifecycle and malformed synthetic IPC (forged load/scroll
intent, local Href and wrong sequence). All children are reaped.
