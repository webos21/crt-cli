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

[P0 editor API](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L199-L212) ·
[P1 first-user workflow](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L185-L198).

[Completed standalone CLI 0.5.0 release](HISTORY.md#close-the-standalone-cli-050-release-queue).

## In Progress

### CLI 0.6.0 release

Scope: zlib 1.4 source builds **and Windows console Ctrl-C on x64/arm64**.
Order, prerequisites and gates are in the [release plan](docs/guides/cli_0_6_0_release_plan.md).

- [x] **CLI06-00** Synchronize CRT/CLI/VSIX main, review release and native evidence, and record the bounded plan.
- [x] **CLI06-01** Gate console Ctrl-C and verify owned descendants are reaped and the work can run again on native x64 and arm64
  with the corrected SDK candidate ([negative and positive CI evidence](docs/acceptance/ci_acceptance.md#windows-console-ctrl-c-candidate-cli06-01-2026-12-11)).
  The first ARM64 full replay timed out during the `port build zlib` rerun after cancellation. The cause remains open.
  Two subsequent full replays passed 40/40 on each Windows host
  ([record](docs/acceptance/ci_acceptance.md#windows-console-ctrl-c-candidate-cli06-01-2026-12-11)).
  Before CLI publication, repeat cancellation and the zlib rebuild with the exact packaged executable and
  the separately verified public SDK on each Windows host. Retain diagnostics if the hang recurs.
  Also open: a signal that arrives between two child jobs ends the CLI by its default action, and the configure
  checkpoint can fire there instead of during configure.
- [x] **CLI06-02** Publish, verify and adopt the signed Windows x64 and arm64 SDK replacements
  ([SDK pins and native integration evidence](docs/acceptance/ci_acceptance.md#signed-windows-dev-sdk-replacements-for-console-ctrl-c-cli06-02-2026-12-12)).
- [x] **CLI06-03** Prepare version 0.6.0, reviewed notes and a package verifier that builds/consumes zlib 1.4 with the exact extracted executable.
  The [Windows production package gate](docs/acceptance/ci_acceptance.md#windows-zlib-14-production-package-verification-cli06-03-2026-12-13)
  passed on x64 and arm64, including independent static/shared consumers, unchanged warm reuse, wrong inputs and tampered-store refusal.
  The [Linux and macOS production package gate](docs/acceptance/ci_acceptance.md#linux-and-macos-zlib-14-production-package-verification-cli06-03-2026-12-13)
  passed the same checks on Linux x64, Linux arm64 and macOS arm64, including loader resolution of the port library.
  The [public download workflow](docs/guides/development.md#replay-a-signed-public-cli-production-release)
  reuses the verifier after checking both signatures and binding the downloads to their staging receipts.
- [x] **CLI06-04** Qualify the frozen commit and actual candidate packages across five native hosts, including both Windows Ctrl-C gates.
  Commit `09dc4bc0ac8b0c635758aad5505108cfefc95473` passed six native CI jobs, all five port suites and 54 redirect cases
  per release host, Windows native Ctrl-C and direct ConPTY, and five production `dry_run: true` draft rehearsals.
  [Frozen candidate evidence](docs/acceptance/ci_acceptance.md#cli-060-frozen-candidate-and-production-rehearsals-cli06-04-2026-12-13).
- [x] **CLI06-05** Stage, obtain offline signatures, finalize and replay the public assets after explicit publication authorization.
  All five `v0.6.0+<host>` releases are public and signed, and each has a passing public replay. The first
  Windows/arm64 replay failed: the `port build zlib` rerun after cancellation hung for 900 s; a second replay passed.
  [Publication record](docs/acceptance/ci_acceptance.md#cli-060-signed-publication-and-public-replay-cli06-05-2026-12-13).
- [ ] **Windows/arm64 zlib rerun hang** Find the cause of the intermittent hang after canceling `port build zlib`
  (seen on a candidate and on the public 0.6.0 executable; the stuck tree is `mksh.exe` only). Decide before pin
  promotion or a recommendation whether Windows/arm64 carries this as a known limitation.
- [ ] **CLI06-06** Record compatibility, perform separate consumer pin promotion and installed-VSIX replay before advertising the new editor combination.
  Recorded and advertised for the standalone CLI; pin promotion is in crt-cli#94 and crt#74. The installed VSIX 0.5.0
  workflow and application Run cancellation (integrated terminal Ctrl-C and Stop Task) pass with CLI and Dev SDK 0.6.0
  on macOS/arm64 and Linux/x86_64. The same installed editor replay remains on Windows/x64.
  [Record](docs/compatibility.md#macos-arm64-installed-vsix-050-with-cli-060-2026-12-13).

### Dev SDK 0.6.0 adoption

- [x] **D7-02 (0.6.0 scope)** After
  [CRT public-byte verification](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#dev-sdk-060-public-releases-r06-03-r06-04-2026-12-10),
  adopt the signed Dev SDK 0.6.0 pins, replay the native C/C++ workflow on the
  five existing hosts, and record the exact exercised SDK, CLI and Host Tools
  combinations in [compatibility](docs/compatibility.md). The broader D7-02
  scope remains Planned; this does not require a new CLI release.
  The pins are adopted and the source-built CLI passes the native workflow and
  port suites on all five hosts; published CLI 0.5.0 passes on Linux x64
  ([record](docs/compatibility.md#dev-sdk-060-adoption-exercised-combinations-d7-02-2026-12-10)).
  The published 0.5.0 replay on Linux arm64 passes
  ([record](docs/acceptance/lifecycle_acceptance.md#linuxaarch64-dev-sdk-060-replay-2026-12-10)).
  The published 0.5.0 replay on macOS arm64 passes
  ([record](docs/acceptance/lifecycle_acceptance.md#macosarm64-dev-sdk-060-replay-2026-12-10)).
  The published 0.5.0 replay on Windows x64 passes
  ([record](docs/acceptance/lifecycle_acceptance.md#windowsx64-dev-sdk-060-replay-2026-12-10)).
  The published 0.5.0 replay on Windows arm64 passes
  ([record](docs/acceptance/lifecycle_acceptance.md#windowsarm64-dev-sdk-060-replay-2026-12-11)).
- [ ] **Windows cancellation (CRT SDK-04)** Prepare the native replay tool
  before SDK publication. After adoption, build `crt-cli.exe` with the signed
  SDK and verify cancellation of a running job and no surviving child
  processes on Windows x64 and arm64. Link evidence to
  [CRT SDK-04](https://github.com/webos21/crt/blob/main/TODO.md#windows-cli-cancellation).
  Do not advertise Windows cancellation until this replay passes.
  Windows x64: the replay tool (`tools/replay_cancellation_windows.py`) passes 36/36 for `SIGTERM` from a CRT parent
  ([record](docs/acceptance/lifecycle_acceptance.md#windowsx64-dev-sdk-060-replay-2026-12-10)). **Console Ctrl-C leaves the job running**;
  CLI06-01 passes with the [corrected candidate SDKs](docs/acceptance/ci_acceptance.md#windows-console-ctrl-c-candidate-cli06-01-2026-12-11).
  Windows arm64: the same 36/36 and the same console Ctrl-C limit
  ([record](docs/acceptance/lifecycle_acceptance.md#windowsarm64-dev-sdk-060-replay-2026-12-11)). Console Ctrl-C support is now a mandatory
  CLI 0.6.0 release gate under CLI06-01; the existing SIGTERM passes do not close it.
  With Host Tools `20261211` both hosts pass 36/36 again and shells now take `SIGTERM`; the Ctrl-C limit is unchanged
  ([record](docs/acceptance/ci_acceptance.md#host-tools-060-pin-adoption-2026-12-11)).

## Planned

The [0.5.0 release closeout](HISTORY.md#close-the-standalone-cli-050-release-queue)
and [recorded RC checks](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L124-L157)
supply the bounded baseline for the D5, D6 and D7 follow-ups below.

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
  resolution and upper stages after the [0.5.0 replay](docs/acceptance/ci_acceptance.md#cli-050-production-staging-and-linuxx86_64-cancellation-replay-2026-12-02);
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
See the [0.5.0 publication record (D6-04)](docs/acceptance/ci_acceptance.md#publication-2026-12-02).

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
[crt-vscode V1-10](https://github.com/webos21/crt-vscode/blob/fd9eb308f70f6ef9a01857e0dc3a37279b7194ff/HISTORY.md#L295-L327)
,
[crt-vscode installed VSIX verification](https://github.com/webos21/crt-vscode/blob/main/HISTORY.md#close-v4-02)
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
  pins in [compatibility](docs/compatibility.md) beyond the
  [0.5.0 release matrix](docs/compatibility.md#cli-050-release-artifacts-with-the-public-dev-sdk-050-on-five-hosts-2026-12-02).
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
