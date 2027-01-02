# ADR-009: Bounded cooperative view fleet

Independent embedding applications may opt into a native owner and fair
polling interface instead of manually coordinating every view. Existing
linear Session APIs remain available and unchanged. A Fleet owns its
ViewIssuer and at most 16 open views; the host selects capacity 1–16.
With at most one committed input renderer and one candidate per view,
the fleet owns at most twice its capacity in renderer workers. Other
issuers or sessions outside the fleet are not counted; this is a
bounded ownership/polling facility, not a global resource or security
manager.

- `fleet_new(namespace_id, capacity)` rejects invalid capacity or zero
  namespace; the trusted application still supplies a unique namespace.
- `fleet_open(mut fleet, renderer)` creates an empty view and returns its
  immutable identity. Capacity exhaustion refuses opening before issuance
  or spawning. A closed slot can be reused, but the issuer allocates a
  fresh serial (old tokens cannot address it).
- `fleet_begin_load`, `fleet_begin_dispatch`, `fleet_cancel_load`,
  `fleet_cancel_dispatch`, `fleet_state` route by ViewIdentity. Unknown
  identity is NoDocument, false or None as appropriate. A token
  for another view is still WrongView. The existing trusted-local
  content, bounds, correlation, deadlines and failure policies apply.
- `fleet_poll(mut fleet, budget_ns)` scans at most capacity slots from
  a rotating cursor and advances at most one pending operation on one
  view. If both its input and candidate are pending, alternate them on
  successive visits; a lone operation always gets its turn. Empty/idle
  slots consume neither pipe I/O nor the caller's time budget.
  Each actual tick uses the existing maximum 10 ms pipe wait, with
  zero-budget semantics retained. CPU processing, spawn, cancellation and
  OS scheduling are not hard real-time bounded. A stalled first view
  therefore cannot monopolize polling of a healthy neighbor.
- Results are Idle, Pending(view, work), Load(view, outcome), or
  Input(view, outcome); terminal outcomes appear exactly once and
  frames bear the same view identity. Superseded-input completion
  semantics of ADR-008 remain unchanged, including no stale pixels.
- `fleet_close_view(mut fleet, view)` consumes its individual view
  and reaps any worker(s); unknown identity returns false.
  `fleet_close(move fleet)` consumes every remaining view and the issuer.
  An embedding host must invoke consuming close on all structured exits.

No new dependencies, filesystem/network/JavaScript access, threads,
callback queues, timers, OS privileges, or wire protocol changes. The
fleet makes scheduling order explicit; application/UI code determines
when to tick and the number of fleets. Sandbox embedding remains a
trusted-local Linux laboratory, not general browser security.
