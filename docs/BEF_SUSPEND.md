# ADR-010: Explicit view suspension and cooperative restoration

A hidden embedded view can release all renderer workers without losing
its logical view identity or consuming a fresh fleet slot. The host,
not the renderer, chooses when a view is hidden. BEF stores only the last
validated viewport width/height and scroll offset (plus the existing
frame token/generation counter). It does not retain HTML, pixels,
scripts, profile data, history, credentials or DOM state. The host must
provide a trusted static document again to resume.

- `suspend(mut session) -> Option<SuspendedView>` requires an earlier
  validated document. A never-loaded view is rejected without cancelling
  its first pending candidate. For a previously committed or lost
  document, reap the current worker and any pending input and replacement
  candidate. Explicit suspension discards their unfinished outcomes.
  Keep the last committed token, width, height and scroll as metadata and
  expose State.Empty; `suspended_view(session)` returns that snapshot.
  Repeated suspension cancels any running restoration and returns the
  original snapshot. Old input is rejected with NoDocument while suspended.
- `begin_resume(mut session, html) -> BeginLoad` requires a suspended
  snapshot and no active load. As with ordinary cooperative loading,
  validate the bounded trusted HTML and configured executable, consume a
  new generation and start one sandboxed candidate. `poll_load` first
  validates its initial frame, then cooperatively applies the saved
  viewport and scroll using the existing correlated broker operations.
  Scroll is clamped to the new document's validated maximum. Each poll
  still performs at most one bounded pipe operation. The first frame
  exposed to the host is the completely restored frame; intermediate
  pixels, link intents and tokens are never published.
- Resume failure, timeout, malformed reply or `cancel_load` reaps the
  candidate/restoration worker and retains the parked snapshot; retry
  consumes another generation. Ordinary `begin_load` or
  `load_trusted` may instead start a fresh document; only success clears
  the snapshot, and no geometry restoration is implied in that path.
- A successful resume keeps view identity but commits a fresh generation
  and the final correlated sequence; the former frame token is stale.
  `has_pending_load` includes the viewport/scroll restoration phase.
  The view remains Empty and rejects input until final publication.
- `fleet_suspend`, `fleet_suspended_view`, and `fleet_begin_resume`
  route this behavior by view identity. A suspended view still occupies a
  fleet slot, but has no renderer process and no pending polling until
  explicit resume. Closing a view/fleet consumes any resume worker.

This explicit opt-in resource control is not automatic tab eviction,
serialization, full browser session restoration or a production
security boundary. Existing bounded process/IPC validation, capability
grants and trusted-local Linux scope remain unchanged. There is no
network or storage access, no additional worker per view, and no claim
of a hard real-time bound.
