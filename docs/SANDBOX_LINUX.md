# Linux renderer sandbox v0.1 — closed seccomp allowlist

**Verified on Linux x86-64 (Pop!_OS kernel 7.3.9, Blood 0.0.28). Still trusted-laboratory-only.** The renderer now installs an additional real Linux kernel filter *before accepting any HTML*. It exits without reading input when the platform or installation is unsupported. A separate probe executable verifies actual kernel denials. The security gate G1 as a whole is not complete: resource limits, authenticated persistent IPC, per-site isolation, native GUI, Windows sandbox and independent review remain outstanding.

## Process-local setup

The `bloodium.sandbox` package uses direct libc/Linux kernel ABI calls (`malloc`, `free`, `memcpy`, `close_range`, `prctl`, `syscall`); no C, assembly, Rust or external wrapper is shipped. The filter and `sock_fprog` are serialized in Blood, with the Linux x86-64 ABI explicitly checked. The buffer is held through synchronous kernel installation and then released. The broker remains an ordinary process, with the renderer running under an additional filter, not a change to the user's OS security settings.

1. Require a recognized Linux x86-64 host; the filter validates `AUDIT_ARCH_X86_64` and denies x32 syscall numbers.
2. Build a bounded classic BPF program (`sock_filter`, 8-byte instructions) and aligned 16-byte x86-64 `sock_fprog`. Reject allocation or construction failure.
3. Close all inherited descriptors from 3 upward with `close_range`; failure is fatal. Only the three standard streams remain. The broker uses pipes for stdin/stdout and discards stderr.
4. Set `PR_SET_NO_NEW_PRIVS=1`; any refusal is fatal. Call Linux `seccomp(SECCOMP_SET_MODE_FILTER, SECCOMP_FILTER_FLAG_TSYNC, program)`. Require zero result, so a partial thread synchronization fails closed. The filter is irreversible for this process; no `prctl`/`seccomp` reconfiguration allowed after install.
5. Read bounded IPC request. No `--no-sandbox` override. Direct local headless CLI is a separate trusted-fixture tool and is **not** sandboxed by this change.

## Closed policy

Default deny with EPERM. Permit stdin `read` only on FD 0; stdout/stderr `write` only on FD 1/2. Permit anonymous `mmap` only without PROT_EXEC, and `mprotect` only without PROT_EXEC. Permit only the explicitly enumerated runtime/time/memory/signal/exit calls (close, munmap, brk, signal handling, sched_yield, mremap, madvise, nanosleep, getpid/gettid, exit, clock/gettimeofday, futex, restart_syscall, clock_nanosleep, getrandom). No path opening, socket/connection, descriptor creation, process creation/exec, ptrace, mount, namespace modification, io_uring, filter mutation or general system calls. The allowlist is intentionally narrow and architecture-specific. Existing code mappings created during ELF/bootstrap are outside the new mapping checks; this is not a proof of full W^X or memory safety. No additional filesystem namespace/Landlock or resource cgroup is claimed; no access to arbitrary paths via allowed syscalls in the tested profile. Keep the child input/output as pipes, not arbitrary externally controlled handles.

## Evidence

- Kernel-denial probe verifies EPERM for opening a benign synthetic target (`/dev/null`), creating a TCP socket, `fork`, and `execve` of harmless `/bin/true`; executable anonymous mmap fails and converting a writable mapping to executable via mprotect returns EPERM. Read of a high inherited descriptor is denied. No sensitive file or external host is accessed by the tests.
- `/proc/<renderer pid>/status` shows one additional seccomp filter and NoNewPrivs=1 while the renderer is blocked awaiting input; `/proc/<pid>/fd` confirms only FDs 0–2 remain even if a harmless pipe is passed by the test parent. A valid framed HTML request still renders.
- 56 Blood unit tests, 21 IPC, 4 sandbox integration checks and 24 headless regression checks form the expected test suite. The standalone probe is test tooling; do not distribute it as part of HematoBrowser.

```sh
blood build --offline app.sandbox_probe.main -o build/sandbox-probe
blood build --offline app.renderer.main -o build/hemato-renderer
SANDBOX_PROBE="$PWD/build/sandbox-probe" RENDERER="$PWD/build/hemato-renderer" python3 tests/sandbox_integration.py
```

## Open requirements

- Security audit of kernel ABI declarations/filter compiler and process lifecycle; test kernels without seccomp/close_range/TSYNC and ensure fail closed. Test direct negative access from multiple threads and all process/FD inheritance paths. Add memory/CPU quotas, maximum tree/parse work and privileged-broker authorization; test renderer crash/resume, stale tokens, process teardown and per-site policy.
- Persistent multi-document/renderer broker, typed authenticated IPC and resource authorization. Implement a separate network service; renderer cannot obtain raw network/FS rights even if compromised. Linux namespaces/Landlock defense-in-depth and Windows restricted-token/AppContainer/Job Object backend need their own tests.
- No production web navigation, secrets, password use, or claim of Chromium-grade isolation. Independent review and other G1–G5 gates remain mandatory. Direct headless output for already trusted fixtures remains available as an engineering tool.


## Per-process resource limits

Both the one-shot and persistent renderer now lower Linux x86-64 resource
limits before reading input and before installing the closed syscall filter:
RLIMIT_AS ≤512 MiB of virtual address space (not a measured RSS limit),
RLIMIT_CPU ≤15 cumulative CPU seconds (not wall time), and RLIMIT_CORE = 0.
The renderer preserves stricter inherited soft/hard values, verifies the
result with getrlimit, and fails closed on any setting or verification failure.
After seccomp installation, prlimit64 is denied; the child cannot raise limits.
These limits are per renderer process, not changes to Pop!_OS or other apps.
The probe makes a non-touching anonymous mapping as large as the entire virtual
ceiling and verifies failure. Tests read /proc limits before delivering HTML,
including a stricter inherited 256 MiB/5-second setup, and verify functional
rendering under it. Both renderer modes retain current process/time budgets.
Resource ceilings do not establish production safety: granular DOM/script
allocation quotas, origin isolation, cgroups/namespace review and an
independent sandbox audit remain required.


The new network worker uses the same resource limits, inherited FD closure and
no-new-privileges but deliberately does **not** install the renderer's syscall
filter: it needs TCP access. Its loopback and same-origin rules are enforced by
validated code, not a kernel socket sandbox. See NETWORK_LAB.md. Browser
renderers still have no socket access.
