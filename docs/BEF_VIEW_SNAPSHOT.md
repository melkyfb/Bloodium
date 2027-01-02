# ADR-011: Metadata-only view inventory

A tab manager must distinguish an empty view, a parked view with old
pixels, a live view accepting input, an in-flight command, a candidate
load, a resume restoration and a superseded completion. Before this
milestone the host had to reconstruct this from multiple calls and
its own mutable state. The optional read-only snapshot API reports one
coherent observation of the owned session or fleet without advancing
its scheduler.

- `view_snapshot(session) -> ViewSnapshot` copies only small scalar
  metadata: logical identity, last committed frame token and validated
  viewport/scroll/max-scroll, current or historical disposition,
  existing State, suspension flag, load/input stage, owned worker count,
  remaining live message budget and local input readiness.
- No committed frame yields None. Current means the most recently
  published validated frame of a Ready view (not proof its process
  remains alive). Historical means an earlier committed frame of a
  Lost or Empty/parked view, never valid for new input. During resume,
  intermediate candidate frames never appear in the snapshot.
- Load stage is Idle, Candidate, ResumeCandidate or Restoring. Input
  stage is Idle, InFlight or Superseded (a completion notification,
  not a worker). Owned worker count is derived from the actual owned
  live, candidate, input and restoration handles; this is not an OS
  PID/liveness check. A suspended idle view reports zero workers.
- Input readiness reflects the currently committed live transport,
  remaining message quota and absence of pending input/notification.
  It neither authorizes future commands nor replaces validation of
  identity, token, bounds, message quotas or failure at dispatch time.
  A load may coexist with old-document input. Remaining message budget
  is None when the live transport is not currently available.
- `fleet_view_snapshot(fleet, identity)` returns None for foreign,
  closed or unknown identity. `fleet_snapshot(fleet)` copies at most
  the configured capacity (maximum 16) of current view snapshots,
  plus capacity, owned worker count and number of pending operations
  (including stale completion notifications); vacant slots are omitted.
  Inventory iteration follows storage slots, not a tab ordering API.
  Reused slots retain a new issuer serial, and never recreate old views.

Previously returned snapshots are independent observations: subsequent
load, input, suspend, close or replacement does not mutate them.
No poll, child spawn, system service, clock access or I/O occurs while
taking a snapshot, and the round-robin cursor is not changed. No pixel
buffers, HTML, URLs, executable paths, credentials, DOM, script state,
or native handles are exposed, retained, serialized or copied by this
API. No new grants, dependencies, wire formats or security boundary.
This is a trusted-local embedding observation, not a global process
monitor or production-browsing assurance.
