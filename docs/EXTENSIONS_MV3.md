# Chrome Extensions compatibility (Manifest V3)

## Decision and current evidence

Chrome extension compatibility is an explicit Bloodium product requirement.
Implement the extension platform in Blood, within the HematoBrowser monorepo;
do not embed Chromium, use Chrome as a hidden runtime, or claim Chrome Web
Store compatibility before verification. Browser design work is deferred.

The initial milestones are a strict Manifest V3 inspector, an in-memory broker registry and a **synthetic**,
sandboxed one-shot content-script realm experiment. None of these tools performs a real installation,
unpacks archives, launches an existing extension, reads a browser profile, grants real
permissions, or changes the GUI. A separate synthetic realm now exposes only
`chrome.runtime.getManifest()` and explicitly granted, callback-based
`chrome.storage.local.get/set/remove/clear` subsets. A trusted test-profile manager
can persist synthetic bundles and settings. The inspector's runtime_enabled
field is always false.
The grant-origin argument is only a simulated exact-origin approval for tests,
not stored consent. Do not run third-party extension content with these tools.

### Implementation

- `extensions/manifest`: pure JSON parsing, version/name, mandatory and optional
  API/host permission declarations, static content scripts, exclude patterns,
  worker and popup path metadata. JSON ≤64 KiB, depth ≤16, ≤128 members/elements,
  rejects duplicate decoded keys and unpaired surrogates. Unsupported fields
  are reported and prevent even an injection preview.
- `extensions/manifest/patterns.blood`: strict http/https scheme, exact/wildcard
  host and subdomain match with label boundaries, literal path/query and *
  wildcard, exclude_matches; host-permission path is ignored by host-only
  matching, unlike content-script paths. <all_urls> is interpreted only as the
  supported HTTP(S) preview subset. File, data, about, internal and opaque origins
  are not admitted. Ports in manifest patterns are unsupported; real approval is
  simulated against the exact canonical origin including non-default port.
- Extension-relative source paths use a conservative ASCII subset with no
  absolute path, traversal, ambiguous separators, URL scheme, percent escape,
  query/fragment, trailing dot, or Windows reserved basename. This checks
  declared paths only, not actual archives, symlinks, links or file integrity.
- `app.extension_inspect`: inspect a manifest or simulate script selection for
  an explicitly supplied URL/origin. Runs with renderer seccomp, resource
  ceilings, no file/network capabilities after input. No execution.
- `extensions/content_lab`: one-shot separate JS global scope/native object
  table, receives only a DOM snapshot, applies successful mutations atomically.
  Requires matching declared static script and simulated exact-origin grant,
  explicitly supplied matching source paths, no API permissions, worker/popup,
  CSS, unsupported fields or flags. Maximum 16 KiB source. On failure no DOM
  changes are committed. The extension realm is discarded; persistent listeners
  and asynchronous events are not implemented. Not equivalent to fully live
  Chrome isolated worlds.
- `app.extension_lab`: trusted synthetic JSON fixture, separate process with
  mandatory seccomp before input, not connected to desktop browsing.
  The actual test asserts isolated page/extension globals, DOM visibility,
  denied grant and rollback when the script fails.

## Registry and storage milestone

`extensions/registry` models the trusted broker's installation state. It accepts
only explicitly supplied immutable text bundles (no file or directory access);
checks manifest, declared JS/CSS/background/popup resources, total size, number
of files, case-insensitive duplicate paths and file/directory conflicts before
creating an installation identity. Distinct same-name bundles get different
local monotonic serials. A registry is identified by a trusted unique profile
and instance pair; the caller must not reuse an instance ID. These are local,
opaque language types, not CRX-derived IDs or cryptographic bearer tokens;
never accept them from an untrusted renderer. No real CRX verification or
package extraction.

- Deny-by-default API access; the current broker model supports explicit grant
  and revoke of a declared `storage` permission only (required and optional).
  Other APIs remain unsupported and cannot be granted.
- Exact canonical HTTP(S) origin grants must fall inside a declared host or
  static content-script match. Grants never broaden script path/exclusion
  matching.
- Principals and content tickets bind installation, registry instance and grant
  revision. Tickets also bind trusted tab, document epoch and URL. Revalidate
  before retrieving immutable package files; grant changes, disable,
  uninstall or document navigation invalidate stale handles.
- In-memory per-installation storage validates/canonicalizes strict JSON, rejects
  duplicate keys, caps JSON depth and object size, applies an atomic candidate
  transaction, and limits bytes (UTF-8 key + JSON value) to 64 KiB and key count
  to 128. Batch writes are bounded, quota is checked on the final candidate,
  and failure cannot partially commit. Revoking storage permission denies
  further access without silently deleting values; uninstall deletes that
  installation's data. A separate trusted profile snapshot laboratory persists this backend; no
  production Chrome storage.local binding yet. A transactional callback laboratory
  is described below. The lab quota is deliberately smaller than Chrome's.
- `extensions/content_lab.run_ticket_once` verifies a broker-issued document
  ticket and runs only the registered JS files in its synthetic isolated realm,
  preserving rollback. CSS, worker lifecycle, long-lived listeners and Chrome
  API bindings are absent from that original path.
- `app.extension_registry_lab` exercises the model in a real seccomp child;
  two same-name synthetic extensions with the same storage key see only
  their own values, the registered content script changes the DOM, and
  revocation prevents reuse of its ticket or storage principal.

## Roadmap and acceptance gates

| Phase | Deliverable | Release gate |
| --- | --- | --- |
| E0 (implemented laboratory) | Manifest inspection, match patterns, safe path metadata, synthetic isolated realm | malformed/duplicate manifest, URL/permission negative tests, separate realm with atomic DOM mutation |
| E1 (partial, in-memory bundle registry implemented) | Trusted package/install manager: unpacked directory then signed CRX3, stable public-key ID, verified package/signature, version/updates, atomic install/revoke, per-profile storage | archive traversal/symlink/zip bomb/duplicate path/unsigned tampering rejected; no remote code execution |
| E2 (partial, broker model and synthetic ticket implemented) | Extension principal + user-mediated exact-origin/host/API grants, optional permission request/revoke, browser-owned document epochs; persistent isolated content worlds sharing DOM through checked handles | page cannot obtain extension globals/authority, one extension cannot access another, navigation/revocation invalidates old messages, no privileged context from page input |
| E3 | MV3 background service worker life cycle, runtime messaging/events, extension origin and resource loader, isolated storage | wake/suspend/error/restart; typed sender/origin attribution, no external message unless authorized, quotas and API capability checks |
| E4 (partial, storage backend, snapshot and transactional native API lab) | chrome.storage.local/session, runtime, tabs/activeTab, scripting, action/popup, options, alarms, contextMenus | per-extension/private profiles, UI/gesture-required operations, explicit allowlist, permission tests and compatibility fixtures |
| E5 | declarativeNetRequest, webRequest subset, webNavigation, downloads, notifications, cookies, sessions/windows and identity at individually reviewed security gates | safe rule engine, approved per-site scopes, browser-mediated credentials and sensitive APIs, no arbitrary proxying |
| E6 | Broader ECMAScript/WebAssembly, Web APIs, verified CRX3 update/store integration evaluation | representative real MV3 extensions tested under isolated profile, independent security review, check store terms/availability; no claim of universal compatibility |

Prioritize a simple MV3 content script, then storage + messaging, then popup and
declarativeNetRequest after the browser's actual network/security architecture.
A password manager, identity or cookies extension must wait until credential
isolation and extension principal tests pass. The existing browser gates for
TLS/PKI, real navigation, standards and sandbox review remain prerequisites.
No arbitrary user extension is installed by this commit.

## Trusted profile persistence laboratory

The broker codec writes canonical, versioned JSON with the profile number,
previous broker instance, monotonic next serial, exact synthetic bundle and
per-installation setting records. A fresh instance with the same profile
reconstructs the registry only after checking every package, resource, serial,
JSON value, quota and record. Duplicate/unknown fields, unsupported schema,
wrong profiles and immediate instance reuse fail closed. No API or site grant,
revision, principal or content ticket is persisted; disabled state is retained.
The caller must allocate fresh instance IDs on every restart, and explicitly
reapprove grants before any recovered settings become accessible. Uninstall
removes the saved package and settings on the next successful snapshot.

`extensions/profile` is a separate filesystem-capable, trusted broker module.
It reads regular files with a bounded 8 MiB envelope and refuses a final path
symlink; writes a mode-0600 sibling staging file using `std.sys.AtomicFile`,
flushes it and atomically replaces the snapshot, then syncs the parent directory.
A post-rename sync error is distinguishable from failure before publication.
This requires a single writer and a private, broker-owned directory with a
fixed path; parent-directory symlinks, cross-process locking, real profile ID
allocation, rollback protection, authenticated/encrypted storage and crash
fault injection are not implemented. Canonical JSON is validation, not
cryptographic integrity. Do not read a browser's existing profile or use this
laboratory with untrusted packages, credentials or third-party extension data.

The separate `app.extension_profile_lab` is operator-only and does not run
extension scripts. Its native integration test launches independent processes
against a temporary directory, verifies private file permissions, two same-name
bundles, revoked/default grants, foreign/missing profiles, malformed/oversized
files, final symlinks, invalid schema/serial/settings and durable uninstall.
The renderer/extension execution sandboxes do not receive a filesystem grant.

## Native Chrome API laboratory (read and transactional writes)

`extensions.registry.ticket_api_context` rechecks the current installation,
grant revision, tab, epoch, URL and content rule. It copies only that package's
validated manifest and, if separately permitted, its bounded JSON settings.
`extensions.content_lab.run_ticket_api_once` sends those copies to a new pure
interpreter realm; ordinary web page sessions receive no `chrome` global.
The engine has no filesystem, network, registry or broker dependency.

- `chrome.runtime.getManifest()` returns a new JSON-converted object per call.
- `chrome.storage.local.get(keys, callback)` accepts string, array of strings,
  null or callback-only selection; nested arrays/objects, numbers, strings,
  booleans and null are returned as realm-owned objects. Missing keys are
  absent, not taken from another installation. Storage is not exposed without
  an explicit grant. There is no default-object overload or Promise support.
- Callbacks are queued FIFO and drained after the classic scripts finish,
  including callbacks queued by callbacks. A cumulative 128 API-call limit
  bounds the synthetic task. This is not Chrome's actual event loop. Unsupported
  methods and invalid argument shapes fail the entire task, not a modeled
  `runtime.lastError`; DOM changes commit only after successful completion.
- The original read-only preview still rejects writes. In the separate
  transactional task, `set(object, callback)`, `remove(string/array, callback)`
  and `clear(callback)` update a private storage candidate; later reads see
  candidate values. The callback receives no arguments. The interpreter now
  parses bounded basic object literals, with string/identifier keys but no
  prototype semantics or computed keys. Writes serialize plain JSON only,
  rejecting cycles/depth beyond 16, unsupported/native/function/undefined
  values, non-finite numbers, invalid keys, and quota overflow (64 KiB/128 keys,
  8,192 serialization nodes per set). The trusted broker rechecks the ticket
  and storage grant and validates/canonicalizes the proposed complete store
  before swapping it. DOM and in-memory store roll back on script/callback or
  broker validation failure. Saving a durable profile snapshot is a separate
  trusted operation; this lab does not simulate crashes or transactional disk
  I/O during JS callbacks. This is deliberately not Chrome asynchronous write
  acknowledgement semantics.
- No events, real messaging, runtime ID, background
  workers, persistent realm, renderer IPC, or production browser integration.
  The production design must avoid transferring settings to unauthorized
  processes and recheck permission on every broker operation. This synchronous
  trusted lab does not model revocation during a running task.

Real Linux seccomp integration tests verify separate same-name extensions,
callbacks after script execution, absence of API/extension globals in the page,
revoked storage rejection and unsupported-method DOM rollback. Unit tests also
verify nested values and the callback budget. The native tests also verify write/remove/clear, snapshot recovery, another
installation's unchanged data and rollback on failed callbacks. The full
runtime remains disabled.

## Broker-owned runtime messaging laboratory

The in-memory registry now models the delivery boundary required for
`chrome.runtime.sendMessage` / `runtime.onMessage`. It does not expose
either JavaScript method yet, execute a background worker, or simulate
responses. A trusted broker can enqueue a canonical JSON message only with a
current content-script ticket, an active grant and a declared background
worker. No target installation ID is accepted: the same installation is the
only possible receiver. The broker binds tab, navigation epoch and URL
separately from the untrusted payload, which cannot impersonate its sender.

- 16 queued messages per installation; at most 4 KiB canonical JSON and
  4 KiB sender URL per message. JSON rejects duplicate keys, malformed
  Unicode/JSON, surplus container depth and oversized data.
- Delivery consumes the oldest surviving message once. The caller supplies
  the complete trusted current-document inventory (up to 64 distinct tab
  IDs). Closed or navigated documents are discarded before delivery.
  Duplicate tab IDs and invalid inventories are rejected without consuming.
- Current receiving principal required. Any permission revision or disable
  clears that installation's pending messages. Uninstall discards the queue;
  profile snapshots serialize no messages or receiving authority.
- The current receiver is a trusted in-process fixture, not an authenticated
  production worker endpoint. A real worker lifecycle, browser-owned tab
  inventory, interprocess routing, asynchronous replies, event registration,
  transport timeouts and renderer integration remain future work.
- External extension IDs, externally connectable web pages and cross-profile
  routing are not implemented. No background script is executed by this lab.

The real seccomp lab checks same-name installation isolation, ordering,
sender spoof resistance, stale navigation, revision changes, quota and
snapshot recovery. Reference: [Chrome message passing](https://developer.chrome.com/docs/extensions/develop/concepts/messaging).

## One-message classic background worker laboratory

The authorized broker can now resolve the declared, immutable worker script
from the same installation, consume one current queued message, and invoke
a new interpreter realm with no page DOM or window. The selected manifest
is available via `chrome.runtime.getManifest()`; no storage capability is
given to the worker yet. `chrome.runtime.onMessage.addListener(fn)` accepts
one synchronous registration during script evaluation. The broker dispatches
the decoded payload, independently assigned sender URL and tab ID, and a
native `sendResponse(value)` callback. Only one bounded, JSON-serializable
response can be proposed. The broker revalidates the installation's authority
and canonicalizes the response before returning it to its trusted caller.
No response differs from an explicit JSON null response.

Each dispatch builds a fresh realm and consumes the message at most once,
including failure. Invalid registration, script exceptions, cyclic or large
responses, duplicate replies and returning true for deferred response all
reject the event without returning a partial response. Worker timers,
microtasks, window events, and UI alerts fail closed rather than being
simulated synchronously. The sender is the broker's current tab inventory,
not the untrusted JSON payload. Stale navigation and revoked principals
prevent dispatch. The tests check another same-name installation never
receives the event and global state is not reused.

This is a classic-script, synchronous, one-event laboratory inside the
seccomp-filtered executable, not a persistent background service worker or a
separate worker process. Native `chrome.runtime.sendMessage` on the content
side, asynchronous response routing, worker storage and event registration
beyond one listener, worker lifetimes, live browser/renderer IPC, and real
installation remain unimplemented.

## End-to-end callback messaging laboratory

The trusted synthetic content-task entry point now supports
`chrome.runtime.sendMessage(message, callback)` for the same extension.
No recipient ID is accepted. The isolated content VM serializes a bounded
JSON request and stores its callback in a private outbox (at most 16 messages
per task, 4 KiB per payload). The engine exposes only the next request's
session-local monotonically increasing ID and JSON to the trusted embedder.
It rejects unexpected, duplicate and oversized replies and never executes
a callback before initial script completion.

For each request the broker revalidates the ticket, the declared worker and
the current document. This synchronous laboratory admits a round trip only
when that installation's mailbox is empty, so it cannot accidentally
consume an unrelated pending message. It dispatches to the already
implemented classic worker and validates the response again before invoking
the content callback. A callback can submit another request or perform
permitted content storage operations. No response invokes the callback
with no arguments; explicit JSON null remains null. Existing storage
callbacks are drained after initial scripts and after each reply.

Only after all requests and callbacks succeed does the broker commit the
content DOM and optional storage candidate. Malformed messages, unsupported
overloads (including external extension IDs), failed workers, stale
tickets, failed callbacks and quota errors leave the original DOM and
storage unchanged. A pre-existing broker message is preserved. The worker
has no persistent state or storage, so a completed dispatch has no
persistent worker side effect to roll back. Each event is still consumed
at most once.

The seccomp test invokes two same-name installations with different worker
scripts, nested requests, correct sender IDs, callback order, storage
isolation, worker failure and unrelated pending message preservation.
For example a synthetic content script can use
`chrome.runtime.sendMessage({value:"hello"},function(reply){...});`, and
the paired classic worker can register
`chrome.runtime.onMessage.addListener(function(message,sender,reply){reply(message);});`.

This is a synchronous trusted laboratory, not a general asynchronous Chrome
event loop or a production browser extension runtime. Real concurrent
correlated queues, background worker suspension/restart, Promise and
`runtime.lastError` semantics, external messaging, live renderer IPC and
real extension install remain unimplemented. Ordinary page sessions do not
receive Chrome objects; legacy read-only/content-transaction previews
cannot send messages.

## Bounded classic worker lifecycle

The trusted broker can open an opaque worker lifecycle for one installation
and permission revision. The immutable worker is initialized once per handle;
its globals and listener persist for at most 16 delivered events. VM step and
API call budgets remain cumulative. Explicit close, failed event, quota
exhaustion, or detected authorization revocation disposes of the realm.
A closed handle rejects further delivery without consuming pending messages.
The broker can open a new handle only with a currently authorized principal;
its script starts from scratch. State is neither serialized nor shared with
another installation. Permission changes invalidate old handles at dispatch;
this is not a background timer or asynchronous revocation scheduler.

Each event receives a unique opaque response closure. A closure retained from
an earlier event cannot respond to the current event; an erroneous invocation
fails the event, discards any candidate response and closes the realm. The
current response is cleared before dispatch, so absent response and explicit
JSON null are distinct even after a prior reply. Replies are validated again
at the broker. The existing single-event helper deliberately remains fresh.

Within a synchronous content-message transaction, nested sendMessage calls
now reuse this lifecycle. The lifecycle is disposed when the transaction
returns, including rollback. No worker-side durable mutation or cross-
transaction cache is supplied. The seccomp laboratory exercises retained
globals, bounded restart, stale response closure rejection and revocation;
separate worker processes, idle timers, asynchronous events, storage access,
concurrent correlation and real browser-managed extension installation remain
future work.

## Correlated asynchronous-routing foundation

A separate broker-owned queue models multiple outstanding requests, with
opaque monotonically allocated request handles scoped to the installation,
profile instance and permission revision. The original content ticket binds
each request to its tab, navigation epoch and URL. At most 16 entries per
installation across queued, dispatched and completed states, 4 KiB canonical
JSON per payload or reply. A request is dispatched once; completions may arrive
out of order but cannot cross installations or documents. A successful poll
consumes a single response; pending, rejected, absent and JSON null are distinct.

The broker supplies its complete validated live-document inventory at
dispatch, completion and reply collection. Stale entries in all phases are
discarded, permission revisions clear the queue, and explicit cancellation
invalidates late completion. No requests or IDs survive profile recovery.
An explicit cancellation is the foundation for later deadline handling;
there is no clock-driven timeout yet.

The trusted single-owner pump connects the queue to the existing bounded
classic worker lifecycle. The native seccomp laboratory runs two independent
content realms with actual sendMessage callbacks, submits both requests,
pumps the worker, and collects replies in reverse order. The earlier
transactional synchronous bridge remains available and unchanged. This
milestone provides correlation for overlapping requests, not parallel or
interruptible execution, a production service-worker scheduler, live IPC or
automatic renderer-session lifetime management.

## Resumable content transactions

The trusted embedder starts a private content VM from an authorized document,
including its original storage snapshot and a caller-managed nonzero page
revision. A content task owns the opaque request handle and corresponding
VM callback ID; the embedder never supplies a response or callback ID to it.
Each advance operation either queues one request, waits, resumes the exact
correlated callback (possibly creating a subsequent request), or reports
ready/failure. The same worker can service multiple documents before either
commits. Cancellation removes the pending broker request and disposes of the
private task, and a failed or stale event leaves the shared state untouched.

The commit accepts the actual trusted tab/epoch/URL, page revision, original
serialized DOM and canonical storage snapshot; mismatches reject the entire
candidate. The single-owner broker must increment revision on every page
mutation and serialize commit with other browser/registry mutation. This is
optimistic conflict detection, not a distributed transaction or live browser
integration. There is no automatic retry, persistence, thread, or timeout.
The seccomp test proves that two simultaneous tasks can resume and that the
second storage commit cannot overwrite the first, even with distinct pages.

## Reproduce

```sh
blood build --offline --release app.extension_inspect.main -o build/hemato-extension-inspect
blood build --offline --release app.extension_lab.main -o build/hemato-extension-lab
blood build --offline --release app.extension_registry_lab.main -o build/hemato-extension-registry-lab
blood build --offline --release app.extension_profile_lab.main -o build/hemato-extension-profile-lab
build/hemato-extension-inspect --inspect < examples/extensions/hello/manifest.json
build/hemato-extension-inspect --preview-url https://example.com/demo --grant-origin https://example.com < examples/extensions/hello/manifest.json
build/hemato-extension-lab < examples/extensions/hello/realm-fixture.json
printf "demo\n" | build/hemato-extension-registry-lab
INSPECTOR="$PWD/build/hemato-extension-inspect" python3 tests/extensions_integration.py
EXTENSION_LAB="$PWD/build/hemato-extension-lab" python3 tests/extension_realm_integration.py
REGISTRY_LAB="$PWD/build/hemato-extension-registry-lab" python3 tests/extension_registry_integration.py
PROFILE_LAB="$PWD/build/hemato-extension-profile-lab" python3 tests/extension_profile_integration.py
```

The fixture URL is only a string used to test the policy; no request is made to
example.com or other sites.

## Follow-up verification before real extension installation

A disposable test profile with two trusted unpacked MV3 fixtures must prove
that each sees only its own value for the same storage key, that revoking one
site grant removes its injection authority without deleting its setting, and
that a normal restart preserves the authorized extension's own settings while a
fresh profile does not see them. The disposable snapshot laboratory now verifies recovery and uninstall across
separate processes, denies a different profile and rejects final-component symlinks.
Production profile identity, protected storage and grant reconstruction remain pending. Compare only the
claimed API subset with a fresh Chrome test profile; do not use user
credentials or third-party extensions for this milestone.

## Primary reference specifications

- [Manifest file format](https://developer.chrome.com/docs/extensions/reference/manifest)
- [Declare permissions](https://developer.chrome.com/docs/extensions/develop/concepts/declare-permissions)
- [Match patterns](https://developer.chrome.com/docs/extensions/develop/concepts/match-patterns)
- [Manifest content scripts](https://developer.chrome.com/docs/extensions/reference/manifest/content-scripts)
- [Content scripts and isolated worlds](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)
- [Storage API](https://developer.chrome.com/docs/extensions/reference/api/storage)
- [Permissions API](https://developer.chrome.com/docs/extensions/reference/api/permissions)
- [MV3 API migration](https://developer.chrome.com/docs/extensions/develop/migrate/manifest)

These references inform interoperable behavior, not copying Chromium source.
