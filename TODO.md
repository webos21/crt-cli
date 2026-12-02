# TODO: CRT-CLI Work Queue

This file owns the concise, ordered implementation queue. Design and dependency
order belong to [the CLI design](docs/design/crt_cli.md); measured evidence
belongs to [acceptance](docs/acceptance/bootstrap_acceptance.md). Completed
work is checked off here and recorded in [HISTORY](HISTORY.md).

## Notice

- When the same task ID appears in In Progress and Planned, record the
  verification in HISTORY and link it from both entries in the same update.
  Check both entries together once the evidence satisfies both scopes. If only
  the release scope passes, check the In Progress entry and keep the follow-up
  open with a link to the release evidence.
- Follow [AGENTS.md](AGENTS.md). Implement one bounded, authorized increment at
  a time; this queue is not permission to execute the entire roadmap.
- In Progress identifies the current focus, not a claim that all its tasks are
  already being implemented. Update it before changing focus.
- Keep commands, measurements, failures, and per-host outcomes in their owning
  guide/acceptance/history document rather than duplicating them here.
- Check an item (`[x]`) when its work is done and validated, and record the
  outcome in HISTORY and the owning acceptance document. Checked items stay
  until every item of their section is complete; the section is then deleted
  only when the user asks. Never delete checked or unchecked items on your own.
- Do not update or create STATUS as a routine documentation step; do so only
  when explicitly requested. Keep the root README user-facing.
- Do not claim that a design, fixture, compile-only result, skipped test, or
  development SDK constitutes native runtime or release acceptance.

Task IDs are scoped to their topic heading. Refer to the repository and topic
when a prefix such as `P1` or `V1` appears under multiple headings.

## Done

See [`HISTORY.md`](HISTORY.md) for the full, dated, reverse-chronological
record of completed work. This section stays empty in `TODO.md` itself. Finished
top-level work moves to `HISTORY.md`; terse checked prerequisite gates may remain
under an active tranche only to make its execution order legible.

<!-- Keep the anchors used by existing documentation links. -->
<a name="p0---minimal-public-editor-api-d7-slice-coordinated-with-d5d6"></a>
<a name="p1---producer-correctness-handoff-and-first-user-workflow-d5"></a>

[P0 editor API](HISTORY.md#close-the-minimal-public-editor-api-p0) ·
[P1 first-user workflow](HISTORY.md#close-the-first-user-workflow-p1).

## In Progress

### Release 0.5.0 - Standalone CLI

Use the existing five native SDK/CLI target pairs. Publish only host pairs
qualified on the final artifacts. Reuse the completed
[Editor API 1](HISTORY.md#close-the-minimal-public-editor-api-p0),
[first-user workflow](HISTORY.md#close-the-first-user-workflow-p1) and
[sign-before-publishing](docs/acceptance/ci_acceptance.md#hosted-sign-before-publishing-gate-2026-11-25)
evidence as baselines.

The checkboxes below cover 0.5.0. Items with the same ID in Planned
cover the follow-up scope. R05 numbers link the release work across repositories.

#### D5 - First application workflow

- [x] **D5-01** (R05-03) With the candidate CLI, explicitly acquire the signed
  Dev SDK, build, test and run fresh C and C++ projects, and verify warm reuse.
  Replay the existing D3 port path with the selected Host Tools.
  [Project lifecycle acceptance](docs/acceptance/lifecycle_acceptance.md#d2d5---project-sdk-and-creation).
  - [x] Exercise C/C++ compile policy, native outputs and warm reuse with
    locally installed RC1 SDKs on all five host pairs. The producer records
    identify the CLI used in each replay. The Linux and macOS compile-policy
    RC1 runs used signed Preview CLIs. See the
    [RC evidence index](HISTORY.md#record-the-completed-050-standalone-cli-candidate-checks).
  - [x] Replay signed Host Tools and zlib D3 with RC1 CLI builds on all
    five host pairs. The same [RC evidence index](HISTORY.md#record-the-completed-050-standalone-cli-candidate-checks)
    links each scope, including the Linux/x86_64 17-gate replay.
  - [x] Repeat the macOS C/C++ handoff, C provider and compile-policy checks
    with the RC1 CLI and [superseding RC2 SDK](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#macos-150-deployment-target-2026-11-26).
  - [x] Exercise HTTPS signature checks and explicit acquisition of the
    previous signed SDK Preview with the
    [packaged Linux/aarch64 RC1 CLI](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#linuxaarch64-dev-sdk-050-rc1-2026-11-26).
  - [x] Replay macOS D3 with the RC2 SDK, with the RC1-built CLI and with the
    [cancellation-corrected CLI](docs/acceptance/lifecycle_acceptance.md#d6-01-cancellation-recovery-and-diagnostics-on-macosarm64-2026-11-26) (28/28 each).
  - [x] Repeat acquisition and the C/C++ project workflow with the exact
    signed release SDK and candidate CLI, and confirm the D3 evidence for
    every shipped tuple. Each published archive's verification acquired the
    signed `v0.5.0` SDK and passed the C and C++ build, test, run and warm
    reuse; the manual Integration run passed the five port suites with those
    SDKs on all five hosts.
    [Record](docs/acceptance/ci_acceptance.md#cli-050-production-staging-and-linuxx86_64-cancellation-replay-2026-12-02).

#### D6 - Standalone CLI packaging and promotion

Apply the [distribution gates](docs/acceptance/lifecycle_acceptance.md#d6---distribution-and-diagnostics)
to the standalone release and record the applicable
[CI evidence](docs/acceptance/ci_acceptance.md).

- [x] **D6-01** (R05-03) Verify project Doctor and the handling of failed or
  canceled operations in the supported workflow. Verify recovery without
  changing existing locks.
  - [x] Exercise project Doctor with the Windows/x64 and Windows/arm64
    RC1 pairs in the Development Host. The Windows/x64 failed-build replay
    preserves its lock, and the Windows/arm64 C provider refuses mixed linkage
    with the lock and outputs intact.
    [RC evidence index](HISTORY.md#record-the-completed-050-standalone-cli-candidate-checks).
  - [x] On [macOS/arm64](docs/acceptance/lifecycle_acceptance.md#d6-01-cancellation-recovery-and-diagnostics-on-macosarm64-2026-11-26),
    correct the defect that left children running after cancellation and verify
    run, build and port-build cancellation, failed builds, interrupted SDK
    installation and recovery with preserved locks.
  - [x] Repeat the cancellation, failed-build and interrupted-install probes on
    Linux/x86_64 with the exact production archive and public `v0.5.0` SDK
    (31/31), plus `port build zlib` cancellation (12/12). The Windows behaviour is
    stated in the release notes (no process signals from the CRT PAL).
    [Record](docs/acceptance/ci_acceptance.md#cli-050-production-staging-and-linuxx86_64-cancellation-replay-2026-12-02).
  - [x] Repeat cancellation, failure and interrupted-install recovery with
    the exact macOS/arm64 release archive, including terminal Ctrl-C and
    real zlib configure/make cancellation.
    [Public archive replay](docs/acceptance/lifecycle_acceptance.md#macos-arm64-public-050-archive-replay-2026-12-02).
  - [x] Run the repository's Linux published-archive replays on the exact Linux/x86_64 archive: cancellation, failure, interrupted install and
    `port build zlib` cancellation 80/80, and Ctrl-C typed on a pseudo-terminal 3/3.
    [Record](docs/acceptance/lifecycle_acceptance.md#linuxx86_64-public-050-archive-replay-2026-12-02).
  - [x] Repeat the cancellation, failure and interrupted-install probes on Linux/aarch64 with the exact public archive and SDK (80/80; Ctrl-C typed
    on a pseudo-terminal for `run` and for a blocked first build), replay the native suites with the SDK that contains the
    [signal delivery and `fork()` corrections](https://github.com/webos21/crt/pull/38) (993/221/114/147) and compare with the RC1 SDK: the same
    outcomes, and the CLI's cancellation path does not use the corrected `raise()`/`kill()` of the calling process. The Linux behaviour of those
    calls themselves was not exercised.
    [Record](docs/acceptance/lifecycle_acceptance.md#linuxaarch64-public-050-archive-replay-2026-12-02).
- [x] **D6-02** (R05-03) Verify that the standalone release archive contains
  the intended executable and notices, and that the executable runs on clean
  hosts without development SDK, build or store roots.
  - [x] Verify local RC1-built archives and SDK-free execution on Linux/aarch64,
    macOS/arm64, Windows/x64 and Windows/arm64.
    [Package evidence](HISTORY.md#record-the-completed-050-standalone-cli-candidate-checks).
  - [x] Verify the exact public macOS/arm64 archive in Seatbelt with the SDK,
    store, sources and developer tools hidden.
    [Public archive replay](docs/acceptance/lifecycle_acceptance.md#macos-arm64-public-050-archive-replay-2026-12-02).
  - [x] Verify the exact Linux/aarch64 archive in Bubblewrap with the SDK, sources and LLVM hidden and no network: 30 files, one executable, no `DT_NEEDED`; only the
    packaged executable was executed. [Record](docs/acceptance/lifecycle_acceptance.md#linuxaarch64-public-050-archive-replay-2026-12-02).
  - [x] Verify the exact Linux/x86_64 archive in Bubblewrap with the SDK, sources and LLVM hidden and no network: 30 files, one executable, notices present, no
    `DT_NEEDED`, 18/18 with only the packaged executable run.
    [Record](docs/acceptance/lifecycle_acceptance.md#linuxx86_64-public-050-archive-replay-2026-12-02).
  - [x] Verify the exact Windows/x64 archive under a restricted token with the checkouts, SDK, sources and store unreadable (LLVM stays readable and is shown not to run; no network denial is claimed):
    30 files, one executable, no DLL, direct imports `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`, 16/16 with only the packaged executable run.
    [Record](docs/acceptance/lifecycle_acceptance.md#windowsx64-public-050-archive-replay-2026-12-02).
  - [x] Verify the exact Windows/arm64 archive the same way: an ARM64 PE, 30 files, one executable, no DLL, the same two direct imports, 16/16 with only the packaged executable run.
    [Record](docs/acceptance/lifecycle_acceptance.md#windowsarm64-public-050-archive-replay-2026-12-02).
- [x] **D6-03** (R05-03) Verify the candidate's `--version` and self Doctor on
  each qualified host before SDK setup. Check actionable diagnostics when a
  required input is missing.
  - [x] Run SDK-free version and self Doctor on the recorded RC1 builds
    for all five host pairs. Linux/x86_64 used the standalone executable;
    the other four also exercised their local packages.
    [RC evidence index](HISTORY.md#record-the-completed-050-standalone-cli-candidate-checks).
  - [x] Verify that missing LLVM tool declarations produce actionable
    first-build and project Doctor diagnostics on
    [macOS/arm64 RC1](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#macosarm64-dev-sdk-050-rc1-2026-11-26).
  - [x] Verify the first-build, SDK-selection and macOS OS SDK diagnostics and
    the no-acquisition Doctor on
    [macOS/arm64 with RC2](docs/acceptance/lifecycle_acceptance.md#d6-01-cancellation-recovery-and-diagnostics-on-macosarm64-2026-11-26).
  - [x] Repeat SDK-free self Doctor and the missing SDK, LLVM and OS SDK
    diagnostics with the exact public macOS/arm64 archive.
    [Public archive replay](docs/acceptance/lifecycle_acceptance.md#macos-arm64-public-050-archive-replay-2026-12-02).
  - [x] Verify the exact Linux/aarch64 archive's SDK-free checks with the SDK, sources and LLVM hidden (20/20), and its missing-input diagnostics (25/26: a relative
    `cc` in `.sdk.json` said what is wrong but not how to correct it; the message now names the file, key and value and says how to correct it, replayed 24/24 with 1 skipped).
    [Record](docs/acceptance/lifecycle_acceptance.md#linuxaarch64-public-050-archive-replay-2026-12-02).
  - [x] Verify the exact Linux/x86_64 archive's SDK-free checks (18/18) and its missing-input diagnostics (26/27 with two installed SDKs; the same relative-`cc`
    wording gap as on Linux/aarch64: the published archives keep it, the correction is in the next release).
    [Record](docs/acceptance/lifecycle_acceptance.md#linuxx86_64-public-050-archive-replay-2026-12-02).
  - [x] Verify the exact Windows/x64 archive's SDK-free checks (16/16) and its missing-input diagnostics, including the Windows OS SDK inputs (40/42; the two
    failures are the relative-path wording gap of the published archives, and current source passes 42/42).
    [Record](docs/acceptance/lifecycle_acceptance.md#windowsx64-public-050-archive-replay-2026-12-02).
  - [x] Verify the exact Windows/arm64 archive's SDK-free checks (16/16) and its missing-input diagnostics, including the Windows OS SDK inputs (40/42; the two failures are the
    relative-path wording gap of the published archives, and current source passes 42/42).
    [Record](docs/acceptance/lifecycle_acceptance.md#windowsarm64-public-050-archive-replay-2026-12-02).
- [x] **D6-04** (R05-04) Define the 0.5.0 version, tag and archive rules.
  Review the candidates, then adopt the exact pins from the verified signed
  Dev SDK in the
  [producer release queue](https://github.com/webos21/crt/blob/main/TODO.md#d6---dev-sdk-and-host-tools-distribution).
  Verify the archive built against those inputs and the affected scheduled
  integration. Publish through the existing signing and approval workflow
  and verify the downloaded release bytes. Retain the previous bootstrap
  pins for recovery. Keep SDK and CLI version identities independent.
  - [x] Implement production 0.5.0 version, host tag and archive names.
    [Release procedure](docs/guides/development.md#stage-a-cli-production-release).
  - [x] Build and verify the first Linux/x86_64 standalone candidate
    against the exact signed public SDK. See the
    [packaged CLI acquisition and C/C++ replay](docs/acceptance/ci_acceptance.md#linuxx86_64-cli-050-production-candidate-2026-12-01).
  - [x] Run hosted CI and the Integration workflow (manual, scope `all`) with
    the selected pins, qualify the other release hosts, sign offline and
    publish the five artifacts, then verify the downloaded bytes and signatures.
    [Staging and publication record](docs/acceptance/ci_acceptance.md#cli-050-production-staging-and-linuxx86_64-cancellation-replay-2026-12-02).

#### D7 - Release compatibility

- [ ] **D7-02** (R05-06) Record the exercised SDK, Host Tools, CLI and VSIX
  combinations in [compatibility](docs/compatibility.md). Include artifact
  digests, OS/architecture, external tool identities and the applicable
  native and editor evidence. Review each artifact's rows before publication
  and include the verified host/mode limits in the release notes.
  - [x] Record the local
    [Windows/x64 RC1](docs/compatibility.md#windowsx64-dev-sdk-050-rc1-combination-2026-11-26)
    and
    [Windows/arm64 RC1](docs/compatibility.md#windowsarm64-dev-sdk-050-rc1-combination-2026-11-26)
    combinations and their source-extension replays.
  - [x] Record the five published CLI release artifacts
    with their SDK, bootstrap and external tool identities, and the
    verified host and mode limits in the release notes.
    [Ledger rows](docs/compatibility.md#cli-050-release-artifacts-with-the-public-dev-sdk-050-on-five-hosts-2026-12-02).
  - [x] Record the installed VSIX candidate digest and the
    [macOS/arm64 editor row](docs/compatibility.md#macos-arm64-installed-vsix-050-candidate-2026-12-02).
  - [x] Record the [hosted compiler versions](docs/compatibility.md#hosted-compiler-and-linker-evidence-2026-12-02)
    from the release logs and pre-staging CI receipts.
  - [x] Record the [Linux/x86_64 installed VSIX row](docs/compatibility.md#linuxx86_64-installed-vsix-050-candidate-2026-12-02)
    on the same candidate digest.
  - [x] Record the [Windows/x64 installed VSIX row](docs/compatibility.md#windowsx64-installed-vsix-050-candidate-2026-12-02)
    on the same candidate digest (52 checks; the extension's hosted CI gate is still open in
    [V4-02](https://github.com/webos21/crt-vscode/blob/main/TODO.md#release-050---vs-code-extension)).

The [extension release queue](https://github.com/webos21/crt-vscode/blob/main/TODO.md#release-050---vs-code-extension)
consumes the approved SDK/CLI tuple for each editor host.

## Planned

The [recorded 0.5.0 RC checks](HISTORY.md#record-the-completed-050-standalone-cli-candidate-checks)
supply the bounded baseline for the D5-01, D6-01 through D6-03 and D7-02
follow-ups below.

### D2 - Management beyond the first workflow

Acceptance:
[project lifecycle PR-01 through PR-06](docs/acceptance/lifecycle_acceptance.md#d2d5---project-sdk-and-creation)
for D2-01 and D2-02, and
[upgrade lifecycle UP-01 through UP-07](docs/acceptance/lifecycle_acceptance.md#d2---cli-self-upgrade)
for D2-03. Coordinate metadata and lifecycle boundaries with
[crt D5-03](https://github.com/webos21/crt/blob/main/TODO.md#tranche-6-sdk-only-application-workflow-d5)
and
[crt SDK-01 and SDK-02](https://github.com/webos21/crt/blob/main/TODO.md#sdk-workflow-beyond-the-first-preview)
.

- [ ] **D2-01** General stage/profile/version resolution and Full-stage installation;
  coordinate producer metadata and size/performance limits with CRT.
- [ ] **D2-02** Explicit SDK updates and broader installation/reference/GC policy without
  implicit project-lock migration.
- [ ] **D2-03** Verified CLI self-upgrade: candidate health, OS-specific activation,
  interruption/rollback and unchanged SDK/port pins
  ([lifecycle gates](docs/acceptance/lifecycle_acceptance.md)). This is outside
  the first preview's critical path and does not block D3.
- [ ] **D2-04** No in-process exclusion in `Lock`: CRT `flock` is built on `fcntl` record locks, so two `Lock` objects in one process do not
  exclude each other. Today's stores never publish the same key from two threads of one process. Before adding
  threaded publication, add an in-process mutex per lock path (or a CRT per-open-file-description `flock`) and a
  thread-level regression.
- [ ] **D2-05** Lock files are never removed, so `.locks` gains one empty file per SDK content or port build key (`recover()` skips them).
  Decide whether a bounded cleanup is worth the risk of racing a live holder; removing a lock file under a holder
  breaks exclusion, so any cleanup must hold the lock first.

### D4 - Dependencies, Variants, Locks, and Local Cache

P2 expansion beyond the 0.5.0 standalone CLI release scope.

D4 may proceed against the frozen D3 contracts; it does not enlarge D3 or become a first-preview release gate. General
updates/self-upgrade and broader developer-tool integration retain their later queues. Execution policy remains in
[the design](docs/design/crt_cli.md#execution-priorities-adopted-2026-11-05).

Acceptance baseline:
[D3 zlib adoption](docs/compatibility.md#d3-bounded-adapter-adoption-2026-11-09) for
zlib and
[Windows/x64 adapter replay](docs/acceptance/sdk_install_acceptance.md#source-port-d3-windowsx64-implementation-and-replay-2026-11-09)
for platform limits. New SQLite and libpng cases are pending. Coordinate CRT recipes and
replay with
[crt D4-01 and D4-02](https://github.com/webos21/crt/blob/main/TODO.md#tranche-5-dependencies-variants-locks-and-cache-d4)
.

- [ ] **D4-01** Add a bounded `amalgamation` executor/adapter for sqlite-amalgamation;
  the current D3 parser accepts only `configure`. Prove static/shared consumption.
- [ ] **D4-02** Add libpng -> zlib dependency selection and transitive build keys, provider/
  variant/lock/view/cache handling. Revisit the Windows oracle's `z.lib` layout
  difference before dependent ports; preserve existing immutable items.
- [ ] **D4-03** Replay ABI mismatch, rerun/recovery, and static/shared behavior on the
  initial three native host pairs.

### D5 - Application Workflow

Acceptance:
[project lifecycle PR-01 through PR-07](docs/acceptance/lifecycle_acceptance.md#d2d5---project-sdk-and-creation)
and
[Web stage acceptance](https://github.com/webos21/crt/blob/main/docs/acceptance/crtweb_acceptance.md)
as a producer baseline for workers/resources. Pair with
[crt D5-01 through D5-03](https://github.com/webos21/crt/blob/main/TODO.md#tranche-6-sdk-only-application-workflow-d5)
.

- [ ] **D5-01** Extend the bounded native new/configure/build/test/run to dependency
  resolution and upper stages after the [0.5.0 replay](#d5---first-application-workflow);
  app workflows must not require Python, shell or CMake.
- [ ] **D5-02** Validate external consumers, runtime closures, and Web worker layout
  without producer-private headers or build-tree inputs.
- [ ] **D5-03** Extend the initial workflow above to general locked/offline behavior,
  dependency/template parity and broader SDK profiles; keep layout evolution explicit.

### D6 - Packaging and Automation

Acceptance:
[distribution gates PK-01 through PK-04](docs/acceptance/lifecycle_acceptance.md#d6---distribution-and-diagnostics)
,
[locked/offline gate PR-03](docs/acceptance/lifecycle_acceptance.md#d2d5---project-sdk-and-creation)
and [bounded host-environment evidence](docs/acceptance/host_environment_acceptance.md)
. Coordinate broader SDK contracts with
[crt D6-01 through D6-03](https://github.com/webos21/crt/blob/main/TODO.md#tranche-7-deployment-and-automation-contracts-d6).
See [D6-04 in the 0.5.0 distribution queue](#d6---standalone-cli-packaging-and-promotion).

- [ ] **D6-01** Extend test/package/doctor for general application workflows and
  implement versioned job events, broader cancellation, locked/offline behavior,
  and recovery/cleanup.
- [ ] **D6-02** Validate general application packages without development
  SDK/build/store roots, including runtime resources, notices and OS prerequisites.
- [ ] **D6-03** Replay self-upgrade and rollback with actual CLI release
  artifacts when self-upgrade is implemented. Validate application runtime
  closures independently.

### D7 - Developer Tool Integration

Acceptance and adoption:
[compatibility review](docs/compatibility.md#shared-change-review) ,
[crt D7-01 and D7-02](https://github.com/webos21/crt/blob/main/TODO.md#tranche-8-developer-tool-integration-and-exercised-combinations-d7)
,
[crt-vscode V1-10](https://github.com/webos21/crt-vscode/blob/main/TODO.md#v1---extension-mvp)
,
[crt-vscode V1 follow-up V1-01](https://github.com/webos21/crt-vscode/blob/main/TODO.md#v1-follow-up---native-replay)
and
[crt-vscode V3-01 through V3-03](https://github.com/webos21/crt-vscode/blob/main/TODO.md#v3---debugging)
. Record the exact installed combinations after the respective editor or native debug
run.

- [ ] **D7-01** Extend the minimal public API with debug-tool/executable
  discovery as consumers need it. Adopt versioned job events once D6-01
  provides the separate opt-in protocol.
  Keep CLI APIs editor-neutral; `crt-vscode` is the first editor consumer, and
  standalone Studio remains a later frontend with its own S0-S5 acceptance.
- [ ] **D7-02** Record further exercised SDK/CLI/editor versions and immutable
  pins in [compatibility](docs/compatibility.md) beyond the [0.5.0 release matrix](#d7---release-compatibility).
  Debug combinations need separate native evidence. On Windows this
  includes the CRT ABI (DWARF exceptions, emutls and the CRT runtime).
  SDK-only Studio PoCs can proceed independently.

### Full SDK Support (P2, producer-gated)

Producer readiness and CLI support have different owners and neither blocks the first Preview.

Producer gate:
[crt Full SDK SDK-02](https://github.com/webos21/crt/blob/main/TODO.md#sdk-workflow-beyond-the-first-preview)
and its linked assembly review. Consumer installation requires
[D2-01](#d2---management-beyond-the-first-workflow) and
[project lifecycle acceptance](docs/acceptance/lifecycle_acceptance.md#d2d5---project-sdk-and-creation)
. Rehearsal and native Dev support are prior evidence.

- [ ] **P2-01** Keep Full SDK packaging/security/source/license review on its own path;
  Full installation/profile support is not a prerequisite for the first CLI preview. Resume when CRT completes its Full SDK review;
  CLI profile and installation support then joins the stage/profile item of D2 and D5.

### Deferred Beyond the Initial Workflow

Trusted binary caches, optional recipe-registry separation, SDK delta-component
archives, additional architectures/cross pairs, and IDE/plugin services require
separate scope and evidence. Do not make them prerequisites for D0-D3.

Plan lightweight cross-repository contract/reference checks after concrete
metadata/fixtures exist; use the [manual review procedure](docs/compatibility.md#shared-change-review)
now rather than adding another full-build CI path.
