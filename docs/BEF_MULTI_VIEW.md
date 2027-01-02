# ADR-005: BEF session identity and independent views

**Accepted 2027-01-01.** Extend the trusted-local embedding facade without adding
capabilities, networking, scripts, credentials, or changes to the renderer wire
protocol. Browser tabs can own independent renderer sessions.

A `FrameToken` now includes a view identity in addition to generation and
sequence. An application owns a linear `ViewIssuer`: it supplies one nonzero
namespace unique among its issuers, and the issuer allocates never-reused
nonzero 32-bit serials. Namespace uniqueness across issuer instances remains
the trusted application's responsibility; namespaces must not be reused while
old tokens may exist. This is deterministic input correlation, not a cryptographic
identity, a security credential or a permission boundary. This first API makes
the allocation boundary explicit rather than needing a process-global counter
or additional OS entropy capability. An exhausted issuer refuses new views
without wrapping. Neither close nor failed load returns a serial to the issuer.
The issuer may be consumed once no more views need to be issued; its existing sessions remain independently owned.
The host controls the maximum number of simultaneous live views and their
resources; this does not introduce a global process scheduler.

The linear session remains the sole owner of its transport. The same generation
and sequence in two views therefore cannot authorize an input in the wrong
view. Dispatch validates identity before consulting state or attempting any
IPC and returns WrongView. Generations remain per-view and a replacement does
not change view identity. A malformed candidate or live reply affects only
its session. Closing one view consumes and reaps only that view's child;
another view continues to receive independent, validated frames.

The pre-alpha public API intentionally changes session creation to
`open(mut issuer, renderer) -> Option<Session>`; existing broker and engine APIs,
workspace members, capability grants and external dependency lock are unchanged.
The Linux native example preserves its one-view CLI and additionally exposes
`--trusted-local-pair` for an independent two-view regression. The consumer
uses fixed synthetic fixtures, not public websites. Tests assert distinct pixels,
lineage, rejected cross-view commands, rollback/recovery and worker exit.

## Migration from v1

Replace direct `open(renderer)` with:

```blood
let .Some(issuer)=bloodium.embed.new_issuer(1u32) else {return 2u8}
let .Some(session)=bloodium.embed.open(mut issuer,renderer) else {
    bloodium.embed.close_issuer(move issuer)
    return 2u8
}
// Keep issuer alive for the lifetime of tab creation; do not reset it.
// Supply the last validated Frame.token to dispatch as before.
bloodium.embed.close(move session)
bloodium.embed.close_issuer(move issuer)
```

Use a unique nonzero namespace for each issuer. If the host constructs an
empty/stale token to test rejection, initialize its `view` from
`bloodium.embed.view_identity(session)` or the previous validated frame;
the `FrameToken` struct now has `view:ViewIdentity`. Exhaustive rejection
matches must add the `WrongView` arm. Existing successful frame consumers
need no change to renderer bytes or frame geometry. The previous single-view
example's stdout format remains unchanged; pair mode additionally prints
namespace and serial fields before generation and sequence.
