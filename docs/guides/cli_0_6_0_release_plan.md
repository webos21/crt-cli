# CLI 0.6.0 release plan

Reviewed on 2026-12-11. This is a plan, not a release qualification or publication authorization.
The owner requires **both zlib 1.4 source builds and working Windows console Ctrl-C** in CLI 0.6.0.
Windows Ctrl-C is a release blocker on both x64 and arm64; a disclaimer or a passing SIGTERM replay cannot replace it.
The executable, package and production release driver still say 0.5.0 at this review.

## Synchronized starting points and ownership

All three clean `main` checkouts were synchronized with `git pull --ff-only`; each was already current.

| Repository | Immutable review baseline | Release responsibility |
| --- | --- | --- |
| CRT | [`854bee3495a0924f42e579ce38479d90952cadbb`](https://github.com/webos21/crt/commit/854bee3495a0924f42e579ce38479d90952cadbb) | PAL signal/console delivery, SDKs, native Host Tools and reviewed recipes |
| CRT-CLI | [`4d82db924444b538455121c158d826088babac17`](https://github.com/webos21/crt-cli/commit/4d82db924444b538455121c158d826088babac17) | Cancellation of owned jobs, recipe adapter, CLI packaging and release verification |
| CRT for VS Code | [`182058ae905d486b94a7b937047e515b76fc10ed`](https://github.com/webos21/crt-vscode/commit/182058ae905d486b94a7b937047e515b76fc10ed) | Installed VSIX/editor compatibility through Editor API 1 |

Current public inputs are CLI 0.5.0, the signed Dev SDK 0.6.0 on five hosts, signed Host Tools
`v0.6.0-hosttools.20261211.<os>-<machine>.1`, and VSIX 0.5.0. These versions are independent.
Do not replace an existing archive, signature or tag when preparing a fix.

## Existing evidence and remaining gaps

- **The zlib adapter is implemented.** The
  [reviewed adapter entry](../compatibility.md#port-adapter-entry-for-zlib-14-dev-sdk-060-2026-12-10)
  accepts SDK recipe SHA-256 `0de5e398c7f23f66126c382ea5a9db65416437a58260c10dc40b785977983e44`.
  zlib 1.4 source is `zlib-1.4.tar.gz`, 1,507,140 bytes, SHA-256
  `02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584`.
  The digest also matches the [upstream release page](https://zlib.net/), reviewed on this date.
  Keep the two accepted 1.3.1 entries for existing SDKs and locks.
- **The current producer inputs have been adopted.**
  [Dev SDK adoption](../compatibility.md#dev-sdk-060-adoption-exercised-combinations-d7-02-2026-12-10)
  records the published CLI 0.5.0 C/C++ workflow on all five native hosts. That CLI refuses the new zlib recipe.
  [Host Tools adoption](../acceptance/ci_acceptance.md#host-tools-060-pin-adoption-2026-12-11)
  records source `b7953f467ac61f5c9d0215184194cddb9e2dc219` passing all five port suites on every host in
  [48715884043](https://github.com/webos21/crt-cli/actions/runs/48715884043). Its manual scope skips the separate redirect
  matrix job; the pin jobs run their redirect checks. This is source-built CLI evidence, not a packaged CLI 0.6.0 pass.
- **Console Ctrl-C is still broken.** The existing native Windows replays pass 36/36 programmatic SIGTERM checks
  on both architectures, including cleanup, but console Ctrl-C ends the CLI and leaves jobs running.
  `src/main/process.cpp` already installs public `sigaction` handlers and forwards cancellation to owned groups.
  CRT's `libc/src/arch/windows/common/signal_backend.c` has no console-control registration;
  `signal_channel.c` and the owned-group path in `syscall.c` currently deliver external SIGTERM only.
  These findings locate the first investigation, not the final fix or a new accepted signal contract.
- **The package verifier does not exercise the advertised port feature.**
  `tools/ci_release.py::command_verify` extracts the archive, verifies it, acquires the SDK and builds/tests/runs
  C and C++ projects. It does not invoke `port build zlib`. The existing native port adapters build their own CLI
  from sources; passing those suites cannot qualify the different executable in a release archive.
- **Editor compatibility must be replayed.** VSIX 0.5.0 uses Editor API 1 and has installed-package evidence on
  Linux/x86_64, macOS/arm64 and Windows/x64 with CLI/SDK 0.5.0. No VSIX update follows automatically from a new
  CLI version. Linux/aarch64 and Windows/arm64 are CLI release hosts, not yet accepted editor hosts.

## 1. Make Windows Ctrl-C a passing native contract (CLI06-01)

Start with a minimal CRT console/signal reproducer and the existing
`tools/replay_cancellation_windows.py`. The original `console` observations could report surviving jobs while
the 36 SIGTERM checks passed. The `windows-cancellation` integration scope now asserts Ctrl-C delivery, exit 130,
process-tree cleanup and successful reruns. It tests the public SDK by default and takes the exact CRT SDK integration
run ID and producer commit for candidate verification. Enable the console gate in the regular integration path once
the corrected public SDK pins are adopted.

The producer increment should bridge a real Windows console event to public SIGINT delivery and establish how
the CLI forwards cancellation to its owned CRT and native-tool groups. Investigate console-ignore inheritance,
thread/signal-mask safety, the child-creation race and console callbacks during teardown. Preserve Bionic signal
semantics and the Windows DWARF/Itanium ABI. Keep Windows APIs inside CRT/PAL; the CLI must not call private
`__crt_*` functions or duplicate the platform backend. Adopt an affected channel/version change explicitly.

Before implementation, record the intended contract in the producer signal policy and CLI cancellation contract:

- While a child job is owned, Ctrl-C records cancellation, stops new work, forwards cancellation once and reaps every
  owned process. Use the bounded grace/forced group-cleanup policy for children that ignore cancellation.
- The proposed CLI result is exit **130** (`128 + SIGINT`), consistent with its existing POSIX cancellation contract,
  with no final success/result JSON. Validate and adopt this Windows result rather than accept the OS default exit
  merely because the parent disappeared.
- A canceled build/port job must not publish a valid partial store item or success/cache receipt. Existing project
  manifests, locks, accepted SDKs and immutable port items remain valid; retained staging must be recoverable.
  A subsequent build in the same project must succeed without manual process termination.
- A callback must not perform unsafe cleanup itself. Normal ownership code performs draining, waiting and bounded
  cleanup. Continuous child output must not starve cancellation checks.

Required native acceptance on **Windows/x64 and Windows/arm64**:

| Boundary | Required cases |
| --- | --- |
| Console delivery | Real `CTRL_C_EVENT` in an isolated hidden console, with an independent positive control; actual terminal Ctrl-C, including the Windows Terminal/ConPTY path |
| App jobs | `run` and `test` of long-lived C and C++ children; parent exit, process/PID evidence and no surviving descendants |
| Build jobs | `build` with a slow native compiler/linker and multiple owned jobs; cancellation during launch, wait and output drain |
| Shell and ports | Nested shells, a cooperative handler, a cancellation-ignoring descendant, and zlib 1.4 configure/make/install interrupted at bounded checkpoints |
| Ownership | Parent exits before a descendant, repeated Ctrl-C, launch/exit races and an unrelated sibling job that must survive |
| State and recovery | Unchanged existing manifests/locks and accepted stores; no partial item accepted; next build and port verification succeed |
| Regressions | Existing SIGTERM, timeout, normal-completion cleanup and output-limit checks; affected POSIX cancellation if common CLI code changes |

Record the exact signal received and whether a cooperative handler ran; forced cleanup alone is not evidence of
cooperative SIGINT delivery. Tests must identify owned PIDs/images, never kill processes by executable name.
Keep Ctrl-Break, closing a console and the editor's Stop Task action separate from Ctrl-C; add their claims only
after their own tests. This does not require implementing general interactive job control or a new job-events API.

## 2. Promote any required producer correction first (CLI06-02)

A CRT runtime change needs a new immutable SDK candidate. If shell/runtime signal handling or the interprocess
signal channel changes, rebuild and qualify the affected Host Tools too. **The current SDK/Host Tools 0.6.0 pins
are starting points, not proof of Ctrl-C support.** Exact replacement versions, revisions and hashes are not yet selected.
The CLI target stays 0.6.0; a producer patch release can use its own version.

Use the documented [immutable local candidate handoff](development.md#local-dev-sdk-candidate-loop) for initial
consumer testing. After producer-native regression, signed publication and fresh public-byte verification, adopt
the new exact SDK/Host Tools identities in the CLI pins through reviewed small changes. Keep previous signed inputs
and failed receipts. Never link the CLI against the neighboring CRT build tree as a release shortcut.

Reconcile CRT's still-open HT06-03 handoff with the already completed `20261211` consumer replay; that is a record
synchronization, not a reason to rerun unchanged inputs. CRT SDK-04 remains open until the new **console Ctrl-C**
evidence passes and is linked from both repositories. Do not close it using the old SIGTERM-only evidence.

## 3. Prepare the CLI version and exact-artifact port gate (CLI06-03)

Make a bounded consumer change after its producer prerequisites are available:

- Set `crt.json` package version, `include/crtcli/core.h::cli_version` and
  `tools/ci_release.py::PRODUCTION_VERSION` to `0.6.0` together. Update version/name assertions in
  `tools/test_ci_release.py` and review the live Editor API version fixture in `src/test/data/editor_api.json`.
  Preserve historical 0.5.0 evidence and independent Preview/bootstrap/SDK versions.
- Retain regressions for the two reviewed zlib 1.3.1 recipes and existing SDK/port locks. Selecting the corrected SDK
  must not silently migrate an existing project's lock or mutate a previously accepted port item.
- Update `.github/release/production-notes.md` and the production procedure in `development.md`. State the exact
  SDK/Host Tools combination, reviewed zlib scope, Windows Ctrl-C semantics and verified terminal/host limits.
  The current README must keep recommending 0.5.0 until 0.6.0 is public and reverified.
- Extend the **test-host** artifact verifier so the executable extracted from the candidate archive performs the
  zlib workflow itself. The `release.yml` production verify job enforces this gate on all five hosts.
  The [read-only public replay workflow](development.md#replay-a-signed-public-cli-production-release)
  reuses the production verifier after authenticating the public downloads and matching the staging receipts.
  [Windows production package evidence](../acceptance/ci_acceptance.md#windows-zlib-14-production-package-verification-cli06-03-2026-12-13).
  [Linux and macOS production package evidence](../acceptance/ci_acceptance.md#linux-and-macos-zlib-14-production-package-verification-cli06-03-2026-12-13).
  Its fixture coverage must reject another executable hash, a foreign host, skipped/partial tests, bad inputs,
  timeouts and crashes. Preserve the stage/finalizer receipt's digest binding when extending verification output.

Start from the implemented command shape, using paths resolved by the native verifier:

```text
<extracted-cli> --json port build zlib --archive <pinned-zlib-1.4.tar.gz> --host-tools <verified-bundle> --host-tools-sha256 <manifest-sha256> --project <configured-project>
```

This uses an explicitly supplied source archive; automatic registry resolution/source download is not introduced.
The verifier must:

1. Bind the executable SHA-256 to `release.json`, and acquire/verify the exact selected signed SDK and Host Tools.
2. Build zlib into an empty port store; verify recorded version **1.4**, reviewed recipe/source digests, host/target,
   compiler identity, SDK identity and static/shared recipe test results. A source-built replacement CLI is forbidden.
3. Run `port verify` and a warm repeated `port build`; prove cache reuse without mutation of accepted items.
4. Use the port provider in consumer projects and link/run static and shared consumers. Check the real runtime
   closure without producer/build/store fallbacks beyond the explicitly selected dependency view. In particular,
   Windows uses the recipe's PE `libz.so.1.4` name, not an assumed `zlib1.dll`; inspect PE characteristics/imports.
5. Exercise wrong archive/Host Tools pins and a tampered store item; failures cannot publish a valid candidate.
6. Repeat the Windows Ctrl-C cases on the actual packaged executable. Retain its executable identity in every receipt.

Keep the five input-gated port suites in source integration as separate regression evidence. Python and native
inspection tools remain test-host inputs; the product gains no Python/CMake/MSYS dependency.

## 4. Freeze and qualify one release candidate (CLI06-04)

The [frozen candidate and rehearsal record](../acceptance/ci_acceptance.md#cli-060-frozen-candidate-and-production-rehearsals-cli06-04-2026-12-13)
records the passed gates for `09dc4bc0ac8b0c635758aad5505108cfefc95473` and the five rehearsal drafts.

| Host key | Native runner | Initial input baseline |
| --- | --- | --- |
| `linux-x64` | `ubuntu-26.04` | SDK 0.6.0 + `20261211.linux-x86_64.1` |
| `linux-arm64` | `ubuntu-26.04-arm` | SDK 0.6.0 + `20261211.linux-aarch64.1` |
| `macos-arm64` | `macos-15` | SDK 0.6.0 + `20261211.macos-aarch64.1` |
| `win-x64` | `windows-2022` | Replace with the published Ctrl-C-qualified SDK/Host Tools identities as required by step 2 |
| `win-arm64` | `windows-11-arm` | Replace with the published Ctrl-C-qualified SDK/Host Tools identities as required by step 2 |

All initial Host Tools names have the `v0.6.0-hosttools.` prefix. Full current pins live in
`.github/ci/pins.json` and `.github/ci/integration-pins.json`; the frozen release commit must contain the finally
adopted pins. Requalify other hosts if common producer inputs change; do not assume a Windows correction requires
every unaffected SDK to be republished. Windows requires actual symlinks; native ARM64 Python/LLVM and the correct
OS import-library architecture are required on `windows-11-arm`.

Freeze a full 40-character commit **S** after version, policy, verifier and pin changes merge. Require the existing
six native CI rows (including the additional Linux compatibility row) and `CI gate`, all five native port suites
on each of the five release hosts, redirects, and both Windows console-cancellation gates for the affected inputs.
Scope-based skips in a focused run do not prove the omitted gates. Record per-suite checks, exits, skips,
toolchain/OS identities and artifact digests, not a generic green badge. Historical diagnostic wording mismatches
must remain identified; fix them or explicitly bound the assertion without masking a real failure.

Rehearse `release.yml` on each host with **S**, `channel: production`, an unused rehearsal serial, no Preview date,
reviewed notes and `dry_run: true`. It packages twice from the same package bytes, verifies on a separate fresh
native runner and stages a rehearsal draft only. Preserve receipts before disposing of specifically identified
rehearsal drafts. Then stage finalizable production candidates from the same qualified **S** with `dry_run: false`.
Neither value of `dry_run` publishes. Record stage-1/stage-2 identities and functional results; do not infer
byte-identical bootstrap binaries from successful execution.

Expected first regular tags are `v0.6.0+linux.x64`, `v0.6.0+linux.arm64`, `v0.6.0+macos.arm64`,
`v0.6.0+windows.x64`, `v0.6.0+windows.arm64`. Archives follow the existing machine-name convention, e.g.
`crt-cli-0.6.0-windows-aarch64.tar.xz`. Check that each tag is unused before choosing its final serial.

## 5. Sign, finalize and verify public bytes (CLI06-05)

Publication is a later explicit owner action. For each exact reviewed draft:

1. Save the successful non-rehearsal staging run/receipt and record **commit, tag, archive digest and reviewer**
   at the existing protected `release` environment. The same owner's approval is a deliberate pause, not independent review.
2. The owner signs the archive and its `SHA256SUMS-*` file offline. Verify both signatures with the existing publisher key
   (SPKI SHA-256 `59218576956e493476bc36f7385d8e01a03ff9b92946a531b013ad3937d43fa2`) before handoff.
   Attach only the expected signatures; keep the staged body, asset bytes and LF line endings unchanged.
3. Run the existing `finalize-release.yml` with `stage_run_id` and its separate approval. It verifies signatures and the
   exact staged identities before publication, then re-downloads the assets. A rehearsal receipt is ineligible.
4. The finalizer starts a fresh native [public replay](development.md#replay-a-signed-public-cli-production-release)
   for each staged host's public archive. It verifies signatures, sizes, digests and inventory, then repeats SDK
   acquisition, C/C++ cold/test/run/warm checks and the exact-artifact zlib gate with the downloaded executable.
   Windows repeats console Ctrl-C and confirms recovery and no survivors. Retain the public replay artifact
   and the draft verification receipt for each host.

Do not replace failed public assets or advance pins to them. Retain 0.5.0 and the previous accepted SDK/Host Tools;
diagnose a failure and choose a new reviewed release identity for any corrected bytes.

## 6. Consumer adoption, editor replay and closeout (CLI06-06)

After all advertised hosts pass public-byte verification:

- Update the CLI README downloads and version compatibility, release procedure, HISTORY and owning acceptance records.
  The ledger must distinguish source CLI, staged package and re-downloaded public executable, and name the exact
  SDK/Host Tools producer revisions and manifests, source/recipe hashes, toolchain/OS and all test receipts.
- A bootstrap/SDK-consumer pin promotion is **a separate reviewed change**, not a side effect of publication.
  Inspect `crt-cli/.github/ci/pins.json` and `crt/.github/ci/sdk-pins.json`; move only the intended CLI entries to
  verified 0.6.0 assets, re-download/check pins and require PR and main CI. Preserve project locks and root `crt.lock`.
- Keep VSIX 0.5.0 unless the tested API/UX requires a change. Replay that exact installed VSIX with CLI 0.6.0 and
  the selected SDK on its three existing editor hosts. Check explicit CLI path/version, capabilities, Workspace Trust,
  build consent, C/C++ Build/Test/Run/Doctor, Project Info and compile-command/clangd parity. Do not add a Port UI
  merely to qualify CLI port builds. Verify terminal Ctrl-C and Stop Task separately before making either editor claim.
  Editor acceptance is separate from the five-host standalone CLI gate; do not advertise the new editor combination early.
- Synchronize the CRT handoff and SDK-04 with linked immutable evidence. Check only the completed CLI06 tasks;
  retain checked items and prior failed receipts. Update STATUS only on a separate explicit request.

Full SDK installation, SQLite/libpng resolution, general self-upgrade, Marketplace/Open VSX publication and new
editor architectures are outside this release increment. They do not replace either of the two mandatory features.

## Current decision and next executable increment

**CLI06-01** has [native console-event evidence for both Windows architectures](../acceptance/ci_acceptance.md#windows-console-ctrl-c-candidate-cli06-01-2026-12-11).
The current correction uses CRT `1382161d` and candidate SDK integration artifacts. Under **CLI06-02**, select and qualify
the signed public replacement SDK identities before freezing CLI 0.6.0. The final CLI package gate repeats the console
cases with the actual release executable.
