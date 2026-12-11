# CLI Lifecycle Acceptance

This record owns complete CLI self-upgrade, project SDK/creation, scoped
diagnostics and distribution gates. Policy belongs to the
[CLI design](../design/crt_cli.md), order to [TODO](../../TODO.md), and initial
SDK-only/single-executable/HTTPS bootstrap to
[D0/D1 acceptance](bootstrap_acceptance.md). These complete lifecycle gates are **Not run**; the bounded Linux D0
implementation and its partial project evidence belong to bootstrap acceptance.
No release lifecycle is accepted here.

Local installation and explicit project SDK/contract selection now have
[five-pair D2 evidence](sdk_install_acceptance.md). Automatic first-build binding,
acquisition and the full lifecycle criteria remain separate. Under the
[adopted priorities](../design/crt_cli.md#execution-priorities-adopted-2026-11-05),
self-upgrade/rollback remains planned beyond the first preview and does not
block D3. This changes scheduling, not the acceptance requirements below.

Bounded self/environment/project diagnosis and explicit local resource-file
pin/signature checks now have [Linux D1 evidence](host_environment_acceptance.md).
They do not implement the full installation/port readiness, self-upgrade or
release lifecycle criteria below.

## Prerequisite Decisions

The owner choices in [product decisions](../design/crt_cli.md#10-decisions-for-the-first-implementation)
are recorded: crt-cli, shared immutable references, first-build acquisition,
and one executable with declared OS/data/temporary-helper allowances and no
permanent launcher. Exact trust/provisioning/activation mechanisms still need
implementation and evidence. Actual CLI/SDK formats must be identified; record
remaining prerequisite gaps instead of inferring installer support or a pass.

## D2 - CLI Self-Upgrade

| ID | Required evidence |
| --- | --- |
| UP-01 Release identity | Intended version/host, metadata trust/authentication policy, size/digest and supported schema verified before candidate execution; reject tampered or wrong-host inputs |
| UP-02 Staging failures | Interrupted/corrupt downloads and insufficient staging prerequisites fail without replacing the prior usable CLI or project locks |
| UP-03 Candidate health | Bounded version/self-doctor checks on the staged candidate with the agreed SDK-free runtime/resource boundary; retain rejected identities |
| UP-04 OS activation | Native Windows/x64, Linux/x86_64 and macOS/arm64 running-file/restart/activation behavior follows the single-file and helper policy; no assumed in-use overwrite |
| UP-05 Recovery | Failure before/after activation and interruption preserve or restore the prior usable selection; do not mask the failed attempt with retries |
| UP-06 Concurrency/lifetime | Concurrent upgrade and active-job cases respect locks/references; cleanup is bounded and does not delete an in-use version |
| UP-07 Project preservation | CLI upgrade leaves project sources, templates, SDK/port pins and locks unchanged; SDK/dependency updates are separate explicit operations |

The proposed `upgrade` command updates the CLI itself. Its exact syntax,
activation/helper and rollback implementation remain design work. Hash matching
alone is not publisher authentication, and candidate execution follows trust
validation. Test OS differences with native evidence rather than changing
global security settings to make a gate pass.

## D2/D5 - Project SDK and Creation

| ID | Required evidence |
| --- | --- |
| PR-01 Independent selection | Two projects use different SDK versions/content profiles concurrently without changing one another; host/target, capabilities and exact identities checked |
| PR-02 Physical storage | Chosen project-local/shared-immutable backend preserves the same pinned selection contract, inventories and input immutability; cache misses do not select a different SDK |
| PR-03 Locked/offline | Locked inputs may be fetched/materialized exactly; offline uses only available verified inputs and fails clearly when missing; no implicit lock migration |
| PR-04 Generated project | Versioned template creates manifest/basic sources/public build entry point without overwriting existing projects; generated data is separate from tracked source |
| PR-05 Acquisition boundary | The chosen new/install/first-build acquisition policy declares network/change scope and failure recovery; missing/corrupt SDKs do not fall back to producer trees or host libraries |
| PR-06 ABI and modes | One validated SDK combination per build target; ports bind SDK/target/tool identities; SDK content profiles remain separate from Debug/Release build modes |
| PR-07 Self-build/template parity | Once new/build/run/test exist, the CLI's own project and a fresh generated project use the same public SDK/build contract; internal module evolution has no private exemption |

Shared immutable payloads with exact project references are the selected
default. Handoff/export copies do not establish a second project-local
installer. Paths such as `.crt/sdk` remain illustrative, not implemented schemas.
Begin with validated cumulative SDK stage/Dev artifacts;
arbitrary component assembly is a separate producer contract.

## D6 - Distribution and Diagnostics

| ID | Required evidence |
| --- | --- |
| PK-01 Shipping executable | Actual CLI artifact meets the agreed one-executable/data/OS-dependency criterion on a host without Dev SDK/build/store fallbacks; native imports/mappings and HTTPS bootstrap linked |
| PK-02 Doctor scopes | Self, environment and project results distinguish missing/unsupported/unavailable inputs; self works without an SDK, project checks exact lock/SDK/port/tool readiness, and defaults do not repair/install/change security or locks |
| PK-03 Shipping upgrade | Repeat the applicable UP cases using real release candidates and prior versions, including bad metadata/artifacts, interruption and failed candidate health |
| PK-04 Provenance/adoption | CLI consumes the exact promoted SDK artifact after replay; source/notices obligations and per-host evidence preserved; versions/publication times need not match |

The CLI one-file goal does not require every generated application to be one
file. Applications package their actual runtime/worker/resource closure and
declared OS prerequisites under their SDK contracts.

## Evidence and Current Status

Use the [bootstrap evidence format](bootstrap_acceptance.md#evidence-record-format)
for exact source/artifact/host/tool identities, commands, inventories, failures
and outcomes. Link actual experiments/adoption in
[compatibility](../compatibility.md). Preserve original failed and known-good
identities; new code or a changed merge artifact requires new evidence.

All complete UP/PR/PK cases are **Not run**. The
[native Linux D0 experiment](bootstrap_acceptance.md#native-json-builder-on-linuxx86_64-2026-10-28)
exercises source-only C/C++ generation, existing-destination rejection and
self-build/template parity. Those results supply partial PR-04/PR-07 evidence;
they do not close template-versioning, installer, multi-SDK or three-host gates.
No production combination or public release is approved here.
Fixture/compile-only/skipped cases cannot close native lifecycle gates.

## P1-02 First-build diagnosis on Linux/x86_64 (2026-11-25)

The [first-build guide](../guides/development.md#diagnose-a-first-build)
reuses the existing `new`, pinned SDK acquisition and `build` workflow. Project
doctor checks `.sdk.json` and installed inputs ahead of the first build, and
uses the exact existing binding on an already configured project.

The isolated replay used a CLI built from a source export based on
`3733aeb108bcad5ba45f9feec234330d5c4ddbc4` plus the P1-02 changes. The final
consumer SHA-256 is `21593a77c6f0f321d9befa86e22cdea0052b2dc134c3ee3b616f014d6d9c80da`.
The native tools are Ubuntu LLVM 21.1.8 with explicitly declared absolute paths.
The public SDK is `v0.0.1-preview.20261125.linux.x64.1`, content
`d2edb36c64f8f7c6d67603763e07a83d0cb4c2858c99e7957e00dde2d54dc921`, policy
`54bb35e014c59af90c1e2b73c3f544ebc7815edc958e704e15bef097dbedd2d1`.
`sdk acquire --source` reports `signature_verified` with the independently
pinned public producer key and manifest from the Linux host CI input set.

The replay passed **28 CLI calls**. Bubblewrap used a private empty home,
read-only host filesystem outside the writable replay directory, a cleared
environment, empty `PATH` and hidden source checkouts and bootstrap workspace.
Only the explicit public SDK acquisition ran with networking. The two source-only
projects used a workspace path containing spaces and Hangul. Before SDK
installation, doctor explained missing LLVM, no installed CRT SDK and the
need to act explicitly when `.sdk.json` requested HTTPS. After installation,
doctor refused a missing `clang++` path and accepted a linker path after native
normalization preserved its driver name.
The unresolved lock remained byte-identical and diagnosis created neither
binding nor build outputs.

Both generated C and C++ projects passed build, test and run. The first build
recorded the exact SDK selection in each lock. Bound doctor and the workflow
ignored a changed `.sdk.json`. Doctor and build refused a missing locked tool,
preserved the lock and local binding bytes, and resumed zero-execution warm
builds when the exact binding was restored.

Test-only copies of the portable policy exercised the missing and invalid
OS SDK paths for macOS and Windows on Linux. The public policy remained intact.
The native suite also includes a host-conditional invalid OS SDK directory
case for the actual vendor SDK on future macOS and Windows runs. Those hosts
did not run this revision here. The P1-02 result covers the bounded first-user
workflow and leaves the full PR/PK lifecycle gates and editor-host runs open.

The initial fresh Linux two-stage bootstrap passed native **981**, editor
**389**, archive **221**, SDK store **114**, store locks **9** and recipe **147**.
After aligning tool validation with the exact paths the workflow passes to
LLVM, the CLI rebuilt and the final consumer passed all 389 editor checks and
the isolated workflow above. The build records are in `native/artifact/` and
`final-tool-validation/` under the same external work root.

The replay helper and initial harness assertion failure are retained under
ignored `out/p1-02-20261125/`. Successful raw envelopes, local config inputs,
public SDK source pins and `result.json` are under
`/home/syszone/crt-cli-p1-02-20261125/first-user-r3/`.

## D6-01 cancellation, recovery and diagnostics on macOS/arm64 (2026-11-26)

Host: macOS 27.2.1 (26B131), arm64, Xcode 27.2. Inputs: CRT SDK `v0.5.0-rc.2` (content
`9e35624a8bf568e86b076efba23d60b63057d1ac0fd6561972e4e4131ffb507b`, CRT `ce1808cd`) and the CLI built from
`8942a35` by RC1 (`4e4b0ac317de4e9d4bd64e0017697493049fafd7562fa092a33b3ea0d9306a24`), then the corrected build below.

### Defect: canceling the CLI left its children running

Every child runs in its own process group and the CLI handled no signal. With the RC1-built CLI:

- `run`: SIGINT or SIGHUP to the CLI's process group, and SIGTERM or SIGKILL to the CLI, end the CLI while the user's
  program keeps running.
- `build`: after Ctrl-C-style SIGINT to the group, the Clang driver and `-cc1` stay alive (3 of 3 first builds, 1 of 1
  bound rebuild). When the blocked compiler was released after the CLI had exited, it wrote the object and
  dependency file.

Lock and local binding bytes were preserved in every case and the next build recovered. A first measurement that
reported no first-build orphan was a probe error: it matched the CLI's own argument list before any compile started.

### Correction and regression

`src/main/process.cpp` follows the [cancellation contract](../reference/bootstrap_contract.md): forward SIGINT, SIGTERM,
SIGHUP or SIGQUIT to each owned group, SIGKILL after the grace period, then exit 128 + signal. The native `process`
phase gains four cancellations (a descendant tree with SIGINT, SIGTERM and SIGHUP, and a child that ignores them).
With only the test added, the contract replay fails (`cancellation stops owned descendants before delayed writes`).
A first correction that raised the signal again also failed: CRT's `raise()` and `kill()` of the calling process only
emulate the default action (measured with the RC2 SDK: SIGHUP and SIGQUIT return, SIGINT and SIGTERM exit 134). That
is a CRT libc deviation tracked outside this change. CRT corrected it on 2026-11-27
([crt#38](https://github.com/webos21/crt/pull/38), [design](https://github.com/webos21/crt/blob/main/docs/design/signal_delivery.md#sending-a-signal-and-default-actions-2026-11-27)),
after RC2. The CLI has not been built or replayed with an SDK that contains the correction. Such an SDK also changes
`raise()`, `abort()`, wait statuses and `fork()` behaviour, so replay the native suites when the SDK input moves.

`replay_cli_contract_macos.py` with the corrected source and RC2 passes: self-build 22 executed / 0 reused, warm 0 / 22,
bootstrap loop code and data identical, native **1040**, archive 221, SDK store 114, port recipe 147, store lock 9 and
editor 425 checks, only `libSystem` imported. Executable
`9d0eae29478b2075140c898497456a74b42fc5e8f90c7e68099813c0d52450f0` (4,542,824 bytes). With that executable the same
probes give: `run` canceled by SIGINT, SIGTERM and SIGHUP exits 130, 143 and 129 with the program stopped (SIGKILL
still leaves it, as documented); canceled first builds (3 of 3) and a canceled rebuild leave no process and write
nothing; binding bytes are preserved and the next build succeeds. A real zlib `port build` canceled during configure
and twice during make (up to 23 descendant processes) exits 130, 143 and 129, leaves no process, publishes nothing and
succeeds when rerun. Cancellations that arrive while the CLI owns no child keep the host's default action.

### Other recovery cases and diagnostics

- Compile and link failures keep the lock and binding, project Doctor passes afterwards and the restored source builds
  (RC1-built CLI).
- `sdk install` interrupted during extraction by SIGINT, SIGTERM and SIGKILL publishes nothing; a rerun removes the
  staging directory, installs and passes `sdk verify` (RC1-built CLI).
- `replay_sdk_selection_macos.py` passes first-build **86/86** and selection **66/66** with the RC1-built and with the
  corrected CLI.
- macOS OS SDK diagnostics pass for `build` and project Doctor (8 cases): a directory without
  `usr/lib/libSystem.tbd`, a missing directory, a relative `os_sdk`, and `xcrun` denied; each names the corrective
  input and writes nothing. Project Doctor with `sdk_source`, network denied, does not acquire and names the two
  explicit commands (RC1-built CLI).
- With the corrected CLI, the RC2 handoff replay passes **54/54** and `replay_port_macos.py` **28/28** (six port suites,
  447 checks). The RC1-built CLI also passes 28/28 with RC2.

### Limits

macOS/arm64 only. Linux has the same code path and runs the new native cases in CI but its interactive probes were not
repeated. Windows is **not** corrected or verified: the CRT PAL does not deliver process-directed signals or Ctrl-C
there, and the new native cases are skipped. No interactive terminal or editor task cancellation was driven; the
probes send the signals those paths use. The VS Code task terminate action was not exercised. The C provider replay was
not repeated with the corrected CLI. Evidence is retained outside the checkouts in
`crt-release-050-macos-arm64-20261126/rc2-followup/` (`contract-red/`, `contract-green/`, `cancel*/`, `diag/`,
`first-build*/`, `selection*/`, `handoff-fixed/`, `d3*/`).

## macOS arm64 public 0.5.0 archive replay (2026-12-02)

Native macOS 27.2.1 (26B131), Xcode 27.2, Apple clang and clangd 21.0.0
(`clang-2100.4.1.1`). This replay used the downloaded production CLI
`v0.5.0+macos.arm64` from `1c94fe3`, archive SHA-256
`ff3cceb962f85285b051c342b4ca0ba93769589722f0bd48151b63e19e48242b` and
executable SHA-256 `4d1164143b146656fdf74061fbeef3298ec78aba31b158a478ad850b902e1f2c`.
The archive and its checksum list both verify under the pinned publisher key.
The public SDK `v0.5.0+macos.arm64` from producer `9164d0f` has manifest
`1222ae975b3bdbcd12122669d8826cc4691f52808ea953057daf8c9287090304`, content
`5c46d25618332ebba83af9db462148d28586320c76552330a3d7e990f7e614ef` and provider
`3b3b6f946cde955d12982cc72b605997fa97f85065c4da5cc3bbaec02f1cf736`.
Producer `9164d0f` includes the signal and `fork()` corrections merged at
`9dbabc72`. This replay uses the corrected SDK. It does not isolate the
causal effect of that change on Linux.
[CLI release](https://github.com/webos21/crt-cli/releases/tag/v0.5.0%2Bmacos.arm64) ·
[Dev SDK release](https://github.com/webos21/crt/releases/tag/v0.5.0%2Bmacos.arm64).

`tools/ci_release.py verify --production --host macos-arm64 --serial 1`
re-extracted the 30-file package, ran the SDK-free version and pinned self
Doctor, and refused a wrong resource pin. The packaged CLI explicitly
acquired the exact signed public SDK in an empty home with
`publisher_authentication: signature_verified`. Both C and C++ projects
built, tested, ran and reused all three commands on their warm builds. Both
warm builds preserved `crt.lock`.

### Cancellation and recovery (D6-01)

- Real Ctrl-C input to a pseudo-terminal stops the running project and the
  CLI exits 130. Separate group SIGINT and direct SIGTERM, SIGHUP and SIGQUIT
  probes exit 130, 143, 129 and 131 with no observed owned descendants left.
  The lock and binding stay identical and the restored project passes
  build, test and run.
- First builds blocked at the compiler by a FIFO are canceled with SIGINT
  (C), SIGTERM (C++) and SIGHUP (C). They leave no object, depfile, executable
  or successful build receipt, and preserve the unresolved lock. The bound
  rebuild with SIGINT keeps its lock, binding, previous executable and
  successful build receipt. It retires the stale compiler cache files for
  the changed source. Restoring the source permits a successful build, test,
  run and warm replay. Ordinary C/C++ compile failures preserve the project
  lock and binding and permit Doctor and a successful retry.
- Interrupting signature-checked SDK installation after staging begins
  with SIGINT, SIGTERM and SIGKILL exits by that signal. The private store
  publishes no SDK. The rerun installs the expected identity, `sdk verify`
  passes and `.staging` is empty.
- The signed `v0.1.0-hosttools.20261119.macos-aarch64.1` bundle (manifest
  `27fac5efbb6f846041b471d8b0be8e8004608ef5839ce4a2ef23c62aae8e07b8`) and the
  pinned zlib 1.3.1 source exercise the actual `port build`. SIGINT during
  configure and SIGTERM/SIGHUP during make stop the owned processes, return
  130/143/129 and preserve the project binding and empty port listing. The
  rerun publishes `03fdb9723763cba88bb9bcc4d0b705e09a7dccd7d572da4ac1ad65a5801bc52d`.
  `port verify` passes and the next build reuses that key.

### Isolated package and missing inputs (D6-02, D6-03)

A fresh Seatbelt job using the exact package denies network access and
reads of the repositories, SDK/build/store roots, Xcode and Command Line
Tools. Four read-denial controls pass. Version, help, self Doctor and
resource Doctor pass with a private empty HOME and cleared PATH. A wrong
resource pin is refused. No private SDK store is initialized. The Mach-O
declares arm64, deployment target 15.0 and only `libSystem.B.dylib` as an
import. The local host is macOS 27.2.1.

With the exact production CLI and SDK, both first build and project Doctor
identify each of six missing or invalid inputs under network denial: no
installed SDK, missing LLVM declarations, missing macOS SDK directory,
missing `usr/lib/libSystem.tbd`, relative OS SDK path and blocked `xcrun`.
All preserve lock/binding bytes and produce no build outputs. A separate
Doctor probe with a pinned `sdk_source`, empty home and network denied
advises explicit `crt-cli build` or `crt-cli sdk acquire` and creates no SDK
store or outputs.

The retained probes distinguish compiler-cache retirement from a change to
the successful build output. Initial harness mistakes included an invalid
project basename, a FIFO reached after an earlier compile finished, and
an inherited ignored SIGINT. The corrected fixtures keep spaces and Hangul
in a parent path, block the first compile, inspect the final artifact and
receipt independently and restore the default SIGINT disposition for the
install probe. The build canceled here is the CLI run. No VS Code task
termination action is exercised.

### Native product suites with the public SDK

A source export equal to `1c94fe3` (only `crt.lock` differs after configure) was
configured by the exact production CLI against the public SDK content
`5c46d25618332ebba83af9db462148d28586320c76552330a3d7e990f7e614ef` and the
Xcode 16.4 tools. The suites pass: `native-test` 1,045, `archive-test` 221,
`sdk-store-test` 114, `store-lock-test` 9 and `port-recipe-test` 147 checks.
The first `editor-test` run aborted with `path escapes root` while scanning
`work/*/job/rootfs/bin` in the same private home, which the earlier zlib
cancellation probes had left behind. It is retained as a failed run. A fresh
private home with the signed SDK installed from the verified archive, manifest
and publisher signature passes `editor-test` with 425 checks. The failed run
shows that the test walks every port work directory of its home; this replay
does not diagnose whether that scan should tolerate such leftovers.

Raw receipts, probe scripts and the retained VSIX are in
`out/acceptance-050-macos-20261202/`. Linux/aarch64 cancellation, the exact
Linux/x86_64 isolated package and the other native diagnostic host rows
have their own release gates.

## Linux/x86_64 public 0.5.0 archive replay (2026-12-02)

Native Linux/x86_64 (Ubuntu 26.04.1, kernel 7.0.0-44-generic, glibc 2.43, LLVM 21.1.8 from `/usr/lib/llvm-21/bin`, Python 3.14.4, Bubblewrap 0.11.1 and strace as test-host tools).
Inputs are the **published** `v0.5.0+linux.x64` CLI (archive SHA-256 `ebcc180b9eee9bcbf48734574df1995d2a4fdcc27754a37187c63d5ba4ccbf9f`, 5,537,768 bytes; executable SHA-256
`93493e892c70262810f6d6e5ddb3c3e99f9fadff49a96273f38d9610e3b05179`; package manifest `ae0fe87b…a2f8`) and the published `v0.5.0+linux.x64` Dev SDK (content
`5598a6a5cf6e90e679756a822dd45cc747d3c4c10cced2132a3bda9f4d17dbba`). The tools are the ones now in the repository at `0bd5b74`
(`replay_cancellation_linux.py` `6e54ebc0…`, `replay_terminal_cancel_linux.py` `5003659d…`, `replay_diagnostics_linux.py` `829ccd90…`, `replay_sdk_free_linux.py` `b38a77f9…`), run for the first time on this
host from a freshly prepared work tree. `prepare` downloaded the CLI archive, its `SHA256SUMS` and the SDK, Host Tools and zlib inputs from the public releases and failed closed on any mismatch: the checksum file
was accepted only after its detached signature verified under the pinned publisher key, the archive digest read from it equals the
[compatibility ledger](../compatibility.md#cli-050-release-artifacts-with-the-public-dev-sdk-050-on-five-hosts-2026-12-02), the SDK manifest, archive and contract equal `pins.json`, and `sdk install` with the publisher
key and signature reported `signature_verified` with the pinned content. Every case ran with a cleared environment, an empty `PATH`, a private home and a work path with a space and Hangul. The result files and logs are
under `/home/syszone/GitLocal/crt-cli-050-linux-x64-public-replay-20261202/` outside the checkouts. This supplements the earlier ad hoc replay of the same bytes
([31/31 and 12/12](ci_acceptance.md#cli-050-production-staging-and-linuxx86_64-cancellation-replay-2026-12-02)), which had no terminal Ctrl-C and no diagnostics or isolation run.

### Cancellation, failure, interrupted install and port build (D6-01)

`replay_cancellation_linux.py run`, all groups: **80/80** (`results.json` `2b7510a1…`), the same number of cases as on Linux/aarch64. It covers `run` canceled by SIGINT to the group, SIGINT, SIGTERM and SIGHUP
(exit 130/130/143/129, program gone) and SIGKILL (the documented limit), first and bound builds blocked at a native compiler stand-in and canceled by SIGINT, SIGTERM and SIGHUP (no recorded process alive, no object file, lock
and binding unchanged, next build succeeds), compile errors in C and C++, `sdk install` interrupted by SIGINT, SIGTERM and SIGKILL, and `port build zlib` canceled during configure, make and compile with every
observed descendant gone, an empty port store, an unchanged binding, a rerun that publishes into the same store, one listed item and a passing `port verify`. Every case first proves that the process it expects to stop was alive.
Ctrl-C typed on a pseudo-terminal (`replay_terminal_cancel_linux.py`): **3/3** (`85b22a4a…`): `run` exits 130 with the program gone, a first build blocked at the compiler exits 130 with the compiler gone and lock and binding
unchanged, and the next build succeeds.

### Missing-input diagnostics (D6-03)

`replay_diagnostics_linux.py` without `--extra-home`: **23/24 with 1 skipped** (`344f3d45…`); with `--extra-home` holding two SDKs: **26/27** (`c5307494…`), the same count as the aarch64 run with an extra home. The two SDKs
in that home are the published one and a **local, unpublished** candidate build (content `13ddf5aeb309…`, installed by archive-digest pin because it carries no signature); it only supplies the second installed SDK for the
several-SDKs cases and is no release evidence. Project Doctor without a selection lists the installed candidates, a named SDK that is not installed says how to install or list, missing and relative tool declarations are refused
by Doctor and `build` (a missing or directory `cc` also says how to correct it), and with `sdk_source` and no network (a namespace in which a direct connection fails) Doctor does not acquire and names both explicit commands. Every case snapshots the project before and after and writes nothing.
**One case fails, as it did on Linux/aarch64:** a relative `cc` in `.sdk.json` says `SDK config cc must be an absolute path` without saying how to correct it. The correction (`0bd5b74`, #67) is on `main` but **not in
the published 0.5.0 archive**, so the published Linux/x86_64 and Linux/aarch64 CLIs keep this wording. It ships with the next CLI release and has no replay on a published archive yet.

### Isolated execution of the archive (D6-02, D6-03)

The extracted archive has 30 files and one executable: ELF64 x86-64, `ET_DYN`, interpreter `/lib64/ld-linux-x86-64.so.2`, no `DT_NEEDED`, `RPATH` or `RUNPATH`; it carries `LICENSE.md`, the `share/licenses` notices for the CRT libc, LLVM
runtimes, curl, mbedTLS, nlohmann-json, xz and zlib, and the dependency recipes and provenance records. `replay_sdk_free_linux.py` ran it in Bubblewrap with `crt-cli`, `crt`, `crt-vscode`, `/usr/lib/llvm-21`, the SDK, inputs, downloads,
the installed-SDK store and the first extraction replaced by empty directories, no network, a cleared environment and an empty `PATH`: **18/18** (`0bca8dcf…`). Controls first prove each hidden path is empty and that the network
is blocked. Then `--version` (`crt-cli 0.5.0`), `--help`, self Doctor without an SDK (C++ runtime, allocation owner, TLS linkage and zlib `pass`, integrity `not_verified`, HTTPS `not_run`), self Doctor with the manifest pin
(`pinned-file-match`), a wrong pin refused, and a first build with no declared tools and no SDK refused with an actionable message. The `execve` audit lists the packaged executable only. aarch64 reports 19 or 20 cases
because the set of hidden folders differs; every product case is present here.

### Limits

Linux/x86_64 on Ubuntu 26.04 (glibc 2.43) only; the Windows exact archives and an older glibc or Raspberry Pi-class host are not covered here. Ctrl-C was typed on a terminal for `run` and for a blocked first build only;
`port build`, `sdk install` and a terminal close were driven with signals. The VS Code task terminate action was not exercised and this host has no VS Code, Node or clangd, so the Linux/x86_64 installed-VSIX row stays
open. The native suites with the SDK that contains the [crt#38](https://github.com/webos21/crt/pull/38) corrections, and the RC1 comparison, were run on Linux/aarch64 only; this replay does not show whether the
Linux/x86_64 result depends on them. The relative-`cc` wording is a known gap of the published archives (above).

## Linux/aarch64 public 0.5.0 archive replay (2026-12-02)

Native Linux/aarch64 (Ubuntu 26.04.1, kernel 7.0.0-44, glibc 2.43, LLVM 21.1.8 from `/usr/lib/llvm-21/bin`, Python 3.14.4 and Bubblewrap/strace as test-host tools).
Inputs are the **published** `v0.5.0+linux.arm64` CLI (archive SHA-256 `789a20e1aa46a50ea3ce0e7037a1eb613f4f45b04d89cf412361d224266956dc`, 5,329,284 bytes; executable SHA-256 `35491c3c8fa3896ed722546dc18841f2942572564e01b40738971f7175df8362`) and the published Dev SDK
`v0.5.0+linux.arm64` (producer `9164d0f`, manifest `91b6b84e…c517`, content `4d8ec73145428ba04cc295b4985129ef3141cd9f0bff7bfed287c1c85e760c15`). All six signatures (CLI archive and sums;
SDK manifest, contract, archive and sums) verify against the pinned publisher key (SPKI `59218576…3fa2`) with `tools/publisher_signature.py`: each call returns `True`, and a copy of the CLI
archive signature with one bit changed returns `False`. The first pass of this check ignored the return value (the function reports a refusal as `False`, not as an exception), so it would have printed
OK for a bad signature; the six results were taken again from the returned values. The archive digest equals the
[compatibility ledger](../compatibility.md#cli-050-release-artifacts-with-the-public-dev-sdk-050-on-five-hosts-2026-12-02); the SDK manifest, archive and contract equal `pins.json`; the SDK was installed with
`sdk install --publisher-key --signature` and reported `signature_verified` with the pinned content. Every case ran with a cleared environment, an empty `PATH`, a private home and a work
path containing a space and Hangul. The probe scripts are test-host tools kept outside the checkout (see Limits).

Producer `9164d0f` contains the signal and `fork()` corrections ([crt#38](https://github.com/webos21/crt/pull/38), merge `9dbabc72`). The CLI `v0.5.0` source is `1c94fe3`, the
cancellation correction `e1fec68` precedes it, and the working tree's product source equals `1c94fe3`.

### Cancellation, failure and interrupted-install replay (D6-01)

`probe_cancel.py` (SHA-256 `94029177…4ea0`), run once from a clean state: **80/80** (result file SHA-256 `0aa8960b…de6c`).

- `run` of a program that never ends: SIGINT sent to the CLI's whole process group (what a terminal's Ctrl-C does), and SIGTERM and SIGHUP sent to the CLI alone, give exit 130, 143 and 129, and the program (pid recorded and alive beforehand)
  is gone afterwards. SIGKILL ends the CLI (`-9`) and the program **keeps running**, the documented limit; the probe stopped it.
- Four builds blocked at the compiler by `slowcc` (a native stand-in for clang that waits while a flag file exists, because the CLI refuses a shell-script compiler (`script/interpreter or non-native tool is unsupported`, reproduced here with a `#!/bin/sh` wrapper); SHA-256 `41f64ef3…155e`): a first C build
  canceled by SIGINT, a first C++ build by SIGTERM, a first C build by SIGHUP and a bound C rebuild by SIGINT exit 130, 143, 129 and 130. Before each signal the wrapper had started and its pid was
  alive; afterwards no recorded process or descendant was alive, no object file existed after the first builds, and `crt.lock` and `.crt/local.json` were byte-identical. The next build succeeded each time.
- A C and a C++ compile error fail the build, preserve the lock and binding, project Doctor passes afterwards and the restored source builds (8 checks).
- `sdk install` interrupted after something appeared in `.staging` by SIGINT, SIGTERM and SIGKILL: the CLI ends with `-2`, `-15` and `-9`, `sdk list` (JSON, `ok` required) is empty, a rerun against the **same** home
  installs (`already_installed: false`, path under that home), exactly one SDK is installed and `.staging` has no entry. (Whether a stale staging directory is removed by the rerun or earlier was not separated.)
- `port build zlib` with the Host Tools `v0.1.0-hosttools.20261116.linux-aarch64.1` (archive digest, `.sig` verified with the pinned key, manifest `2ea7bff5…b3c2`) and the pinned zlib source: canceled during
  configure (SIGINT, `mksh` observed), during make (SIGTERM, SIGHUP, SIGINT, `make` or `clang,make,sh` observed) and during compile (SIGINT, SIGTERM, SIGHUP, `clang` observed) exits 130, 143 or 129 as expected,
  every observed descendant is gone, `port list` (JSON, `ok` required) is empty, the binding is unchanged, the rerun publishes into the same store, the store lists exactly that item and `port verify` passes (42 checks).

- **Ctrl-C typed on a pseudo-terminal** (`probe_pty.py`, SHA-256 `fc7a9c64…d3dc`, **3/3**, result `0e02e4c1…b644`): the CLI runs on a controlling terminal and the harness writes the byte `0x03` to the terminal
  master, so the terminal's line discipline delivers SIGINT to the foreground group (the terminal echoed `^C` in both cases). `crt-cli run` of a program that never ends exits 130 and the program, alive before the
  keystroke, is gone; a first build blocked at the compiler by `slowcc` exits 130, the compiler (alive before) is gone and `crt.lock` and `.crt/local.json` are unchanged; the next build succeeds. A first run of this
  probe reported two failures because the harness treated the terminal's EIO as a timeout (wait status 33280 is a normal exit with code 130); it was fixed and the earlier result is kept as `out-pty-r1-eio-treated-as-timeout`.

### Does the Linux result depend on crt#38? (D6-01)

The same CLI executable and the same probes were run against the **RC1** SDK (`v0.5.0-rc.1`, producer `dc092e49`, which does not contain the correction; content
`bb013e9de95fece2a4b36a7994c25fb40338d99a1f1417e55fcd2cb974a01ae9`, installed from the local candidate by hash pin because it carries no signature). The run/build/diagnostic/port groups pass **65/65**
(the install group needs a signed release and was not run); of the 65 cases that both runs have, none differs in outcome and every exit code is equal. One case differs in the set of descendants
observed at signal time (SIGHUP during make: `clang,make,sh` against `make,sh`), a timing difference with the same outcome. The result file SHA-256 is `db9cbb3f…a24e`.

`src/main/process.cpp` explains why: the CLI does not raise the signal again (comment at line 19) but ends with `_exit(128 + number)` and delivers signals to children with `kill(-pid, number)`; the
correction concerns `raise()`/`kill()` of the **calling** process. The measured equality and that source fact support "this CLI's cancellation does not depend on crt#38 on Linux/aarch64". They do **not** show
what `raise()`, `abort()` or `fork()` do on Linux with and without the correction, which this replay never exercised.

### Native suites with the corrected SDK (D6-01)

A clean `git archive` of `1c94fe3` bound with `configure --sdk-root … --sdk-contract …` (contract digest `07b8e397…3380` equals the pin) built with 22 commands (62 s) and passed `crt-cli test` for
**native-test 993** (261 s), **archive-test 221**, **sdk-store-test 114** and **port-recipe-test 147**. The RC1 SDK passed the same four with the same counts (993, 221, 114, 147). A first attempt bound
the project with `--sdk <id>` and `native-test` stopped in `projects/cxx` with `key 'sdk_root' not found`: that suite reads `sdk_root` and `sdk_contract` from the project binding, which an
installed-store selection does not write. That is a test-setup requirement, not a product defect (CI binds the same way); the result is kept as `suites-r1-sdk-id-binding`. The executable built here
differs in bytes from the published one; the cause was not isolated.

### Missing-input diagnostics and SDK-free execution (D6-03)

`probe_diag.py` (SHA-256 `ef54f8e1…8154`): **25/26** (result `1add676d…25d5`). Each case snapshots every file of the project (size and SHA-256) before and after, so "writes nothing" is measured.
Project Doctor with an installed SDK and valid tools reports `first_build_inputs: pass`, `manifest_sdk_tool_binding: not_bound`, `compile_link_run: not_run` and a `next_step`. With `sdk_source` and **no
network** (a network namespace in which a direct connection was shown to fail) it does not acquire, names both `crt-cli build` and `crt-cli sdk acquire`, and writes nothing. Missing tool declarations, a relative,
a missing and a directory `cc`, several installed SDKs without a selection (candidates listed), and a named SDK that is not installed are refused by Doctor and `build` and write nothing. A failed first
build leaves no `.crt` binding and an `unresolved` lock. **One case fails and is kept as a finding:** a relative `cc` in `.sdk.json` gives `SDK config cc must be an absolute path` from both Doctor and `build`,
which names the input and the problem but not how to correct it (every other input error says to correct, install or specify). Also observed, not asserted: a missing tool path message carries the library text
`filesystem error: in canonical: No such file or directory`, and a file that is not a compiler (`/usr/bin/true`) gives `compiler did not produce output`, which names no input.

`isolated_run.py` (SHA-256 `f0680ade…936e`) ran the extracted archive (30 files, one executable, no `DT_NEEDED`/`RPATH`/`RUNPATH`, interpreter `/lib/ld-linux-aarch64.so.1`, package manifest
`8066ff9db852ced8461738090e1fc5fe43462263364f7981127ca7eb12e7149f`) in Bubblewrap with `crt-cli`, `crt`, `crt-vscode`, the RC1 evidence tree, `/usr/lib/llvm-21`, the SDK, inputs, sources and installed-SDK store replaced by empty directories, no
network, a cleared environment and an empty `PATH`. Controls first prove each hidden path is empty and that a direct connection is blocked. Then `--version` (`crt-cli 0.5.0`), `--help`, self Doctor
(C++ runtime, allocation owner, TLS linkage and zlib `pass`, integrity `not_verified`, HTTPS `not_run`), self Doctor with the manifest pin (`pinned-file-match`), a wrong pin refused, and a first build with no
declared tools refused with an actionable message: **20/20** (result `a7bac43d…7ad9`). The `execve` audit lists the packaged executable only. A first run of this audit failed because `strace` writes the
Hangul in the path as octal escapes; the comparison was corrected and the earlier result is kept as `log-r1-strace-octal-escape-mismatch`.

### Harness errors found on the way (all in the probes, none in the product)

The C++ cancellation case ran with the wrapper on the C compiler, so no compiler was running when the signal was sent; the pre-signal check refused it. The install rerun used a different home from the
interrupted install, so it reported `already_installed` and left the interrupted home with a stale staging entry and an empty list; fixed and the earlier result kept. `port build` reuse was
judged by a `store` key the output does not have, which made the check vacuously true; it now compares the `item` path. A `pgrep -f` count of one was this shell's own command line. A shell-quoting mistake
in a comparison produced `unsupported option` errors for both commands; they were not evidence and were redone.

### Limits

Linux/aarch64 on Ubuntu 26.04 (glibc 2.43) only. Ctrl-C was typed on a pseudo-terminal for `run` and for a blocked first build only; the other cases send the signals directly (SIGINT to the group, SIGTERM, SIGHUP, SIGKILL), and `port build`, `sdk install`
and a terminal close were not driven through a terminal. The VS Code task terminate action was not exercised. Windows is not covered (no process signals from the CRT PAL). The probe scripts, `slowcc` and the retained
receipts are test-host tools under `/home/cmjo/GitLocal/crt-cli-d6-linux-arm64-20261202/` and are **not** in this repository; they hard-code this host's paths. The RC1 comparison is two SDK builds,
not an isolated bisection of the correction. The Linux/x86_64 archive, the other hosts' missing-input diagnostics and the VSIX rows are not part of this record.


## Windows/x64 public 0.5.0 archive replay (2026-12-02)

The exact published `v0.5.0+windows.x64` archive was replayed natively on Windows 11 Pro 10.0.26100 x64 (LLVM 22.1.8 and Windows SDK import libraries `10.0.26100.0/um/x64` for the diagnostics) for **D6-03**, and for the
Windows/x64 part of **D6-02**. Scope: SDK-free execution and missing-input diagnostics. Cancellation, interrupted-install and terminal Ctrl-C (D6-01) are **not** part of this record: Windows has no process signals from the CRT PAL.

### Inputs

`tools/replay_lifecycle_windows.py prepare` (shared preparation in `replay_lifecycle_common.py`, now with a `win-x64` host) downloads the release and authenticates it before anything runs: the signed `SHA256SUMS-windows-x86_64` and the archive each verify
under the pinned publisher key (SPKI `59218576...3fa2`), and the archive digest equals the signed entry. Archive `crt-cli-0.5.0-windows-x86_64.tar.xz`, 5,741,088 bytes, SHA-256 `d2216728...fc0e`; executable `319c50d9...9414` (30 files, one executable, no DLL).
The pinned signed Dev SDK `v0.5.0` (content `e7c941e9...c774`, manifest `d9c038ce...6ca7`) is installed into a private home by the published CLI with `sdk install --publisher-key --signature`, which reports `signature_verified`.

### SDK-free execution (D6-02, D6-03): 16/16

Every call of the packaged executable ran through CRT's `crt_windows_trace`: a restricted token naming a per-run SID, an empty `PATH`, redirected stdio and a job object that records every process the call starts. The extracted package and an empty home are in a directory private to that SID.
A native probe (`probe.exe`, SHA-256 `9aa2dd34...9d5e`, built with a CRT SDK) proves the four named roots unreadable under the same SID (the CRT checkout, the CLI `src/` and `.github/` directories, and the whole prepared work tree with the downloaded archives, the SDK and the installed store); the same probe reports the private home as readable, so
its "denied" is not vacuous. Results: `--version` prints `crt-cli 0.5.0`; `--help` lists the commands; self Doctor passes the C++ runtime, allocation, TLS linkage, zlib and narrow-encoding checks, with integrity `not_verified` and HTTPS `not_run`; with the manifest pin the resources pass and the executable is
`pinned-file-match`, and a wrong pin is refused with its own message; a first build with no declared tools and no SDK is refused with a message that names `--cc` and says it must be absolute. The process record shows only the packaged executable and `conhost.exe`, and LLVM was never started. The PE imports only
`kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll` (read by `llvm-readobj` outside the sandbox). `results.json` SHA-256 `1aaaf20d...a443f`.

**Not claimed.** Windows has no network namespace and no read-only root, so network denial is not claimed (the process record and the absence of any download are the evidence, not a blocked connection). LLVM under Program Files cannot be hidden by this isolation; it is kept off `PATH` and its non-execution is checked in the process record.

### Missing-input diagnostics (D6-03)

`replay_lifecycle_windows.py diagnostics` runs the Linux case list with a cleared environment against the installed SDK and `os_sdk` and snapshots the project tree (every file, size and digest) before and after each case, so "writes nothing" is measured. **Windows needs one more input than Linux:** the OS SDK import-library
directory (`os_sdk` in `.sdk.json`, `--os-sdk` or `CRT_WINDOWS_SDK_LIBPATH`). Four cases cover it, the counterpart of the macOS OS SDK diagnostics.

| Executable | Result |
| --- | --- |
| Published archive executable `319c50d9...9414`, two SDKs in the store | **40/42**, 1 note (network denial not claimed), `results.json` `b849be73...f3f3` |
| Current source `ff891ce`, built by the published CLI against the signed SDK (22 commands executed) with the same inputs, executable `9e1374cd...e010` | **42/42**, `results.json` `5ed42de6...9391` |

All cases check the message for the input it names and, separately, for how to correct it, and Doctor and `build` are given the same input: no tool declarations, a relative `cc`, a `cc` that does not exist, a `cc` that is a directory, no OS SDK declaration ("no Windows SDK import-library directory is configured; install the Windows SDK and pass its
Lib/<version>/um/<arch> directory via --os-sdk or CRT_WINDOWS_SDK_LIBPATH"), a relative `os_sdk`, an `os_sdk` that does not exist ("the OS SDK must be an absolute directory ... install the Windows SDK ..."), an `os_sdk` without `kernel32.lib` ("Windows SDK directory lacks kernel32.lib ..."), `sdk_source` with no installed SDK
(Doctor does not acquire and names both `crt-cli build` and `crt-cli sdk acquire`; no connection or resolution error, nothing written), a named SDK that is not installed (says how to install or list), and two installed SDKs with no selection (lists both candidates). Every refusal writes nothing.

**The two failures of the published archive are the same gap as on Linux:** a relative `cc` (and here also a relative `os_sdk`) in `.sdk.json` is refused with `SDK config cc must be an absolute path` and without how to correct it. Current source (`0bd5b74`, #67) names the file, the key and the value and says what to change for every path key including
`os_sdk`; the 42/42 run is the Windows evidence. The correction is in the next release, not in the published `0.5.0` archives.

### Harness errors found on the way (all in the probe, none in the product)

The first diagnostics run used `.sdk.json` without `os_sdk`; every valid-tools case then reported the missing OS SDK, which is the correct product behavior and not evidence for those cases (the attempt is retained). A project name made from a case label that ended in `kernel32.lib` made `crt-cli new` refuse the name; the labels are now reduced to letters
and digits. Three expected phrases were adjusted to the messages the CLI actually gives once those messages were read (they name the input and the corrective step). The first SDK-free run had no positive control for the probe; one was added and the run repeated. Earlier attempts are retained in `out/windows-d6-03-20261202/`.

### Limits

Windows/x64 only; Windows/arm64 has its [own record](#windowsarm64-public-050-archive-replay-2026-12-02). The diagnostics ran unrestricted with a cleared environment (the isolation above is for SDK-free execution). The `.sdk.json` cases call the CLI directly; the editor is not involved. The probe is a retained binary built with an earlier CRT SDK, recorded by digest. No network namespace; see above. The harness is `tools/replay_lifecycle_windows.py`; raw receipts are in
the ignored `out/windows-d6-03-20261202/`.

## Windows/arm64 public 0.5.0 archive replay (2026-12-02)

The exact published `v0.5.0+windows.arm64` archive (published 2026-12-02 00:33:24 GMT, tag at `1c94fe350906eb0cf8ed161c10250d3aca0c5a8a`) was replayed natively on Windows 11 Pro 10.0.26300 arm64 (LLVM 22.1.8, the native ARM64 build, and the Windows SDK import
libraries `10.0.28000.0/um/arm64` for the diagnostics) for **D6-03**, and for the Windows/arm64 part of **D6-02**. Scope: SDK-free execution and missing-input diagnostics, as in the [Windows/x64 record](#windowsx64-public-050-archive-replay-2026-12-02).
Cancellation, interrupted-install and terminal Ctrl-C (D6-01) are **not** part of this record: Windows has no process signals from the CRT PAL.

### Inputs

The replay tool and its shared preparation refused this host (`win-x64` was the only Windows host), so `replay_lifecycle_common.py` gained a `win-arm64` host (asset `crt-cli-0.5.0-windows-aarch64.tar.xz`, checksum file `SHA256SUMS-windows-aarch64`, tag `v0.5.0+windows.arm64`) and a unit test for its names;
nothing else in the tool was architecture-specific. `replay_lifecycle_windows.py prepare` downloaded the release and authenticated it before anything ran: the signed `SHA256SUMS-windows-aarch64` and the archive each verify under the pinned publisher key (SPKI `59218576...3fa2`), and the archive digest
equals the signed entry. Archive 5,510,024 bytes, SHA-256 `f35b4f625860ac6a203cf49b1990cd24cdb8da8a80a953218aa21f60e408f749`; executable `d92c0c55854a1fb2228942cf8869e996314976cb690f13f218626168a03f280f`, an ARM64 PE (`IMAGE_FILE_MACHINE_ARM64`, 0xAA64; 30 files, one
executable, no DLL). The pinned signed Dev SDK `v0.5.0` (content `cf220f9b80cfc03a5eb59d9504d977bf61c92acdb008655c3869b3b423eab558`, manifest `9c7a6b57690bfeee2ffe924477bb4ba393746f8b39be85889d0a3f4183620535`) was installed into a private home by the published CLI with `sdk install
--publisher-key --signature`, which reports `signature_verified`.

### SDK-free execution (D6-02, D6-03): 16/16

The same 16 cases as on Windows/x64, with every call of the packaged executable run through CRT's `crt_windows_trace` (a restricted token naming a per-run SID, an empty `PATH`, redirected stdio and a job object that records every process the call starts), the extracted package and an empty home private to that SID,
and four named roots (the prepared work tree with the downloaded archives, the SDK and the installed store; the CRT checkout; the CLI `src/` and `.github/`) proven unreadable by a native ARM64 probe (SHA-256 `18f7d3b6a4ddd9bb4193da937efc304bc3fa4bc5f658b96de12343058e50d18f`, a retained binary built with an earlier CRT SDK) that also reports a readable
root as readable, so its "denied" is not vacuous. `--version` prints `crt-cli 0.5.0`; `--help` lists the commands; self Doctor passes the C++ runtime, allocation, TLS linkage, zlib and narrow-encoding checks, with integrity `not_verified` and HTTPS `not_run`; with the manifest pin the resources pass and the executable is `pinned-file-match`, a wrong pin is refused with its own message,
and a first build with no declared tools and no SDK is refused with a message that names `--cc` and says it must be absolute. The process record shows only the packaged executable, the probe and `conhost.exe`; LLVM was never started. The PE imports only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`. `results.json` SHA-256 `d2029e40...12ab`.

**Not claimed.** Windows has no network namespace and no read-only root, so network denial is not claimed, and LLVM under Program Files cannot be hidden by this isolation (it is kept off `PATH` and its non-execution is read from the process record).

### Missing-input diagnostics (D6-03)

`replay_lifecycle_windows.py diagnostics` ran the same case list as on Windows/x64 with a cleared environment against the installed SDK and the `um/arm64` OS SDK directory, snapshotting the project tree before and after each case, with a second home holding two installed SDKs (`v0.0.1-preview.20261118.windows.arm64.1` and `v0.5.0`, both installed
with `signature_verified`) for the "several SDKs and no selection" case.

| Executable | Result |
| --- | --- |
| Published archive executable `d92c0c55...280f` | **40/42**, 1 note (network denial not claimed), `results.json` `6746d4f9...91e7` |
| Current source `6dd923a`, built by the published CLI against the signed SDK (22 commands executed), executable `c37d802c...6d34` | **42/42**, `results.json` `89e03841...f87a` |

The two failures of the published archive are the same gap as on Linux and Windows/x64: a relative `cc` or a relative `os_sdk` in `.sdk.json` is refused with `SDK config cc must be an absolute path` (and the same for `os_sdk`) but without how to correct it. Current source names the file, the key and the value and says what to change; the 42/42 run is the Windows/arm64 evidence.
The correction is in the next release, not in the published `0.5.0` archives. Every other case passes: no tool declarations, a `cc` that does not exist or is a directory, no OS SDK declaration, an `os_sdk` that does not exist or lacks `kernel32.lib`, `sdk_source` with no installed SDK (Doctor does not acquire), a named SDK that is not installed, and two installed SDKs with no selection;
each refusal writes nothing.

### Limits

Windows/arm64 only. No attempt failed and none is retained. The diagnostics ran unrestricted with a cleared environment (the isolation above is for SDK-free execution). The `.sdk.json` cases call the CLI directly; the editor is not involved. The probe is a retained binary, recorded by digest. No network namespace. The "current source" run uses a build of `main`, not a published artifact.
Receipts are in the ignored local directories `cw/l1` (prepared tree), `cw/l1-sdkfree`, `cw/l1-diag` and `cw/l1-diag-cur`.

## Linux/aarch64 Dev SDK 0.6.0 replay (2026-12-10)

Ubuntu 26.04 Linux/aarch64, LLVM 21.1.8, in a fresh work tree prepared by `tools/replay_cancellation_linux.py prepare` from the repository pins at `b5f77e3`.
The SDK is the signed public `v0.6.0+linux.arm64` (content `eaa0f9a61d8fe542aac80f8b42cf660d47631c74b930b067b5e5b422272498a0`), Host Tools `20261116.linux-aarch64.1`, zlib 1.4.
No CLI 0.6.0 exists: the source version is 0.5.0, and two CLI inputs were exercised separately.

| CLI input | Cancellation | Terminal Ctrl-C | Diagnostics | SDK-free execution |
| --- | --- | --- | --- | --- |
| Published 0.5.0 (archive `789a20e1…56dc`) | 47/60 | 3/3 | 23/24, 1 skipped | 17/17 |
| Source `b5f77e3`, built by the hosted-CI driver (executable `d388cc95…a5f`) | 80/80 | 3/3 | 24/24, 1 skipped | 17/17 |

All 13 failures of the published archive are `port build zlib` cases: it refuses SDK 0.6.0's zlib 1.4 recipe (`recipe digest ... is not in the reviewed adapter table`),
the [documented unsupported pair](../compatibility.md#dev-sdk-060-adoption-exercised-combinations-d7-02-2026-12-10), so those cases never started a build. The other 38 cancellation cases pass.
Its one diagnostics failure is the relative `cc` message that the source corrected in [#67](https://github.com/webos21/crt-cli/pull/67). The source build passes both.

Source CLI: `ci_bootstrap.py` reports `CI PASS (linux-arm64)` (stage 1 builds the sources, native suites 1041, 221, 114, 156, 389 and 9 checks, stage 2 cold 22 executed, ELF audit with no imports),
and `ci_integration.py ports` passes all five native port suites. Not covered: Windows cancellation, other hosts, a published CLI that supports zlib 1.4.
Evidence is in `/home/cmjo/GitLocal/crt-cli-d7-linux-arm64-20261210/`.

## macOS/arm64 Dev SDK 0.6.0 replay (2026-12-10)

macOS 27.2.1, Xcode 27.2, Apple clang 21.0.0 (`clang-2100.4.1.1`). The SDK is the signed public `v0.6.0+macos.arm64`
(content `0a60afc9e65b0ab7e1d953ebfb247b7e4eccf435ea23b6f1b5eeaea89dd7ff32`), Host Tools
`20261119.macos-aarch64.1`, zlib 1.4. As on Linux/aarch64, there is no CLI 0.6.0 and two CLI inputs ran separately.

| CLI input | C/C++ workflow | Cancellation, install recovery, diagnostics | Terminal Ctrl-C, offline Doctor | zlib 1.4 port |
| --- | --- | --- | --- | --- |
| Published 0.5.0 (archive `ff3cceb9…242b`) | Pass | 19/19 | 2/2 | Refused (documented unsupported pair) |
| Source `a3a2145` (stage 2 `7f2c5778…9229`) | Pass | 19/19 | 2/2 | Publish, cancel, verify and reuse pass |

Published: `ci_release.py verify --production` checks the re-downloaded archive, runs the SDK-free version and pinned
self Doctor, refuses a wrong resource pin, acquires the SDK with `publisher_authentication: signature_verified` and
builds, tests, runs and warm-reuses the C and C++ projects. All three `port build zlib` probes stop at
`recipe digest ... is not in the reviewed adapter table` before a build starts.

Source: `ci_bootstrap.py` reports `CI PASS (macos-arm64)` with native suites 1093, 221, 114, 9, 156 and 425 checks.
Stage 1 and stage 2 differ byte-wise; the driver's functional checks pass. `ci_integration.py ports` passes all five
native port suites (40, 105, 41, 33 and 81 checks) with a pinned test-host Python 3.15 oracle. SIGINT during zlib
configure and SIGTERM/SIGHUP during make return 130/143/129 and leave the lock, binding and empty port list. The
rerun publishes `6b912e6d2bf62ab321dadf2cb251bcb4dfa3287b2163aff9546be938912310ce`; `port verify` passes and the next
build reuses it.

The probes are the macOS scripts of the 0.5.0 replay, with the SDK file names and manifest digest changed and the
bound-rebuild cache assertion folded in. They are not the Linux replay tools, so the counts do not compare with the
Linux table. The first published run failed its three install probes because the toolchain contract had not been
downloaded beside the archive; it is retained and the rerun used a fresh directory. The port script's own recovery
case read `port list` entries as objects and failed after the three cancellations passed; `port-recovery.py` then
verified publish, list, verify and reuse. The isolated Seatbelt package replay was not repeated because the published
bytes are unchanged. Evidence is in `out/acceptance-060-macos-20261210/`.

## Windows/x64 Dev SDK 0.6.0 replay (2026-12-10)

Windows 11 Pro 10.0.26100 x64, LLVM 22.1.8, Windows SDK import libraries `10.0.26100.0/um/x64`. The SDK is the signed public `v0.6.0+windows.x64`
(content `51dcee3de97b73ecb314d3ff0b15baee7599de7dc005ce84adce60fc27da4461`, manifest `5615fb81...a824`), Host Tools `20261119.windows-x86_64.1` (manifest `cd6cb75e...7e00`), zlib 1.4 (`02dd1597...a584`).
As on Linux/aarch64 and macOS/arm64, there is no CLI 0.6.0 and two CLI inputs ran separately.

### Published CLI 0.5.0 (D7-02)

| Replay | Result |
| --- | --- |
| `ci_release.py verify --production` on the re-downloaded archive `d2216728...fc0e` | Pass: SDK-free version and pinned self Doctor, wrong resource pin refused, `sdk acquire` with `signature_verified`, C and C++ build (3 commands), test, run and warm reuse (0 executed, 3 reused); PE imports `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll` only |
| SDK-free execution under a restricted token (`replay_lifecycle_windows.py sdk-free`) | 16/16 (`results.json` `d62508c3...7ce60`) |
| Missing-input diagnostics (`diagnostics`) | 37/39, and 40/42 with two installed SDKs; the two failures are the relative-path wording of the published archive (corrected in source, [#67](https://github.com/webos21/crt-cli/pull/67)) |
| Install, tamper, interruption, recovery and concurrency (`replay_sdk_install_windows.py`) | 101/101 (`result.json` `0a1363ea...361ae`) |
| `port build zlib` | Refused before a build starts: `recipe digest 0de5e398... is not in the reviewed adapter table`; the port store stays empty (the documented unsupported pair) |

The installer driver first reported 99/101: it required an empty `.locks` directory, but the store keeps a `<content>.lock` file after use by design (since `6d335c3`; [D2-05](../../TODO.md)). The driver now accepts only lock files there (a lock directory or other entry still fails), and the earlier run is retained.

### Source CLI and Windows cancellation (CRT SDK-04)

The published 0.5.0 CLI built current source `c9f0db4` against the signed SDK 0.6.0 (`crt-cli.exe` `8cc51c66...1d81`). `tools/replay_cancellation_windows.py` drives it with two test tools:
`tools/native/windows_signal_sender.c`, a CRT program built with the same SDK that spawns `crt-cli.exe`, waits until the job is running and sends one signal (the only way another process can signal it on Windows), and
`tools/native/slow_compiler_windows.c`, a native stand-in for clang that waits during a compile. A case passes only if `crt-cli` exits 143, processes of the job were seen before the signal and none is left, and the project state is unchanged. **36/36** (`results.json` `d20ce465...c312`):

| Running job at the signal | Cases | Time from `SIGTERM` to exit |
| --- | --- | --- |
| `run` of a C or C++ program built with SDK 0.6.0 (default action) | 2 | 32-33 ms: the program takes the signal itself |
| `run` of a C program that ignores `SIGTERM` | 1 | 2.3 s: group `SIGKILL` after the 2 s grace |
| `shell` jobs: a command, nested shells, a `trap` on `TERM`, a tree ignoring it | 4 | 2.2-2.5 s: after the grace; the `trap` handler did not run |
| `build` canceled while compiling (C and C++, first and rebuild), no object file left, next build succeeds | 4 | 2.4-3.0 s: the compiler is native and takes no `SIGTERM` |
| `port build zlib` canceled during configure and during make; nothing published, rerun publishes, `port verify` passes | 2 | 2.6 s (configure), 0.7 s (make) |

The remaining checks are preparation builds, unchanged-state and recovery assertions. The Host Tools shells (`20261119`) predate CRT signal delivery: a direct `kill()` to them returns `ENOSYS`, so `crt-cli` ends them only by the group `SIGKILL`; a shell job's own `trap` therefore never runs.

**What does not work (observations, not passes).**

- **Console Ctrl-C leaves the job running.** With a positive control in the same console (a `ping.exe` that Ctrl-C ended with `0xC000013A`), `crt-cli.exe` was ended by Ctrl-C with the same status and the job's processes stayed: `mksh.exe` and `sleep` for a `shell` job, and the program for `run`.
  CRT does not deliver console signals ([SIG-03](https://github.com/webos21/crt/blob/main/docs/design/windows_process_signals.md)), the default handler ends only the process, and the job runs in its own process group. **Do not describe Windows as supporting Ctrl-C cancellation.**
- `SIGINT`, `SIGHUP` and `SIGQUIT` from another process fail with `ENOSYS`; only `SIGTERM` and `SIGKILL` can be sent.
- `SIGKILL` of `crt-cli` alone was not exercised here.

### Evidence and limits

Windows/x64 only; Windows/arm64 has its [own record](#windowsarm64-dev-sdk-060-replay-2026-12-11). The sender is a CRT parent of `crt-cli`: nothing here shows what an editor, a terminal or a task runner does on Windows (VS Code's task termination was not exercised). Liveness is judged by process image paths in directories the run owns. The CLI under test is a source build, not a release.
Evidence is in the ignored `out/windows-x64-sdk060-20261210/`, including the earlier driver attempts (a make-phase case that reused the item the configure case had published, and a console observation without a working control).

## Windows/arm64 Dev SDK 0.6.0 replay (2026-12-11)

The Windows/arm64 counterpart of the [Windows/x64 replay](#windowsx64-dev-sdk-060-replay-2026-12-10), run natively on Windows 11 Pro 10.0.26300 arm64 with LLVM 22.1.8 (the native ARM64 build) and the Windows SDK import libraries `10.0.28000.0/um/arm64`. The SDK is the signed public
`v0.6.0+windows.arm64` (content `6edf33f78239f4333a4a3c93a9737e8898421a936cb2eb142d2ad68addb5becf`, manifest `90b01b5e...2fd1`), Host Tools `20261119.windows-aarch64.1` (manifest `6f7225ac...b6f1`), zlib 1.4 (`02dd1597...a584`). As on the other hosts, there is no CLI 0.6.0
and two CLI inputs ran separately.

### Published CLI 0.5.0 (D7-02)

| Replay | Result |
| --- | --- |
| `ci_release.py verify --production` on the re-downloaded archive `f35b4f62...f749` (archive and checksum signatures also verified with the pinned key) | Pass: SDK-free version and pinned self Doctor, wrong resource pin refused, `sdk acquire` with `signature_verified`, C and C++ build (3 commands), test, run and warm reuse (0 executed, 3 reused); PE imports `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll` only |
| SDK-free execution under a restricted token (`replay_lifecycle_windows.py sdk-free`) | 16/16 (`results.json` `1484da8d...8738`) |
| Missing-input diagnostics (`diagnostics`) | 37/39, and 40/42 with two installed SDKs (0.6.0 and 0.5.0); the two failures are the relative-path wording of the published archive (corrected in source, [#67](https://github.com/webos21/crt-cli/pull/67)) |
| Install, tamper, interruption, recovery and concurrency (`replay_sdk_install_windows.py`) | 101/101 (`result.json` `99be8ad2...6f08`) |
| `port build zlib` | Refused before a build starts: `recipe digest 0de5e398... is not in the reviewed adapter table`; the port store stays empty and the project lock unchanged (the documented unsupported pair) |

The boundary probe (`adbcd22b...ea6e`) was compiled with the SDK under test from the source in CRT's `replay_cli_contract_windows.py`.

### Source CLI and Windows cancellation (CRT SDK-04)

The published 0.5.0 CLI built current source `4be50c0` against the signed SDK 0.6.0 (22 commands executed; `crt-cli.exe` `464f24cd...22db`). `tools/replay_cancellation_windows.py` drives it with the CRT signal sender built with the same SDK (`9e37f741...ce26`) and the native
stand-in compiler (`1d9672a4...55d3`). **36/36** (`results.json` `072364c7...389f`), all job processes gone and project state unchanged:

| Running job at the signal | Cases | Time from `SIGTERM` to exit |
| --- | --- | --- |
| `run` of a C or C++ program built with SDK 0.6.0 (default action) | 2 | 31-32 ms: the program takes the signal itself |
| `run` of a C program that ignores `SIGTERM` | 1 | 2.8 s: group `SIGKILL` after the 2 s grace |
| `shell` jobs: a command, nested shells, a `trap` on `TERM`, a tree ignoring it | 4 | 2.6-2.9 s: after the grace; the `trap` handler did not run |
| `build` canceled while compiling (C and C++, first and rebuild), no object file left, next build succeeds | 4 | 2.1-2.9 s: the compiler is native and takes no `SIGTERM` |
| `port build zlib` canceled during configure and during make; nothing published, rerun publishes, `port verify` passes | 2 | 2.2 s (configure), 2.8 s (make) |

**What does not work (observations, not passes).** The same as on x64: **console Ctrl-C leaves the job running** (with the positive control `ping.exe` ended by `0xC000013A` in the same console, `crt-cli.exe` ended the same way while `mksh.exe` and `sleep`, or the running program, stayed);
`SIGINT`, `SIGHUP` and `SIGQUIT` from another process fail with `ENOSYS`; a `shell` job's own `trap` never runs because the Host Tools `20261119` shells take no signal; `SIGKILL` of `crt-cli` alone was not exercised. **Do not describe Windows as supporting Ctrl-C cancellation.**

### Harness note and limits

This host's MSVC Build Tools carry no arm64 C runtime libraries (no `libcmt.lib`), so the stand-in compiler, which the x64 replay built with the default runtime, was built from the unchanged `tools/native/slow_compiler_windows.c` with the new startup in `tools/native/windows_start_nocrt.c` against the Universal CRT (the build
command is in that file). It is a native ARM64 PE, and its pass-through, exit-code propagation, hold/alive behavior and release were checked before the replay. It is a test tool, not a product input.

Windows/arm64 only. The sender is a CRT parent of `crt-cli`: nothing here shows what an editor, a terminal or a task runner does on Windows (VS Code's task termination was not exercised). Liveness is judged by process image paths in directories the run owns. The CLI under test is a source build, not a release.
Evidence is kept outside the repository (`cw/m1`, `cw/m2*`, `cw/m3-inst`, `cw/m4`, `cw/cx-out`).
