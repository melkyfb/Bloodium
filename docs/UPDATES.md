# Distribution and automatic update architecture

**Status: design only.** No background updater, update check, privileged
download/execution or repository enrolment ships with this pre-alpha.
Installers are unsigned. GitHub releases are the authoritative release
location, not a replacement for a cryptographic update trust root.

## Decisions

- Build all native archives and installers from the same tagged, reviewed
  source revision. A release must pass both native CI jobs and the
  corresponding installer tests. Retain the source commit and installer
  version in each payload.
- Use versioned GitHub Releases as the distribution origin:
  `melkyfb/HematoBrowser`. No downloading arbitrary repository source,
  executing scripts from main, or following a URL supplied by a web page.
- Separate the update channel (explicit opt-in alpha; stable when available),
  bounded metadata discovery, signature verification, user-visible consent
  and installer hand-off. Version comparison must be semantic, not
  lexicographic. Ignore drafts, mismatched platform/architecture and
  downgrades. An alpha cannot silently enroll itself in another channel.
- SHA-256 detects accidental corruption but a compromised release account
  can replace both artifact and digest. Establish a separately managed
  signing identity before trusting remote update metadata or executables.
  Publish signed, versioned manifests containing channel, version,
  source commit, artifact filename, length, digest, expiry and minimum
  compatible installation schema; bootstrap a pinned verification trust
  root outside the downloaded manifest. Plan key rotation/revocation,
  anti-rollback and expiry checks (e.g. TUF-style signed metadata).
- A lightweight user-scoped update agent may check the fixed origin on a
  schedule, only after opt-in, with network timeouts, file size caps,
  backoff and no page-derived inputs. No background privileged process,
  no browser-cookie access, no update when offline; notify the user and
  preserve current installation on any verification error. No telemetry.
- The engine and renderers must not invoke package managers. Keep
  discovery and hand-off in a separate, constrained host boundary.

## Platform installation

| Format | Proposed update route after signing is ready |
| --- | --- |
| DEB | Signed APT repository metadata/keys, immutable package versions and normal APT upgrade. Provide an explicit repository enrollment command; no automatic key download/trust. |
| RPM | Signed RPM and DNF repository metadata with an explicitly installed trusted key and normal DNF upgrade. Verify support on target distributions independently. |
| Portable BIN | Download a signed release into private staging, verify before extraction, validate manifest and run a trusted-fixture smoke check. Install in a fresh versioned directory; atomically switch a launcher only after success; retain the previous validated version for recovery. |
| Windows MSI/EXE | Authenticode-sign MSI, bootstrapper and executable payloads. Verify publisher, signed manifest, channel and version. Hand the locally verified MSI/EXE to Windows Installer with the normal consent/UAC boundary. Use rollback and versioned stable upgrade identities, with no hidden elevation. |

Keep normal downloads available for users who disable background checks.
The current BIN intentionally refuses an existing path; portable upgrade
and rollback metadata are not implemented. The current MSI and Burn EXE
already carry stable family upgrade identities, but code-signing, trust
bootstrap and verified automatic update hand-off remain future work.

## Gates before enabling update execution

1. Protect release tags and CI publishing, establish signing keys and a
   documented revocation/rotation policy; produce signed manifests and
   detached or platform-relevant signatures.
2. Publish signed APT/DNF metadata from immutable releases and test install,
   upgrade, removal, downgrade rejection and signature failure across
   supported distributions. Test Windows upgrade/repair/uninstall on
   actual Windows, including an unsigned/tampered publisher failure.
3. Test portable staging, atomic activation, disk-full/network-loss/power-
   loss behavior, previous version retention and rollback. Simulate
   unsigned, expired, wrong-channel, replayed and oversized manifests.
4. Audit key handling, update origin policy, privilege separation and
   supply-chain dependencies. Enable a user-facing check-for-updates
   interface first; only then consider opt-in automatic downloads and
   explicit installation, with consent rules and recovery clearly visible.

Until those gates pass, the only supported release workflow is manual,
from the release page, with the matching SHA-256 and explicit installation.
