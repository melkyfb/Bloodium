# ADR-013: Token-guarded document lifecycle

A host may queue an asynchronous agent or user action targeting a
particular document. Existing input dispatch validates its frame
token, but trusted load and resume calls address a view only. A
delayed request can otherwise target the correct logical view after
its committed frame has changed. Add optional guarded starts to the
existing bounded Fleet interface:

* `fleet_begin_replace_if_current(mut fleet, view, expected, html, limit)`
  requires a Ready non-suspended view and its exact current validated
  frame token (view identity, generation and sequence).
* `fleet_begin_resume_if_parked(mut fleet, view, expected, html, limit)`
  requires an Empty suspended view and its exact historical committed
  token from the suspension record.

Both return the existing LoadAdmission. WrongView denotes an expected
token referring to another logical view; NoDocument denotes an unknown,
closed or incompatible lifecycle view; StaleFrame denotes a different
committed generation or sequence. InvalidInput denotes a pending load,
input or superseded completion, so the guarded operation requires a
quiescent view at admission. The existing InvalidBudget and BudgetFull
remain distinct. Guard checks precede budget admission; once they pass,
the existing load/resume validation applies.

Guard rejection is metadata-only and occurs before generation allocation,
child spawn, I/O or cursor mutation. A verified replacement candidate
may still fail or be cancelled; its attempted generation is consumed
normally, but the old frame remains valid. A resume candidate publishes
only its final restored frame. The exact admission check is atomic
within the exclusive linear Fleet owner. It is not a persistent
reservation, authentication, a guarantee that a child is alive or
an assertion that future operations cannot supersede the frame.
A cancelled/failed attempt may be retried against its still-current
token. Hosts still explicitly own all other operations and must handle
the completion corresponding to the submitted action.

No network, URL, remote code, credential or permission behavior is
added. The unguarded APIs remain available for controlled first loads,
manual recovery and callers opting out of these guard checks.
Verification uses native two-view CLI with renderer PID instrumentation,
old same-view sequences and generations, cross-view tokens, dirty
lifecycle stages, parked restoration and budgets. Denied starts must
not mutate snapshots or consume an attempted epoch; accepted cancelled
starts must consume an epoch and reap the child; peer frames remain
usable and all owned children are reaped on close.
