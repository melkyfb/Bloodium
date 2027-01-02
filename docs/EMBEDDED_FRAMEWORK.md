# ADR-004: Bloodium Embedded Framework (BEF)

**Accepted 2027-01-01.** A native Blood embedding facade for independent
applications, inspired by CEF and Chromium's Content API, not a CEF ABI,
Chromium port, or claim of binary compatibility.

## Boundary and alternatives

The pure `bloodium` document/layout/raster package remains unchanged.
Direct access to that package would require each host to implement process
ownership, IPC validation and input correlation. Direct broker calls already
supply those primitives but expose wire kinds and transport-oriented state.
A small opt-in trusted `bloodium.embed` package (Process, Clock) wraps the
existing sandboxed persistent renderer. The host provides a trusted absolute
path to the separately installed renderer executable. This is a trusted
configuration input, not a page-provided filename or shell command. No
browser chrome, window-system, profile, filesystem or network capability
is added to the package. HematoBrowser does not need to adopt this facade
immediately; it may continue using the unchanged broker API.

## Bounded API

[ADR-005](BEF_MULTI_VIEW.md) supersedes the original session construction and frame identity contract.

- `new_issuer(namespace_id)`: create a linear issuer with a unique nonzero
  application-assigned namespace, or reject zero.
- `open(mut issuer, renderer)`: allocate a never-reused view serial and
  construct an opaque, uniquely owned session handle with no running child,
  returning None on exhaustion. The host must call consuming `close` on
  every created handle and `close_issuer` after its final issuance.
- `load_trusted(mut session, html)`: already-acquired trusted UTF-8 HTML,
  at most the existing 64 KiB request limit. Scripts are disabled, including
  local inline scripts. No URL loader, resource fetch, cookies, file access,
  or permissions. A new candidate child receives a fresh, monotonically
  advancing nonzero generation; only a validated initial frame commits
  the new session and reaps the old one. Candidate failure leaves the old
  session and frame token unchanged; failed attempts never reuse epochs.
- `dispatch(mut session, token, command)`: typed click (viewport pixels),
  absolute scroll offset and resize. Every action is tied to the latest
  committed view identity, generation and frame sequence. Cross-view tokens
  are rejected before state checks or IPC. Invalid local bounds, stale
  tokens, empty/lost session and message exhaustion are rejected without
  issuing IPC. The existing broker validates message correlation,
  dimensions, lengths, scroll and link policy; compact scroll reply
  reconstruction remains broker-owned. No response from a failed or
  malformed transport commits a frame. The failed child is reaped, and
  the session becomes Lost, requiring an explicit new load.
- Bounds are available as `MAX_HTML_BYTES`, `MAX_VIEWPORT_WIDTH`,
  `MAX_VIEWPORT_HEIGHT`, `MAX_SCROLL_OFFSET`, and `MAX_MESSAGES`. Frame
  tokens explicitly encode view namespace and serial. The trusted host must
  use unique nonreused issuer namespaces; correlation is not authentication.
- `Frame`: owning immutable-by-convention RGBA buffer with dimensions,
  validated scroll range, view identity, generation and sequence. Navigation responses
  are reduced to a boolean blocked-navigation notification; no automatic
  action, URL, loading, or application-specific Home/Demo authority is
  transferred. The host may keep its last good frame on failure, but
  cannot interact with a lost session.
- `state`: Empty, Ready, or Lost. `close(move session)` destroys/reaps
  the current child, consuming the linear handle. One synchronous current
  session per handle; a replacement needs at most one candidate child
  in addition to the current child for the bounded load deadline. Existing
  viewport, protocol count, deadline and sandbox limits do not change.

`app.embed_demo` is a native independent CLI consumer; it accepts a
trusted absolute renderer path and bounded HTML from stdin, demonstrates
initial load, resize, rejected stale/out-of-bounds command, scroll, click,
reload and consumption. The Linux distribution builds it separately and
tests it against the real renderer and deliberately malformed fixture
workers. Pair mode independently loads two views, rejects cross-view input,
proves that failure/closure in one leaves the peer responsive, and reaps
all children. See the [migration](BEF_MULTI_VIEW.md#migration-from-v1). Windows remains headless-only; sandboxed embedding is a Linux
laboratory feature today.

## Cooperative candidate loading

[ADR-006](BEF_PENDING_LOAD.md) adds begin/poll/cancel for a pending trusted-local
replacement while leaving the committed view usable. The host controls polling
and must consume close; existing synchronous loading and input remain available.

## Cooperative input dispatch

[ADR-007](BEF_COOPERATIVE_INPUT.md) adds begin/poll/cancel for typed input, with
complete correlated raster validation, compact-scroll reconstruction and
fail-closed cancellation. Existing synchronous APIs remain available.

## Interleaved loading and input

[ADR-008](BEF_INTERLEAVED.md) allows one independent pending input and one
replacement candidate. A validated replacement reaps the old renderer and
turns any old pending action into one stale completion; failed candidates
do not affect the old action. No new grants or wire changes.

## Bounded fair view fleet

[ADR-009](BEF_FLEET.md) adds an optional linear owner of at most 16 views,
round-robin cooperative polling across busy views and alternating candidate
and input work within each selected view. Close consumes all owned workers.

## Explicit suspension and restoration

[ADR-010](BEF_SUSPEND.md) releases a hidden view's workers while retaining
only validated viewport/scroll metadata and logical identity. The host
explicitly supplies trusted HTML; cooperative resume publishes one fresh
validated frame after restoration, with no intermediate tokens or pixels.

## Metadata-only view and fleet snapshots

[ADR-011](BEF_VIEW_SNAPSHOT.md) exposes copied validated frame metadata,
current/historical disposition, cooperative operation stages, ownership
counts and input readiness without changing polling order or accessing a
process. No source, pixels or renderer handles are exposed.

## Opt-in renderer worker budgets

[ADR-012](BEF_WORKER_BUDGET.md) adds explicit per-call admission budgets
for new load and resume workers. The host retains exclusive lifecycle
control and selects which views to park; a denied start leaves existing
validated frames and generations unchanged.

## Token-guarded document lifecycle

[ADR-013](BEF_GUARDED_LOAD.md) adds optional compare-and-start operations
for replacing a quiescent current frame or resuming a specifically
parked historical frame. A delayed call targeting a stale or wrong
view cannot allocate a generation or spawn a worker; ordinary budget
admission and trusted-local policy remain unchanged.

## Observation-guarded view disposal

[ADR-014](BEF_GUARDED_DISPOSAL.md) adds compare-and-suspend and
compare-and-close using exact immutable snapshots of quiescent views.
A stale or busy observation is refused without changing any worker
or scheduler state. The scope is observation consistency, not
authentication or liveness.

## Typed local navigation notices

[ADR-015](BEF_NAVIGATION_NOTICE.md) exposes a bounded one-slot notice
for the exact validated click frame. Hosts may peek or take a typed
Home, Demo or Blocked indication; no arbitrary URL, execution grant
or navigation is exposed. Frame identity and existing flags remain
unchanged.

## Non-goals and follow-up

The first facade is pre-alpha and does not authorize hostile browsing.
No stable ABI, CEF symbol compatibility, production security or full
Chromium web-platform support is asserted. A future replaceable native
Content-style interface will need validated asynchronous lifecycle events,
embedded visible/headless surfaces, network/navigation policy, profiles,
storage, download and permission consent, and platform-specific process
isolation. No third-party renderer or executable code is linked into the
pure engine. Agent/credential handoff belongs to trusted product policy,
not this facade.

## Architectural references

- [Chromium Content module and layering](https://chromium.googlesource.com/chromium/src/+/main/content/)
- [Chromium Content public API boundary](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/content/public)
- [CEF embedding architecture](https://github.com/chromiumembedded/cef/blob/master/docs/architecture.md)

These references motivate separation of the engine from host application
policy and presentation. No Chromium or CEF source, API implementation,
or binary is copied or linked.

## Embedding from Blood

Add `core/embed` to the embedding workspace and grant the facade only
Process and Clock capabilities:

```blood
Dep { name: "bloodium.embed", caps: [.Process, .Clock] }
```

The [native example consumer](../app/embed_demo/main.blood) is the
compiled reference for calling the API. The host should perform an
explicit trusted-local load, copy or retain the returned `Frame` for
presentation, then pass its token to the next user input. Handle
`Rejected` without changing the current display; a `LoadFailed` during
replacement also retains the prior document. On `RendererLost`,
discard the input token and explicitly reload. Ensure `close(move
session)` runs on structured exits, including output or presentation
failure. No host should dispatch events from scripts or untrusted
renderer-provided filenames.
