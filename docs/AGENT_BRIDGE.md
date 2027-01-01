# Hemato Agent Bridge — native browser automation and human handoff

**ADR-002 — accepted direction, implementation pending** (2027-01-01)

## 1. Decision

HematoBrowser will expose a first-party Model Context Protocol (MCP) server
implemented in Blood. The browser is the MCP server and a compatible agent
host is the MCP client; no browser extension, injected third-party agent,
Chromium dependency, or external automation framework is necessary.
Milo is one potential client, not a required or privileged client.
Other hosts may connect if their MCP implementation and deployment support
the selected transport and permissions. No existing commercial client
integration is implied or automatic.

Both the user and the agent may select interactive or headless operation.
The user defines the permitted modes, isolated profile and origin scope;
the agent can choose within those rules. A session can be presented
visually without copying credentials to the agent, and returned to the
background after human interaction. The default is headless/background
for routine agent work, subject to policy and actual platform capabilities.

This is an architectural requirement, not an implemented feature or an
exception to the laboratory restrictions of Bloodium. Do not delay
the core browser rendering and isolation milestones for extension work.

## 2. Boundaries and topology

```text
Milo / MCP-capable host / local developer agent
                 |
      MCP JSON-RPC (stdio or Streamable HTTP)
                 |
      Hemato Agent Bridge (trusted broker adapter)
                 |
    authentication + grants + policy + audit
                 |
       browser session / presentation manager
         |                         |
    headless surface          native GUI surface
         |                         |
         +---- same session broker-+
                  |
       document epoch / typed BLS IPC
                  |
       isolated Bloodium renderer(s)
                  |
      separately governed resource acquisition
```

Keep network/MCP protocol, identity, persistent profile and window
management outside the portable Bloodium package. The renderer must not
receive an MCP bearer token, filesystem grants, socket descriptors, or
a raw external command. Existing `app/session_renderer` and BLS1/2/3
provide a starting point for document lifetime, click, scroll, resize
and frame results; they do not currently provide authenticated MCP
sessions or arbitrary remote DOM automation. Existing `app/headless`
is a trusted fixture CLI, not yet a persistent safe agent browser.
Build a sandboxed session broker shared by both presentation modes.
A dedicated local process may host the MCP endpoint; it must not
bypass broker authorization. No global desktop focus workaround.

## 3. Presentation policy and session semantics

| Policy/mode | Behavior |
| --- | --- |
| `automatic` | Agent proposes headless for routine tasks; requests a visible surface when visualization or human interaction is useful. |
| `headless` | No desktop window; same broker/engine and bounded offscreen viewport, not a different renderer. |
| `visible_background` | Window exists but background calls must not steal focus. |
| `visible_foreground` | User opens or explicitly authorizes the foreground surface. |
| `human_control` | Exclusive trusted human-control lease; agent writes and page observations are paused. |

The user's restrictions always override an agent proposal. A user may
show, hide, stop or revoke a session. Mode switching must not create a
second login, copy cookies, replay a form, silently navigate, or change
the active document identity. A visual consumer attaches to an existing
broker-owned session and obtains its current frame and input channel.
Preserve session handle, navigation/DOM state, origin-bound storage,
history and scroll across presentation switches as those underlying
features are implemented. On viewport changes, reflow and return a new
geometry revision. Never reuse stale coordinates or DOM references.
If a window cannot attach to that exact live session, report
`PRESENTATION_UNAVAILABLE` and leave it intact; do not clone the profile
or claim a successful handoff. A headless server with no trusted display
cannot grant a graphical handoff.

Distinct agent sessions default to distinct ephemeral profiles and
storage partitions. Access to a named persistent or human-owned profile
requires a specific user grant; attaching the visible surface does not
merge profiles. Origin changes and redirects are rechecked against
policy. Closing a user window follows the configured task lifecycle;
revoking a grant invalidates agent capabilities even if the user retains
the browser session.

## 4. MCP transport and authentication

- Implement stdio first for local, fixture-only interoperability; a narrow
  broker IPC endpoint may support a trusted local launcher with OS peer
  identity and an explicit per-client grant. stdout is protocol-only.
- Next expose optional Streamable HTTP for an already-running browser.
  Default disabled and loopback-bound; for example the configurable
  `http://127.0.0.1:8765/mcp` is an illustrative local address, not an
  existing service. Do not publish to the LAN or internet by default.
- Pin tested protocol versions. Target the published 2026-07-28 revision
  (stateless request metadata, `server/discover`); add a separately tested
  2025-11-25 compatibility path if needed. Tool handles are explicit
  application state, not assumed protocol or connection sessions.
- Every operation uses authenticated identity, audience-bound,
  least-privilege grant, expiry, revocation and current session policy.
  Tool handles are opaque and bound server-side to the authenticated
  principal; session ID or possession of a handle never grants authority.
- For loopback laboratory pairing, a high-entropy short-lived scoped
  credential can be issued by trusted native UI. Never expose token in
  a URL, page DOM, process arguments, logs or screenshots. Use OS-backed
  credential storage for persistent client secrets when available.
- Strictly validate Host/Origin, method, authentication, request size and
  protocol version; reject websites and DNS-rebinding attempts. No
  ambient cookie authentication, permissive CORS, unauthenticated
  localhost access, or bearer-token forwarding to sites.
- A later production HTTPS deployment must use the MCP authorization
  framework (OAuth resource server, issuer/audience validation, PKCE
  where appropriate, protected resource metadata, secure discovery
  and rotation/revocation), not an unaudited home-grown OAuth server.
  Cloud-hosted agents need an explicitly authorized secure local bridge
  or authenticated private transport; their localhost is not the
  user's machine. Do not auto-create tunnels or port forwards.
- Bound concurrent sessions, request/output bytes, time and resource
  usage; cancellation and revoke terminate or stop in-flight work
  safely. Fail closed if authentication, storage or the sandbox fails.

## 5. Capability contract (proposed tools, not current API)

All tools return structured status, request ID and session/document
revision when applicable. Unknown fields and unrecognized actions are
rejected. Page content and accessibility text are untrusted data
and cannot grant new capabilities or alter agent policy.

| Tool | Intent / required grant |
| --- | --- |
| `browser.capabilities` | Discover supported modes, protocol features and limitations. |
| `browser.session.open` | Create isolated session, choose mode and viewport within grant. |
| `browser.session.mode` | Request presentation switch; user restrictions override. |
| `browser.session.status` / `close` | Read permitted session state or end owned session. |
| `browser.tab.list` / `open` / `close` | Manage only allowed session tabs. |
| `browser.navigate` / `back` / `forward` | Navigate allowed origins under broker policy. |
| `browser.observe` | Bounded accessibility/DOM snapshot, semantic element IDs and redacted public text. |
| `browser.screenshot` | Bounded viewport screenshot, only when observation allowed. |
| `browser.click` / `type` / `scroll` | Typed interactions on allowed current document revision; no arbitrary OS input. |
| `browser.handoff.request` | Request exclusive human interaction; never supply credential fields to the model. |
| `browser.handoff.status` / `cancel` | Poll coarse state or cancel; cannot impersonate human acceptance. |
| `browser.download.request` | Later: brokered download to authorized destination, not raw file access. |

Do not put arbitrary JavaScript evaluation, unfiltered CDP commands,
cookie dumps, raw HTTP forwarding, OS shell, local file reads, password
retrieval, or credential-manager export into the initial tool surface.
Form submission, messages, purchases, destructive changes, downloads
and sensitive destinations require dedicated grants and user confirmation
where applicable. Origin alone is insufficient to authorize a side effect.
Use broker-owned action receipts and idempotency for retryable operations;
do not auto-retry ambiguous submissions.

## 6. Human handoff / secure interaction

Example: an agent reaches a site's login page in an allowed headless
session. It asks for user interaction, not secrets.

```text
AGENT_ACTIVE (headless)
   -> HANDOFF_REQUESTED (reason, origin, requested mode, expiry)
   -> USER_ACCEPTED (trusted browser prompt, same session)
   -> HUMAN_CONTROL (exclusive input lease, observation suspended)
   -> USER_RESUMED (explicit button, validated scope, new revision)
   -> AGENT_ACTIVE (visible background or headless per policy)
```

Decline, cancel, timeout, crash or revoke yields a safe terminal or
paused state. The agent cannot assert that the user accepted, click the
trusted prompt, or unlock the human-control lease. A local notification
may show a human-readable reason and verified site origin; do not
include secrets or page-supplied spoofable security indicators.
The user types directly into the site's real login form or completes
MFA, CAPTCHA, passkey or consent in the native browser surface.
No credential entry in MCP arguments, transcripts or agent memory.
The trusted UI may alternatively offer an OS-backed password manager
in a later security-reviewed phase. A failed secure form/handoff must
not require the user to paste credentials into the agent conversation.

Suspend agent mutation, screenshot, DOM/accessibility reads, network
inspection and event streaming for the session while the lease is
held. Invalidate outstanding observations and pending agent input
before user control begins. On explicit resume, issue a new document/
geometry revision and re-evaluate grants, redirects and profile state.
Any remaining sensitive fields or account information must be excluded
from agent-visible snapshots; fail closed if reliable redaction is not
possible. Return only coarse completion metadata and approved page
context, never the typed credentials or tokens. Authenticated session
cookies remain within the browser profile. A user may finish the task
manually instead of resuming the agent.

The mode switch is distinct from authorization for the website action:
presenting a login, checkout or confirmation does not authorize an
agent to submit, purchase or bypass MFA/CAPTCHA or user confirmation.

## 7. Native settings

Add a first-party Agent Access page in the graphical browser:
off/on toggle, listener status/address, copy pairing instructions,
connected principal list, grant scopes/origins/profile/modes and
expiry, active agent tabs/tasks, foreground policy, audit and emergency
stop/revoke. The browser's trusted chrome must clearly distinguish
agent-controlled and human-controlled sessions. Never log page secrets,
credential data, token bytes or full sensitive URLs. Store only bounded
action metadata (principal, tool, permitted origin, session ID,
authorization decision and result). The user can inspect and delete
logs under retention policy.

## 8. Sequenced delivery, one PR per verified milestone

1. **Contract / fixtures:** this decision, explicit capability schemas,
   threat model and acceptance gates. No network listener.
2. **Local read-only stdio lab:** Blood JSON-RPC discovery, tool schemas,
   grant checks, fixture-only offscreen session, observe/screenshot;
   malformed requests, bounds, denied origins and cross-principal
   handles tested. No privileged browser browsing.
3. **Shared sandboxed session broker:** headless and visible surfaces
   using the exact same live session; verify document epoch, focus,
   state continuity, tab close/cancel and stale element rejection.
4. **Exclusive human handoff:** synthetic login form with dummy secrets,
   safe pause, human control, explicit resume, denies on timeout/revoke;
   prove no secret in tool results/logs/frames while lease held.
5. **Authenticated interaction:** limited navigation and typed operations
   with scoped grants and side-effect approvals; validate all redirects,
   inputs, concurrency and crash containment.
6. **Optional Streamable HTTP:** loopback-only listener, per-request auth,
   Host/Origin validation, replay/isolation tests, protocol interoperability
   and visible settings; no public remote access. Add production OAuth
   and secure remote pairing only after independent review.
7. **Production gates:** prove site isolation, TLS/PKI, browser standards
   and native Windows/Linux security as specified; audited profile
   persistence and real credential handling only after those gates pass.

Tests must show mode changes do not duplicate sessions or lose data in
the supported profile, background work does not steal user focus, user
control cannot be overridden by the agent, malicious page content
cannot alter grants, and credentials never cross the MCP boundary.
Run native end-to-end tests on supported platforms, adversarial
protocol tests, unit tests and build verification. Record actual
capability coverage and limitations. No real account credentials in
fixtures; no remote JavaScript or unaudited TLS exceptions.

## References

- [Bloodium architecture](BLOODIUM.md)
- [Persistent renderer session protocol](SESSION_PROTOCOL.md)
- [Linux renderer sandbox](SANDBOX_LINUX.md)
- [MCP 2026-07-28 specification](https://modelcontextprotocol.io/specification/2026-07-28)
- [MCP transports](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports)
- [MCP authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
- [MCP security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices)
