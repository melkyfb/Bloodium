# ADR-014: Observation-guarded suspension and close

An asynchronous host or agent may decide to park a hidden view or
close an unused tab from a metadata inventory. The decision may be
stale by the time the exclusive Fleet owner acts. Existing forceful
lifecycle operations remain available for explicit recovery and final
shutdown; add optional compare-and-dispose APIs for ordinary delayed
cleanup:

* `fleet_suspend_if_observed(mut fleet, view, expected:ViewSnapshot)`
  validates an exact snapshot of a quiescent Ready, non-suspended
  view with a current committed frame and returns
  `GuardedSuspend.Suspended{saved:SuspendedView}` on success.
* `fleet_close_if_observed(mut fleet, view, expected:ViewSnapshot)`
  validates an exact quiescent current, parked, lost or never-loaded
  view and returns `GuardedClose.Closed` on success.

Both return a typed `DisposalRejection` on refusal: WrongView
(expected identity differs from the named view), UnknownView
(view absent/closed), Changed (current snapshot differs), Busy
(any candidate, restoration, input or superseded completion is
pending), or NotCurrent (suspend requires a validated current frame).
Checks occur in that order; close has no current-frame requirement.
A rejection does not poll, spawn, cancel, retire, mutate, allocate
a generation or advance the round-robin cursor. Success invokes the
existing consuming close or explicit suspend for the one named
view. No peer is affected. A previously current token does not
authorize closing a parked view, because its lifecycle snapshot is
different even when the historical token matches.

The equality check refers to observable metadata only: it is not
authentication, a process-liveness check or a monotonic revision
stamp for attempts that leave the same quiescent snapshot after
failure or cancellation. It is atomic for the current exclusive Fleet
owner, not a reservation against future operations. The host can
take a fresh snapshot after a refusal, decide to proceed, or use
the unconditional API when deliberately cancelling pending work.

No worker resources, source, pixels or native handles are encoded
in the comparison, and no new grants or dependencies are introduced.
Native two-view fixture verifies wrong identity, stale frames and
lifecycle phase, pending input/candidate rejection, cancelled attempt
returning to its original observation, parked/resumed rejection,
isolated successful retirement, lost/empty cleanup, closed/reopened
identity mismatch, exact pixels and child PID reaping.
