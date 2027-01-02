# ADR-007: Cooperative input dispatch

The embedded view can schedule click, resize and absolute scroll without
waiting for a raster on its UI thread. This complements [cooperative
loading](BEF_PENDING_LOAD.md). The existing synchronous APIs remain
source compatible. The selected renderer receives exactly one correlated
command at a time.

- `begin_dispatch(mut session, token, command) -> BeginDispatch`:
  validate view identity, latest committed token, viewport/offset bounds
  and message quota before scheduling an owned operation. No pipe write
  occurs in this call. Return Started or Rejected with the existing reason.
- `poll_dispatch(mut session, budget_ns) -> InputProgress`: Idle,
  Pending, or Complete carrying an Outcome. Each tick advances at most
  one nonblocking write or bounded read. Zero budget performs no pipe I/O;
  deadline expiration still fails. The wait is capped at 10 ms; existing
  five-second send and receive deadlines apply. CPU processing and OS
  scheduling are not hard real-time bounded.
- Successful dispatch validates the correlated complete frame and link
  policy, applies compact scroll patches using the previous validated
  broker raster, and atomically commits the next sequence. No partial
  frame, speculative scroll position or navigation authority is exposed.
- `cancel_dispatch(mut session) -> bool`: retire and reap the in-flight
  renderer, marking the view Lost. Even if no bytes were sent, cancellation
  is deliberately conservative. The original command might have reached
  the renderer; retaining it could allow unobserved DOM or scroll state
  changes. No replay is attempted. Malformed, truncated and timed-out
  replies take the same fail-closed path. The host must explicitly load
  a new trusted document; it may retain old pixels only for presentation.
- `has_pending_dispatch(session) -> bool` exposes scheduling state.
  State remains Ready while an operation is pending because it describes
  the latest committed document, not its in-flight action.
- No second event (synchronous or cooperative) or document load may start
  in the same view while an event is pending. Likewise cooperative input
  refuses to start while a candidate load is pending; the original
  synchronous input during a candidate load remains supported. Busy
  conflicts use InvalidInput; wrong-view and stale-token rejection remains
  explicit. A neighboring view can continue its own work.

Close consumes the linear view and reaps any pending renderer. Neither
the new API nor the shared validation adds capabilities, scripts,
networking, profiles, credentials or wire changes. This is a trusted-local,
Linux laboratory feature, without Chromium/CEF ABI or production-browser
security claims.
