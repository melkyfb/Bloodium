# ADR-012: Explicit worker-budget admission

The fleet has a logical capacity of up to 16 views, each owning up to
two renderer handles while replacing a committed document. A host
may need fewer concurrent workers than its logical tab count. It
should choose which views to park rather than silently evicting another
view or tearing down a validated frame.

Add optional `fleet_begin_load_with_budget(mut fleet, view, html, limit)`
and `fleet_begin_resume_with_budget(mut fleet, view, html, limit)`. Both
return `LoadAdmission`: InvalidBudget for limits above twice the
fleet's logical capacity, Result containing the existing BeginLoad
result for a foreign/closed view or ordinary start, and BudgetFull
containing the owned and requested limit when another handle cannot
fit. Zero is a valid deny-all limit. After limit validity, identity is checked before
budget; the budget is checked before calling the existing load logic.
With room available, existing input and lifecycle validation still
applies. No generation is consumed on budget rejection.

The admission check counts every owned renderer handle, including
the live, in-flight input, candidate and resume restoration handles.
A new load/resume needs one additional handle until its worker is
published or reaped. Existing input operations transfer ownership,
not spawn another worker. A budget denial leaves the view, tokens,
pending operations, cursor and existing children untouched. The host
may explicitly cancel, suspend or close a view and retry. No queue,
automatic eviction, automatic reload or callback is introduced.

This is a per-call admission budget, not a persistent fleet policy:
all resource-starting calls must use these APIs with the chosen limit
if a host wants to enforce that ceiling. Existing APIs remain
unchanged. A lower budget does not forcibly terminate existing handles.
The check is performed with the exclusive linear Fleet owner before
starting the candidate; it is not a global PID count, memory ceiling,
OS resource limit or a production sandbox guarantee.

Native verification: exercise limits zero, invalid high, exact
capacity, admission while an input is in flight, candidate cancel,
park/resume, denied replacement preserves validated frame, denied
resume preserves historical geometry, monotonic generation, independent
peer pixels and no unexpected child processes. Test the public CLI
consumer with real renderer children and instrumented trusted fixture
wrappers; assert all child PIDs are reaped when the fleet closes.
