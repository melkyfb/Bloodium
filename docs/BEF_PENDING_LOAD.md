# ADR-006: Cooperative candidate loading

An embedded view may begin a trusted-local replacement without waiting for
renderer output. The host's existing event loop advances one bounded pipe
operation per tick; the current committed document stays usable, and other
views remain independent. This is cooperative I/O, not a thread scheduler.

- `begin_load(mut session, html) -> BeginLoad`: reject oversized input,
  invalid trusted executable configuration, or a second pending candidate.
  Each accepted attempt consumes a fresh generation. Spawn one sandboxed
  renderer with the same environment/lifetime configuration as a normal
  local load. No scripts, URL/network/profile/filesystem authority.
- `poll_load(mut session, budget_ns) -> LoadProgress`: Idle, Pending, or
  Complete carrying the existing Outcome. One pipe operation per call.
  Clamp the caller's read wait to 10 ms; zero budget performs no pipe I/O (an expired deadline still fails). Retain the
  existing five-second send deadline and five-second receive deadline.
  CPU work, spawning and OS scheduling are not hard real-time bounded.
  Validate the correlated header before accepting the bounded complete
  frame, reject malformed dimensions, sequence/epoch, length, truncated
  reply or initial navigation, and commit only after complete validation.
- `cancel_load(mut session) -> bool`: reap the candidate without touching
  the committed renderer or its frame; true only when a candidate existed.
- `has_pending_load(session) -> bool`: host scheduling helper.
- `close(move session)`: retire both owned children. Existing synchronous
  `load_trusted` and `dispatch` remain supported; synchronous replacement
  refuses a second candidate with InvalidInput. Dispatch operates on the
  latest committed frame, even while its replacement is pending.
  [ADR-008](BEF_INTERLEAVED.md) permits cooperative input and load
  to coexist, with deterministic supersession when the candidate wins.

A failed or cancelled candidate cannot consume a committed frame sequence,
and its attempted generation is never reused. A delayed reply cannot
commit after cancel; there is no callback queue or thread race.
The application controls active view count and poll scheduling.
A host must explicitly close the handle even if it abandons polling.

This additive pre-alpha API grants no new capabilities, changes no wire
formats, and does not make hostile browsing safe. Existing synchronous
input dispatch may still wait for its own bounded reply. The native
example and tests use only synthetic trusted-local documents.
