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

[Completed standalone CLI 0.5.0 release](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L324-L340).

[Completed standalone CLI 0.6.0 release and Dev SDK 0.6.0 adoption](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L123-L137).

<a name="dev-sdk-060-adoption"></a>

- [x] [**SDK-04** Windows CLI cancellation with the signed Dev SDK replacements](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L138-L148).

[Completed Full SDK consumer and CLI 0.7.0 release (P2-01 through P2-04)](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L33-L39) ·
[Installed editor replay (VF06)](https://github.com/webos21/crt-vscode/blob/main/STATUS.md#verified-editor-hosts-full-sdk).

[Windows `app-run` inherits `TEMP`/`TMP` (D5-04)](docs/history/HISTORY-2026-12.md#windows-application-temporary-directory).
Public replay uses [CRT TMP-03](https://github.com/webos21/crt/blob/main/TODO.md#windows-long-temp-public-replay).

## In Progress

No active Full SDK 0.6.0 release work. Follow-ups are in [Planned](#planned).

## Planned

The [0.5.0 release closeout](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L324-L340)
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
[crt SDK-01](https://github.com/webos21/crt/blob/main/TODO.md#sdk-workflow-beyond-the-first-preview)
.

- [ ] **D2-01** General stage/profile/version resolution beyond the native
  Dev/Full pair in [P2](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L94-L103); coordinate producer metadata
  and size/performance limits with CRT.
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
[crt D5 follow-ups](https://github.com/webos21/crt/blob/main/TODO.md#tranche-6-sdk-only-application-workflow-d5)
.

The Full SDK release scope passed under [P2](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L33-L39).

- [ ] **D5-01** Extend native new/configure/build/test/run to general dependency
  resolution and additional stages; keep app workflows independent of Python,
  shell and CMake.
- [ ] **D5-02** Validate broader external consumers and runtime closures beyond
  the Full release matrix, without producer-private headers or build-tree inputs.
- [ ] **D5-03** Extend locked/offline behavior beyond the Dev/Full pair and cover
  general dependency/template parity and SDK layout evolution.

### D6 - Packaging and Automation

Acceptance:
[distribution gates PK-01 through PK-04](docs/acceptance/lifecycle_acceptance.md#d6---distribution-and-diagnostics)
,
[locked/offline gate PR-03](docs/acceptance/lifecycle_acceptance.md#d2d5---project-sdk-and-creation)
and [bounded host-environment evidence](docs/acceptance/host_environment_acceptance.md)
. Coordinate broader SDK contracts with
[crt D6-01 through D6-03](https://github.com/webos21/crt/blob/main/TODO.md#tranche-7-deployment-and-automation-contracts-d6).
See the [0.5.0 publication record (D6-04)](docs/acceptance/ci_acceptance.md#publication-2026-12-02).

- [ ] **D6-01** Extend test/package/doctor beyond the bounded [Full SDK
  workflow](docs/acceptance/sdk_install_acceptance.md#full-sdk-native-application-and-recovery-replay-p2-02-closeout) and
  implement versioned job events, broader cancellation, locked/offline behavior,
  and recovery/cleanup.
- [ ] **D6-02** Validate general application packages that run without any
  installed SDK, build or store roots, including runtime resources, notices
  and OS prerequisites.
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
[crt-vscode installed VSIX verification](https://github.com/webos21/crt-vscode/blob/1c5ddaa163d90dff8388cce0d04e255e070b5929/HISTORY.md#L390-L402)
and
[crt-vscode V3-01 through V3-03](https://github.com/webos21/crt-vscode/blob/main/TODO.md#v3---debugging)
. Record the exact installed combinations after the respective editor or native debug
run.

- [ ] **D7-01** Extend the minimal public API with debug-tool/executable
  discovery as consumers need it. Adopt versioned job events once D6-01
  provides the separate opt-in protocol.
  Keep CLI APIs editor-neutral; `crt-vscode` is the first editor consumer, and
  standalone Studio remains a later frontend with its own S0-S5 acceptance.
- [ ] **D7-02** Record future SDK/CLI/editor combinations and immutable pins in
  [compatibility](docs/compatibility.md) beyond the verified
  [Full SDK release matrix](docs/compatibility.md#cli-070-public-release-with-dev-and-full-sdk-060-p2-04-2026-12-30).
  Debug combinations need separate native evidence. On Windows this
  includes the CRT ABI (DWARF exceptions, emutls and the CRT runtime).
  SDK-only Studio PoCs can proceed independently.

### Windows/arm64 zlib rerun hang (watch)

- [ ] **Windows/arm64 zlib rerun hang** Resume only when the symptom appears again: an intermittent `port build zlib`
  rerun hang after a canceled build, seen once in the first public Windows/arm64 replay of CLI 0.6.0 with Dev SDK `.2`;
  the same archive passed a second replay. [15 rounds on Windows/x64](docs/acceptance/ci_acceptance.md#windowsx64-zlib-rerun-repetition-2026-12-14)
  and [20 rounds on Windows/arm64](docs/acceptance/ci_acceptance.md#windowsarm64-zlib-rerun-repetition-2026-12-14) did not hang,
  so the cause is unknown and no fix exists. To investigate, run `tools/ci_replay_cancellation_windows.py --host win-arm64
  --rerun-rounds N` on a native Windows/arm64 host, or dispatch `integration.yml` with `windows-cancellation` and
  `rerun_rounds`; a hang leaves a `*.hung.json` report with the stalled `mksh.exe` chain. Verify any fix with repeated
  cancel, rebuild, store publication and warm reuse. The scheduled run does not take `rerun_rounds`.
  [Failed public replay and same-byte retry](docs/acceptance/ci_acceptance.md#cli-060-signed-publication-and-public-replay-cli06-05-2026-12-13).

### Deferred Beyond the Initial Workflow

Trusted binary caches, optional recipe-registry separation, SDK delta-component
archives, additional architectures/cross pairs, and IDE/plugin services require
separate scope and evidence. Do not make them prerequisites for D0-D3.

Plan lightweight cross-repository contract/reference checks after concrete
metadata/fixtures exist; use the [manual review procedure](docs/compatibility.md#shared-change-review)
now rather than adding another full-build CI path.
