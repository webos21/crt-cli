# CRT-CLI history: October 2026

This is a retrospective, not the current support or release matrix. See the
[original October log](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L1820-L2200)
and [recovery instructions](README.md#exact-source-and-recovery).

## Design and native bootstrap (October 20-28)

- Established D0-D7, the SDK-only consumer boundary and the shared
  producer/consumer acceptance record. SDK and CLI releases have independent
  identities. Projects keep exact SDK/profile pins in their own lock;
  installed SDKs are shared and immutable. First configure/build can request
  acquisition; creating sources alone does not require it. The single
  executable goal allows declared OS dependencies, notices, certificate data
  and temporary helpers, but no permanent launcher.
- A Linux wrapper/CMake checkpoint verified the SDK before loading the
  toolchain, exercised seven configuration refusals, and built and ran in
  relocated/Unicode and source-hidden fixtures. It was superseded, not
  retroactively requalified, by the native `crt.json` backend.
- The native backend invokes explicit LLVM argv for app, test and CLI
  self-builds. Its compiler/CRT startup policy comes from the separately
  pinned SDK/provider, not host headers, Python, shell or a build generator.
  A Linux directory-entry type offset defect was fixed in the producer
  (`64b447b`), not hidden in the CLI scanner. Isolated Linux replay passed
  429 assertions, reproduced the self-built binary byte for byte and
  audited ELF imports and mapped images with the producer inaccessible.

Evidence: [D0 CMake checkpoint](../acceptance/bootstrap_acceptance.md#linuxx86_64-d0-bootstrap-2026-10-28),
[native JSON builder](../acceptance/bootstrap_acceptance.md#native-json-builder-on-linuxx86_64-2026-10-28)
and the [producer/consumer agreement](../compatibility.md#local-candidate-workflow-review-2026-10-28).

## PAL-only workflow across the native hosts (October 29-30)

- Removed OS-specific consumer probes in favor of CRT PAL for home, target and
  image information. `new` creates `include/`; executable, static library and
  shared library targets became explicit. Shared SDKs use
  `$USER_HOME/.crt/sdks` across hosts. SDK ports supply JSON/SHA-2 instead of
  vendored CLI copies. Ignored `.sdk.json` carries local tool defaults, and
  exact dependency/tool/command state controls warm reuse.
- Windows/x64 replay moved child execution to `posix_spawn`, corrected
  pipe/stdio and shared-runtime environment behavior, and passed 714 native
  assertions. Linux/aarch64 and Windows/arm64 subsequently produced their
  first native local binaries; macOS/arm64 and Linux/x86_64 refreshed their
  self-build and dependency-reuse evidence. The archived `bin/` layout was
  a test handoff, not a public Release or a new default project lock.

Evidence: [macOS PAL contract](../acceptance/bootstrap_acceptance.md#pal-only-native-contract-on-macosarm64-2026-10-29-revised)
and [Windows/x64 native contract](../acceptance/bootstrap_acceptance.md#native-json-builder-on-windowsx64-2026-10-29).

## HTTPS and Windows narrow strings (October 31)

- `fetch` verifies the caller's CA, byte cap and pinned digest, stages before
  publication, and refuses existing destinations. Optional explicit-key
  RSA-PSS authenticates only the selected file; it did not establish
  default publisher trust. Native Linux replay passed 692 checks, SDK-hidden
  execution and all 32 HTTPS/signature cases. A space in make's shell path
  needed an explicit temporary bridge; full D1 and other host evidence
  remained separate.
- Measured the ANSI/UTF-8 mismatch that made clang's dependency file paths
  incompatible with Windows narrow CRT paths. The chosen UTF-8 application
  manifest belongs to the CRT provider; the CLI reports encoding and checks
  argument and dependency bytes. Windows/arm64 passed 780 checks and a real
  Unicode project path on a local extracted SDK. No older Windows version,
  Windows/x64 Unicode workflow, or production SDK was qualified by that run.
- Adopted Apache-2.0 for project-owned CLI work, not CRT or its dependencies.

Evidence: [D1 trust and environment](../acceptance/bootstrap_acceptance.md#d1-publisher-and-host-environment-audit-2026-10-31)
and [Windows UTF-8 implementation](../acceptance/bootstrap_acceptance.md#windows-utf-8-narrow-strings-implemented-2026-10-31).
