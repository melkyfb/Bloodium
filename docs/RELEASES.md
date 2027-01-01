# Bloodium / HematoBrowser pre-alpha distributions

These are experimental test packages, not production browsers. Do not use them
for untrusted web pages, accounts, passwords or personal browsing. No audited TLS, full web standards or production sandbox
assurance. In addition to trusted local fixtures and loopback HTTP, Linux
supports opt-in static public HTTPS through a dedicated worker with remote
scripting disabled and a 4,072-byte HTML cap. This is not general web browsing.

| Archive | Platform | Included |
| --- | --- | --- |
| `hemato-browser-linux-x86_64.tar.gz` | Linux x86-64, X11/XWayland | Native GUI laboratory, headless engine, render/broker/network and extension test executables, examples |
| `hemato-browser-windows-x86_64-headless.zip` | Windows 10/11 x86-64 | Native headless engine CLI and examples only. No GUI, seccomp, extension lab, or browser security boundary on Windows. |

Extract the archive into a directory you own. Linux requires a compatible
system C runtime and `libX11.so.6`; no root privileges are necessary for use.
On Linux run `./run-demo.sh` for the registered local interactive fixture.
For the static public HTTPS laboratory (no credentials or remote scripts):

```sh
./bin/hemato-browser --experimental-web-ui "$PWD/bin/hemato-session-renderer" "$PWD/bin/hemato-network"
```

For the command-line engine:

```sh
./bin/hemato-headless --dump-dom examples/hello.html
./bin/hemato-headless --no-js --screenshot preview.png examples/hello.html
```

On Windows use PowerShell in the extracted directory:

```powershell
.\hemato-headless.exe --dump-dom examples\hello.html
.\hemato-headless.exe --no-js --screenshot preview.png examples\hello.html
```

The Python test harness is not included or needed to launch the binaries.
`SOURCE_COMMIT` identifies the source revision. Verify downloaded archives
against their `.sha256` files before extraction (`sha256sum -c` on Linux;
`Get-FileHash -Algorithm SHA256` on Windows). SHA-256 checks for corruption;
it is not a code-signing certificate. Independent security review and signed
installers remain release gates.

## Build/distribution pipeline

The workflow pins Blood v0.0.28 and the exact upstream toolchain archive
hashes, builds from source on Linux and Windows, and runs the appropriate
native regression suite before uploading the archives as Actions artifacts.
A `v0.*` tag may publish a pre-release only after **both** platform jobs pass.
Normal branch pushes never create public GitHub releases. Use prerelease tags
only on source revisions approved for this laboratory distribution.

For local reproducibility use `bash scripts/release-linux.sh dist` (requires
xvfb, libX11 development files and Python), or `pwsh -File scripts/release-windows.ps1 -OutDir dist`
(native Windows with MSVC SDK, Clang/LLD and Python). `RELEASE_GUI_TESTS=0` is
only for local Linux packaging inspection; it is never set in release CI.
The checked-in historical executable is not used.
