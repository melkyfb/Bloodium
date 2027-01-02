# ADR-008: Interleaved cooperative loading and input

Supersedes the same-view scheduling restriction in ADR-007. A view may
own one old-document input operation and one replacement candidate
simultaneously, on separate renderer transports. The old frame remains
committed while the candidate is pending. Existing correlation, deadline,
sandbox and capability checks are unchanged.

- Either `begin_load` or `begin_dispatch` may start first. The synchronous
  replacement API `load_trusted` still rejects while an input is in flight;
  synchronous input still rejects a second input. Only one candidate and
  one input are permitted.
- If the old input reaches a validated terminal outcome first, publish it
  normally. If it fails, mark the committed renderer Lost; a separate
  pending candidate may still succeed. Candidate failure or cancellation
  never affects old input.
- If the candidate validates first, immediately reap the old input
  renderer (if any), publish the new generation's initial frame, and
  record exactly one superseded-input completion. The old raster or
  link intent can never be returned after this publication.
  `poll_dispatch` delivers Complete(Rejected(StaleFrame)) once, then Idle.
  `has_pending_dispatch` remains true until that completion is consumed;
  both input APIs reject a new action with InvalidInput until it is
  consumed, preventing an old completion from being mistaken for a
  newer command. A second candidate may be started, but must not erase
  the pending notification. `cancel_dispatch` may discard the
  notification and returns true without retiring the new renderer.
- Closing the view reaps both independently owned workers (or the
  current worker if old input already superseded), regardless of order.
  Cancelling old input while candidate pending marks old renderer Lost
  but does not cancel candidate. Input cancellation after publication
  only discards obsolete completion.

The host drives both poll functions; no asynchronous callback, queue,
thread scheduler, speculative state, new network/files/script access,
credentials or OS privileges. Poll order defines observable frame order
atomically. This is not a real-time or hostile-browsing guarantee.
