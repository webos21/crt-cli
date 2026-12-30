# HISTORY: CRT-CLI Completed Work

Reverse-chronological, dated record of completed work. Current and planned
steps belong to [TODO](TODO.md). Designs, procedures, and measured acceptance
keep their own detailed records under [docs](docs/README.md).

Dates identify when the work was completed or documented. Add a span when work
crosses days; include commit/reproduction references when available without
inventing commits or test results. This file keeps the current month's
detailed entries. [October](docs/history/HISTORY-2026-10.md) and
[November](docs/history/HISTORY-2026-11.md) are summarized in the
[monthly archive](docs/history/README.md), with original Git records.

## 2026-12-31

### Pass the temporary directory to Windows applications

Windows `app-run` now inherits `TEMP` and `TMP`, which `run` and `test` use.
CLI 0.7.0 passed neither, so an application's temporary directory became
`USERPROFILE`; with a 76-character profile the Full SDK Web test failed with
`load=FAIL`, because CRT could not create its AF_UNIX socket there. With the
same profile, store and project, the fixed CLI passed. Control and build
children are unchanged.

Verified on Windows x64 only, from a copy of the sources on base `9bac4ad` plus
this change, built by the public CLI 0.7.0 against Dev SDK 0.6.0: the CLI's own
test passed (1129 native checks and the other suites; port suites skipped
without their inputs). Other hosts and a release are not covered. CRT's own
handling of a long temporary directory is unchanged.

## 2026-12-30

### Publish CLI 0.7.0 with Full SDK support on five native hosts (P2-04)

The owner signed the five staged packages; finalization published them and the
public-download replay passed on every host, including Dev/UI/Web with the
signed Full SDK 0.6.0 serial 2. CLI 0.6.0 releases are unchanged.
[Tags, runs, digests and the VF06 handoff](docs/compatibility.md#cli-070-public-release-with-dev-and-full-sdk-060-p2-04-2026-12-30).

### Rehearse the CLI 0.7.0 release on five native hosts (P2-04)

Commit `7f00a3f` packaged and verified on Linux x64/arm64, macOS arm64 and
Windows x64/arm64, including the Full SDK replay from the extracted
executable. Nothing was staged or published.
[Runs and digests](docs/acceptance/sdk_install_acceptance.md#packaged-executable-full-sdk-gate-p2-04).

### Require the Full SDK replay from the packaged executable (P2-04)

Production release verification now runs the Dev/UI/Web Full SDK replay with
the extracted executable, and staging requires that evidence. Added the 0.7.0
release notes. No package was built or published. See
[acceptance](docs/acceptance/sdk_install_acceptance.md#packaged-executable-full-sdk-gate-p2-04).

## 2026-12-29

### Qualify the signed Full SDK 0.6.0 serial 2 with one CLI candidate (P2-03)

Signed acquisition and the Dev/UI/Web applications passed on Linux x64/arm64,
macOS arm64 and Windows x64/arm64. The Windows `web-test` failure came from the
replay harness passing `SYSTEMROOT` to a case-sensitive CLI. See
[acceptance](docs/acceptance/sdk_install_acceptance.md#public-full-sdk-060-serial-2-on-five-native-hosts-p2-03).

### Forward Wayland session variables to Linux application runs

Linux `app-run` forwards the present `XDG_RUNTIME_DIR` and
`WAYLAND_DISPLAY` values to application and test processes. A locally
built CLI with the signed public Full SDK 0.6.0 serial 2 passed visible
UI and Web launch from installed VSIX 0.5.0.
[Replay and artifact identities](docs/acceptance/sdk_install_acceptance.md#linux-wayland-app-run-follow-up).

## 2026-12-28

### Close the Full SDK candidate application and recovery replay (P2-02)

The unchanged Linux and Windows x64/arm64 Full candidates passed ten app
cases and two forced recovery cases per host across runs `52197406339`
and `52208199850`. The Windows follow-up fixed the harness path comparison
only and verified both Web C API and actual WebView execution with the same
bytes. Together with the macOS app and Dev controls this closes P2-02;
signed SDK/CLI qualification remains open.
[Receipts and limits](docs/acceptance/sdk_install_acceptance.md#full-sdk-native-application-and-recovery-replay-p2-02-closeout).

### Consume Full SDK components and launch packaged WebView (P2-02)

The native project driver consumes component compile/link policy, and Web
targets receive worker and resource paths from the verified installed SDK.
The unchanged macOS candidate passed static/shared GFX, Media, Skia and UI
and a real WebView smoke (HTML, JavaScript, pixels). The public Dev 0.6.0
selection and lock remained compatible.
[Native evidence and limits](docs/acceptance/sdk_install_acceptance.md#component-and-web-runtime-replay).

## 2026-12-27

### Install and select the native Full SDK (P2-01)

The release-pinned Full profile uses the existing immutable SDK store, with
a receipt that also binds its producer and profile sidecar. Selection is
explicit through the project or pinned acquisition descriptor; Dev defaults
and lock format 1 are unchanged. A source-built macOS arm64 CLI passed local
installation and selection and explicit HTTPS acquisition with the existing
CRT Full candidate. See the
[replay and limits](docs/acceptance/sdk_install_acceptance.md#full-sdk-installation-and-selection-macosarm64-p2-01).

## 2026-12-14

### End with 128 + signal between two child jobs

The CLI restored the default signal actions whenever it owned no child, so a signal between two jobs ended it by the
signal. The handlers now stay installed after the first child and exit with 128 + signal at once when no child is owned.
A new `native-test` case reproduced the old behavior and passes on Windows/x64, with the full 42/42 cancellation replay;
[record and limits](docs/acceptance/ci_acceptance.md#signal-between-two-child-jobs-2026-12-14). Windows/arm64 passes
`native-test` (1128 checks) too, the arm64 cancellation replay with a CLI built from `main` passes 40/40, and the pull
request's CI passed on all six native legs. For the intermittent
Windows/arm64 zlib rerun hang, the replay now records command lines, CPU time and port job logs at a timeout and can
repeat only the cancel-and-rebuild case (`rerun_rounds` in `integration.yml`). Twenty rounds with the published CLI
0.6.0 on native Windows/arm64 [passed 140/140 without a hang](docs/acceptance/ci_acceptance.md#windowsarm64-zlib-rerun-repetition-2026-12-14),
so the cause is still unknown. The slow-compiler UCRT fallback also needed `-isystem` instead of `-imsvc` there.

The signal item is closed: Windows/x64 (42/42) and Windows/arm64 (40/40) cancellation replays with a CLI built from the
change pass, and the other hosts passed the pull request's CI. The zlib rerun hang moved to a
[Planned watch item](TODO.md#windowsarm64-zlib-rerun-hang-watch); it is resumed only if the symptom reappears.

### Close the CLI 0.6.0 release and Dev SDK adoption

Close CLI06-00 through CLI06-06. The [release plan](docs/guides/cli_0_6_0_release_plan.md),
[candidate qualification](docs/acceptance/ci_acceptance.md#cli-060-frozen-candidate-and-production-rehearsals-cli06-04-2026-12-13)
and [public replay](docs/acceptance/ci_acceptance.md#cli-060-signed-publication-and-public-replay-cli06-05-2026-12-13)
record the five signed CLI releases and zlib 1.4 qualification. The CLI bootstrap and CRT SDK consumer pins moved in
[crt-cli#94](https://github.com/webos21/crt-cli/pull/94) and [crt#74](https://github.com/webos21/crt/pull/74).
The installed VSIX 0.5.0 workflow and application Run cancellation passed on Linux/x86_64, macOS/arm64 and Windows/x64.
[Compatibility record](docs/compatibility.md#cli-060-release-artifacts-with-the-public-dev-sdk-060-on-five-hosts-2026-12-13).

Dev SDK adoption is complete for the five-host 0.6.0 scope of D7-02. The
[adoption ledger](docs/compatibility.md#dev-sdk-060-adoption-exercised-combinations-d7-02-2026-12-10) records the
native C/C++ and port-suite evidence and the earlier CLI 0.5.0 replays. The wider D7-02 scope remains in
[Planned](TODO.md#d7---developer-tool-integration).

### Verify Windows CLI cancellation with the public SDK replacements (SDK-04)

The signed CLI 0.6.0 packages with Dev SDK `v0.6.0+windows.x64.2` and `v0.6.0+windows.arm64.2` passed the native
running-job cancellation cases on both Windows hosts, including console Ctrl-C and owned process cleanup. The first
arm64 public replay reached cancellation and cleanup, then stalled on the zlib rebuild. A second replay of the same
public bytes passed 42/42. The original Dev SDK 0.6.0 replay remains in the adoption ledger, along with the console
Ctrl-C limitation it exposed. The two Windows investigations are in
[TODO](TODO.md#windowsarm64-zlib-rerun-hang-watch) and [HISTORY](#end-with-128--signal-between-two-child-jobs).
[Public package evidence](docs/acceptance/ci_acceptance.md#cli-060-signed-publication-and-public-replay-cli06-05-2026-12-13) ·
[CRT SDK-04](https://github.com/webos21/crt/blob/638eacb72898c4ffe160114d50658663bdd92c42/TODO.md#windows-cli-cancellation).

### Close CLI06-06 with the Windows x64 installed VSIX replay

Verify the signed VSIX 0.5.0 with the public CLI 0.6.0 and signed Windows/x64 Dev SDK replacement
in an isolated profile. Both ordinary and CRT Run task terminals deliver Ctrl-C with exit 130.
Stop Task ends the Run task. Two rounds per path leave zero owned survivors, preserve the lock
and allow a successful rerun. With earlier Linux and macOS passes and both consumer pin promotions,
the editor combination is verified on the three supported hosts.
[Compatibility record](docs/compatibility.md#windowsx64-installed-vsix-050-with-cli-060-2026-12-14).

### Verify macOS VSIX Run cancellation with public CLI 0.6.0 (CLI06-06)

The signed VSIX 0.5.0 uses the public CLI 0.6.0 executable directly with the signed Dev SDK 0.6.0 on macOS/arm64.
Integrated Bash terminal Ctrl-C, CRT Run task terminal Ctrl-C, and Stop Task pass two rounds each with no surviving
owned processes, no lock changes, and a successful rerun. [Compatibility record](docs/compatibility.md#macos-arm64-installed-vsix-050-with-cli-060-2026-12-13).

## 2026-12-13

### Advertise CLI 0.6.0 and replay the installed VSIX on macOS (CLI06-06, partial)

The README downloads and the compatibility record move to the public 0.6.0 archives, with the Windows/arm64 hang stated.
The published VSIX 0.5.0 passes 43/43 with CLI 0.6.0 and Dev SDK 0.6.0 on macOS/arm64. Two editor hosts remain.
[Record](docs/compatibility.md#cli-060-release-artifacts-with-the-public-dev-sdk-060-on-five-hosts-2026-12-13).

### Publish CLI 0.6.0 on five hosts (CLI06-05)

The owner signed the five production drafts staged from `09dc4bc` and approved each finalization. All five
`v0.6.0+<host>` releases are public. Linux x64, Linux arm64, macOS arm64 and Windows x64 pass the public replay at
the first attempt. Windows arm64 first failed 38/41 because the `port build zlib` rerun after cancellation hung for
900 s; a second replay of the same bytes passed 42/42. The cause is open.
[Record](docs/acceptance/ci_acceptance.md#cli-060-signed-publication-and-public-replay-cli06-05-2026-12-13).

### Qualify the frozen CLI 0.6.0 candidate and rehearse production staging

Commit `09dc4bc0ac8b0c635758aad5505108cfefc95473` passed native CI, ports and redirects across the release hosts.
Both Windows architectures passed console cancellation and the exact rehearsal archives passed ConPTY.
All five production `dry_run: true` runs created verified rehearsal drafts under serial 90.
[Frozen candidate evidence](docs/acceptance/ci_acceptance.md#cli-060-frozen-candidate-and-production-rehearsals-cli06-04-2026-12-13).

### Connect signed public CLI downloads to the native package verifier

Production finalization now starts a read-only replay on the release's native host. The replay verifies signed public
bytes against the staging receipts before running the existing C/C++ and zlib package checks. Verified the public download,
dual-signature and inventory checks on all five published 0.5.0 packages.
[Public replay preparation](docs/acceptance/ci_acceptance.md#signed-public-cli-replay-preparation-cli06-03-2026-12-13).

### Verify zlib 1.4 with the Linux and macOS CLI 0.6.0 production packages

The Linux x64, Linux arm64 and macOS arm64 verify-only runs exercised independent static and shared consumers with
the extracted CLI. Loader records confirmed the shared port library. All three runs accepted unchanged warm reuse and
refused wrong source bytes, a wrong Host Tools pin and a tampered store item. Staging requires these checks on each host.
[Package verification evidence](docs/acceptance/ci_acceptance.md#linux-and-macos-zlib-14-production-package-verification-cli06-03-2026-12-13).

### Verify zlib 1.4 with both Windows CLI 0.6.0 production packages

The x64 and arm64 verify-only release runs build and execute independent static and shared consumers with the extracted CLI.
Both runs prove unchanged warm reuse, reject wrong source and Host Tools pins in an empty store, and reject the altered item
on both explicit verification and warm reuse. Staging now requires the Windows port evidence for the exact package.
[Package verification evidence](docs/acceptance/ci_acceptance.md#windows-zlib-14-production-package-verification-cli06-03-2026-12-13).

### Verify physical Ctrl-C in Windows Terminal on arm64

Replay the exact ARM64 CLI 0.6.0 package from `415cd0b` on native Windows 11 26H2 with Terminal `1.25.3131.0`.
Physical Ctrl+C and direct ConPTY both exit 130, end the same-console control, leave zero owned survivors,
keep the unrelated process alive during the check and rerun the shell successfully.
[ARM64 keyboard evidence](docs/acceptance/ci_acceptance.md#local-windowsarm64-terminal-replay-2026-12-13).

### Verify physical Ctrl-C in Windows Terminal on x64

Use the exact Windows x64 CLI 0.6.0 candidate from `415cd0b` in an interactive Windows Terminal
session. Press Ctrl+C after the process tree is ready. The CLI exits 130, all owned descendants
exit, the unrelated process survives, and the same shell command reruns successfully.
[Windows keyboard evidence](docs/acceptance/ci_acceptance.md#windows-pseudoconsole-and-terminal-input).

### Replay the Linux and macOS CLI 0.6.0 candidates and Windows ConPTY

Verify the Linux x64, Linux arm64 and macOS arm64 production archives from `415cd0b` on separate
native runners. Acquire the signed SDK, build and reuse zlib 1.4, and run static and shared consumers with
the exact packaged executable. Apply Ctrl-C through a native ConPTY input pipe on Windows x64 and arm64
and match the archives, exit 130, owned-process cleanup and successful rerun.
[Candidate and keyboard replay evidence](docs/acceptance/ci_acceptance.md#native-cli-060-candidate-and-keyboard-replay-cli06-04-2026-12-13).

## 2026-12-12

### Verify both Windows CLI 0.6.0 candidate archives

Build production archives from `415cd0b` on x64 and arm64 and verify the exact extracted executables on fresh native
runners. Both pass 42/42, including CTRL_C_EVENT with owned process cleanup and rerun, and zlib 1.4 rebuild, static and
shared round trips, and warm reuse after canceling configure and make. Match both archive and executable identities
to the saved package and verification receipts.
[Windows archive evidence](docs/acceptance/ci_acceptance.md#native-windows-060-candidate-archives-cli06-04-2026-12-12).

### Adopt signed Windows Dev SDK replacements

Independently verify the 12 public files and six publisher signatures for each Windows Dev SDK replacement from CRT
`3d051f66`. Merge the exact x64 and arm64 pins in [#80](https://github.com/webos21/crt-cli/pull/80) and
[#81](https://github.com/webos21/crt-cli/pull/81). Both Windows redirect replays pass 54/54. The combined native integration
runs all five port suites with 270 checks on each Windows host.
[SDK pin and integration evidence](docs/acceptance/ci_acceptance.md#signed-windows-dev-sdk-replacements-for-console-ctrl-c-cli06-02-2026-12-12).

### Merge the Windows console cancellation fixes

CRT [#71](https://github.com/webos21/crt/pull/71) merged at `3d051f66` and CLI
[#77](https://github.com/webos21/crt-cli/pull/77) merged at `fcbb756` after their native CI gates passed.
A final candidate replay at the CLI pull request head passed 40/40 on both Windows hosts, including the zlib rerun
after cancellation. [Artifact identities and test scope](docs/acceptance/ci_acceptance.md#windows-console-ctrl-c-candidate-cli06-01-2026-12-11).

### Locate the ARM64 cancellation replay hang (CLI06-01 follow-up)

The ARM64 full replay of `48771767424` stopped in the rerun of `port build zlib` after a canceled configure; its cause is not known. The replay driver now records a hung command and its processes instead of waiting for the outer limit. A local x64 `port` run passes 13/14; the failure shows that `SIGTERM` between two child jobs ends the CLI by its default action. After restoring the full case selection (`20c3de7`), `48815865583` passes 40/40 on Windows x64 and arm64; the one ARM64 hang remains unexplained. [Record](docs/acceptance/ci_acceptance.md#windows-console-ctrl-c-candidate-cli06-01-2026-12-11).

## 2026-12-11

### Verify native Windows console Ctrl-C with a corrected SDK (CLI06-01)

The new console assertions fail on both public-SDK runners in `48768588170`: Windows terminates the CLI and leaves the
nested shell tree and C app running. CRT `1382161d` queues real console Ctrl-C as `SIGINT` into the signal pump. The CLI
uses the owned Windows group's SIGTERM channel with bounded forced cleanup and exits 130. Candidates from CRT run
`48768403460` pass the native console assertions in `48774550834` on x64 and arm64. Each host observes the shell's
children and grandchildren before the event, requires zero owned survivors and repeats the shell and C app successfully. Local and hosted
x64 full replays pass 40/40; the ARM64 full replay in `48771767424` later hit its one-hour timeout and is not diagnosed. The release still needs public, signed corrected SDK pins and exact CLI package verification.
[Results and artifact identities](docs/acceptance/ci_acceptance.md#windows-console-ctrl-c-candidate-cli06-01-2026-12-11).

### Prepare the CLI 0.6.0 release plan

Synchronize the clean CRT `854bee34`, CLI `4d82db9` and VSIX `182058a` main checkouts with fast-forward-only pulls and review their
release histories, signed public assets and existing native evidence. Record the gap between the implemented zlib 1.4 adapter and published
CLI 0.5.0, and between source port suites and the packaged executable's C/C++-only release verification. The owner requires working Windows
console Ctrl-C on both architectures: keep it as a release blocker, require linked CRT/PAL and consumer tests, and promote corrected immutable
producer inputs before freezing the CLI candidate. The plan covers exact-package zlib verification, five-host qualification, offline signing,
public-byte replay and separate editor/pin adoption. This completes planning only; no runtime test, hosted dispatch, release or pin change is claimed.
[Ordered work and acceptance gates](docs/guides/cli_0_6_0_release_plan.md).

### Adopt the signed CRT Host Tools 0.6.0 pins

The five integration pins moved to `v0.6.0-hosttools.20261211` ([crt-cli#76](https://github.com/webos21/crt-cli/pull/76), merged as `4d25097`). Source `b7953f4` passes all five native port suites on all five hosts, and Windows
programmatic cancellation passes 36/36 on x64 and arm64, now with shells that take `SIGTERM` and run `trap` handlers. Console Ctrl-C still leaves the job running, and published CLI 0.5.0 was not replayed with these bundles. [Record](docs/acceptance/ci_acceptance.md#host-tools-060-pin-adoption-2026-12-11).

### Replay the Dev SDK 0.6.0 on Windows/arm64 and test cancellation (D7-02, CRT SDK-04)

Published CLI 0.5.0 with the signed `v0.6.0+windows.arm64` SDK passes the C/C++ workflow, SDK-free execution (16/16), diagnostics (37/39 and 40/42, the two known relative-path wording cases) and the installer replay (101/101), and refuses `port build zlib` as documented. A CLI built from `4be50c0`
against the same SDK passes 36/36 cancellation cases; console Ctrl-C leaves the job running, as on x64. The stand-in compiler needed a Universal-CRT startup (`tools/native/windows_start_nocrt.c`) because this host's Build Tools carry no arm64 C runtime. With it the published replay is complete on all five hosts, so the
Dev SDK 0.6.0 adoption item is checked. The Ctrl-C decision is open. [Record](docs/acceptance/lifecycle_acceptance.md#windowsarm64-dev-sdk-060-replay-2026-12-11).

## 2026-12-10

### Replay the Dev SDK 0.6.0 on Windows/x64 and test cancellation (CRT SDK-04)

Published CLI 0.5.0 with the signed `v0.6.0+windows.x64` SDK passes the C/C++ workflow, SDK-free execution (16/16), diagnostics (37/39, the two known relative-path wording cases) and the installer replay (101/101), and refuses `port build zlib` as documented. A CLI built from `c9f0db4` against the same SDK passes 36/36 cancellation cases with the new
`tools/replay_cancellation_windows.py`, a CRT signal sender and a slow native compiler: `run` programs end in about 32 ms, shells and compilers after the 2 s grace, nothing is left and state is unchanged. **Console Ctrl-C does not cancel:** it ends the CLI and leaves the job's processes. The installer driver was updated for the lock file the store keeps by design.
Windows/arm64 is open. [Record](docs/acceptance/lifecycle_acceptance.md#windowsx64-dev-sdk-060-replay-2026-12-10).

### Replay the Dev SDK 0.6.0 on macOS/arm64 with the published and the source CLI

Published 0.5.0 acquires the signed `v0.6.0+macos.arm64` SDK and passes the C/C++ workflow, 19 cancellation,
install-recovery and diagnostic probes and 2 terminal and offline Doctor probes. It refuses `port build zlib` as
documented. Source `a3a2145` passes `ci_bootstrap.py`, the same 21 probes, the five port suites and zlib 1.4
configure/make cancellation with recovery.
[Record](docs/acceptance/lifecycle_acceptance.md#macosarm64-dev-sdk-060-replay-2026-12-10).

### Replay the Dev SDK 0.6.0 on Linux/aarch64 with the published and the source CLI

There is no CLI 0.6.0 (the source version is 0.5.0), so the signed `v0.6.0+linux.arm64` SDK ran with two CLI inputs. Published 0.5.0: terminal Ctrl-C 3/3, SDK-free execution 17/17, diagnostics 23/24 (the relative `cc` message predates the correction) and cancellation 47/60, where all 13 failures are `port build zlib` refused by its adapter table (the documented unsupported pair). Source `b5f77e3`: `ci_bootstrap.py` passes, the five port suites pass with zlib 1.4, cancellation 80/80, diagnostics 24/24 with 1 skipped. Not covered: Windows cancellation and the other hosts.
[Record](docs/acceptance/lifecycle_acceptance.md#linuxaarch64-dev-sdk-060-replay-2026-12-10).

### Adopt the Dev SDK 0.6.0 pins with zlib 1.4 port support (D7-02, partial)

The CLI accepts the reviewed zlib 1.4 recipe ([crt-cli#71](https://github.com/webos21/crt-cli/pull/71)), the five hosts pin the
signed Dev SDK `v0.6.0` ([crt-cli#72](https://github.com/webos21/crt-cli/pull/72)), and the integration pin test compares
against the 1.4 recipe and now runs in required CI ([crt-cli#73](https://github.com/webos21/crt-cli/pull/73)). The source-built
CLI passes the native workflow and port suites on all five hosts. Published CLI 0.5.0 passes C/C++ on Linux x64 and does not
support `port build zlib` with this SDK. The published replay on the other four hosts remains open in [TODO](TODO.md).
[Record](docs/compatibility.md#dev-sdk-060-adoption-exercised-combinations-d7-02-2026-12-10).

## 2026-12-02

### Close the standalone CLI 0.5.0 release queue

The [Windows/arm64 public archive replay](docs/acceptance/lifecycle_acceptance.md#windowsarm64-public-050-archive-replay-2026-12-02)
completes the five-host SDK-free and diagnostic review (D6-02/D6-03).
The Windows/arm64 published binary passes 16/16 SDK-free checks and 40/42
diagnostics. The relative-path wording is corrected in current source
(42/42), not in the published archive. Windows process cancellation is
outside the supported 0.5.0 CLI scope.

D7-02 closes for this release: the [CLI and SDK ledger](docs/compatibility.md#cli-050-release-artifacts-with-the-public-dev-sdk-050-on-five-hosts-2026-12-02)
records five published pairs, the Host Tools replay and hosted tool evidence;
the [published VSIX record](docs/compatibility.md#vsix-050-identity-and-the-verified-editor-hosts-2026-12-02)
links the exact archive and its three installed editor replays. The
[extension's required CI check](https://github.com/webos21/crt-vscode/blob/main/HISTORY.md#close-v4-02)
is complete. This retires only the 0.5.0 queue; general SDK and CLI lifecycle,
editor-host expansion and later compatibility entries remain Planned.

### Verify the public Windows/arm64 0.5.0 archive (D6-02, D6-03)

The shared lifecycle preparation and `replay_lifecycle_windows.py` gained a `win-arm64` host (they refused ARM64), and the exact signed `v0.5.0+windows.arm64` archive was replayed natively on Windows/arm64. The archive and its checksum file verify under the pinned key; the pinned signed Dev SDK
installs with `signature_verified`. SDK-free execution under a restricted token with the checkouts, SDK, sources and store unreadable passes 16/16 (an ARM64 PE, 30 files, one executable, no DLL, direct imports `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`, only the packaged executable run).
Missing-input diagnostics, including the Windows OS SDK inputs, pass 40/42 with the published executable and 42/42 with current source; the two failures are the relative-path wording gap that the published archives still carry. With this record every sub-item of D6-03 is checked, and D6-03 is checked.
[Record](docs/acceptance/lifecycle_acceptance.md#windowsarm64-public-050-archive-replay-2026-12-02).

### Verify the installed 0.5.0 VSIX on Windows/x64 (D7-02)

The owner's `crt-vscode-0.5.0.vsix` (`5eeaeab4...1fea`) was installed with `code --install-extension` into an empty private profile on Windows 11 x64 with VS Code 1.147.0, the clangd extension 0.6.0 and clangd 22.1.8, next to the published `v0.5.0+windows.x64` CLI and the signed Dev SDK. The extension loads from the installed
directory and its files equal the archive. 52 recorded checks pass: Restricted Mode with an empty SDK store (no CLI call beyond the version probe), trust grant, revoke and re-grant with the editor's buttons, build consent and cancellation, C and C++ Doctor, cold and warm Build, Test, Run, Problems, the compilation database and clangd. The window's input trace holds only the driver's 18 clicks. The editor dispatched no `sdk` or `fetch` command.
Two harness assertions are retained as superseded (clangd does not load in Restricted Mode; the Find clangd offer needs the extension disabled). The row is in the [ledger](docs/compatibility.md#windowsx64-installed-vsix-050-candidate-2026-12-02); the extension's hosted CI gate stays open in V4-02. No product code changed.

### Verify the public Windows/x64 0.5.0 archive (D6-02, D6-03)

New `tools/replay_lifecycle_windows.py` (and a `win-x64` host in the shared lifecycle preparation) replays the exact signed `v0.5.0+windows.x64` archive. SDK-free execution under a restricted token with the checkouts, SDK, sources and store unreadable passes 16/16: version, help, self Doctor, the manifest pin and a wrong pin, a refused first build with no tools; only the
packaged executable ran, and its direct imports are `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`. Missing-input diagnostics, including four Windows OS SDK cases, pass 40/42 with the published executable; the two failures are the relative-path wording gap that the Linux archives share, and current source (`ff891ce`, built by the published CLI) passes 42/42. No network denial is claimed on Windows. Windows/arm64 is open.
[Record](docs/acceptance/lifecycle_acceptance.md#windowsx64-public-050-archive-replay-2026-12-02).

### Verify the installed 0.5.0 VSIX on Linux/x86_64 (D7-02)

The owner's `crt-vscode-0.5.0.vsix` (the macOS candidate, SHA-256 `5eeaeab4…1fea`) was installed with `code --install-extension` into an empty private profile on Ubuntu 26.04
with VS Code 1.148.0, the clangd extension 0.6.0 and clangd 21.1.8, next to the published Linux/x86_64 CLI and signed Dev SDK. Restricted Mode with an empty SDK store, trust and Build cancellation start no
build; the C++ and C projects pass Doctor, first Build, Test, Run, warm reuse and the compilation database; clangd completes, navigates and reports the compiler's error position. The editor dispatches no
`sdk` command. The row is in the [ledger](docs/compatibility.md#linuxx86_64-installed-vsix-050-candidate-2026-12-02); the Windows/x64 VSIX row and the extension's hosted CI gate stay open in V4-02.

### Verify the public Linux/x86_64 0.5.0 archive (D6-01, D6-02, D6-03)

Ran the repository's four Linux published-archive replays for the first time on Linux/x86_64 with the exact signed public CLI and Dev SDK, prepared from the pins and signatures.
Cancellation, failure, interrupted install and `port build zlib` cancellation pass 80/80 and Ctrl-C typed on a pseudo-terminal 3/3. The archive runs in Bubblewrap without the SDK, sources, LLVM and network (18/18, one
executable run, no `DT_NEEDED`). Missing-input diagnostics pass 26/27 with two installed SDKs; the failure is the relative-`cc` wording that the published archives still carry (corrected on `main` by #67).
The Windows exact-archive diagnostics and the Linux/x86_64 and Windows/x64 installed VSIX rows stay open; this host has no VS Code.
[Native replay](docs/acceptance/lifecycle_acceptance.md#linuxx86_64-public-050-archive-replay-2026-12-02).

### Say how to correct a relative tool path in `.sdk.json`

A relative `cc`, `cxx`, `linker`, `ar` (or `sdk_root`, `sdk_source`, `os_sdk`, `sdk_contract`) in an SDK config now fails with the file, the key and the value read, and the correction: `SDK config cc must be an absolute path, but <file> has "clang"; correct cc in that file to an absolute path`. Doctor, build and configure share the check. The native test covers all eight keys (993 to 1041 checks; red with the old source, green with the new one), and the diagnostics replay with the new build passes 24/24 with 1 skipped. The dated Linux/aarch64 record keeps its 25/26 result. D6-01 parent item checked.

### Move the Linux published-archive replays into the repository

The four probes of the Linux/aarch64 record and their native compiler stand-in are now `tools/replay_cancellation_linux.py`, `replay_diagnostics_linux.py`, `replay_terminal_cancel_linux.py`,
`replay_sdk_free_linux.py` and `tools/native/slow_compiler.c`, with `tools/replay_lifecycle_common.py` preparing a work tree from the repository's pins: no digest or host path is a constant, and the CLI
archive digest comes from the release's signed `SHA256SUMS`. The case functions are unchanged (a `diff` against the originals shows only docstrings and one constant). On Linux/aarch64 the moved tools
reproduce the earlier results (80/80, 3/3, 25 of 26, SDK-free 19 against 20 because the hidden folders differ). A new unit test, `test_replay_lifecycle_common.py`, refuses a checksum or archive signed
by another key; it caught that the first version of the shared signature check ignored `verify_file`'s `False` result. Not run on Linux/x86_64.
[Guide](docs/guides/development.md#replay-the-published-archive-on-linux-d6).

### Verify the public Linux/aarch64 0.5.0 archive (D6-01, D6-02, D6-03)

The exact signed public CLI and Dev SDK were downloaded, checked against the ledger and `pins.json` and verified under the pinned publisher key (all six signatures). Cancellation, failed-build and
interrupted-install probes pass 80/80, with Ctrl-C typed on a pseudo-terminal for `run` and a blocked first build (3/3); every probe first proves the process it expects to stop was alive. The same CLI against the
RC1 SDK, which lacks the [signal and `fork()` corrections](https://github.com/webos21/crt/pull/38), gives the same outcomes on the 65 cases both runs have, and the CLI does not use the corrected
`raise()`/`kill()` of the calling process; the native suites pass 993/221/114/147 with both SDKs. A separate Bubblewrap job runs the package with the SDK, sources, LLVM and network hidden (20/20, one
executable run). Missing-input diagnostics pass 25 of 26 checks: a relative `cc` in `.sdk.json` is named but its correction is not. Harness errors found on the way are listed in the record; none was in the product.
The probe scripts are not in the repository.
[Native replay](docs/acceptance/lifecycle_acceptance.md#linuxaarch64-public-050-archive-replay-2026-12-02).

### Verify the public macOS 0.5.0 archive and installed VSIX candidate

The exact signed public CLI acquired the signed public SDK and passed the
C/C++ workflow. Terminal Ctrl-C, direct signals, blocked builds, interrupted
SDK installation and real zlib cancellation stop the owned work and allow
recovery. A separate Seatbelt job runs the package without the SDK, store,
sources or developer tools. Missing SDK, LLVM and macOS SDK diagnostics
preserve project state. [Native replay](docs/acceptance/lifecycle_acceptance.md#macos-arm64-public-050-archive-replay-2026-12-02).

The same CLI/SDK pair passes 43 checks with the installed VSIX candidate
on macOS/arm64. The ledger records its retained archive digest and keeps the
Linux/x86_64 and Windows/x64 VSIX rows open. The production job logs and
pre-staging native receipts also supply the hosted compiler identities.
[Installed VSIX](docs/compatibility.md#macos-arm64-installed-vsix-050-candidate-2026-12-02) ·
[Hosted tools](docs/compatibility.md#hosted-compiler-and-linker-evidence-2026-12-02).

### Publish CLI 0.5.0 on five hosts (D6-04, D6-01, D7-02)

Staged five production drafts from `1c94fe3` after a hosted Integration run, five
dry-run rehearsals and the reviewer's approval, cross-checked package, verify,
receipt and draft digests, restored the draft bodies that had been saved with CRLF
line endings, and published the five signed releases through `finalize-release.yml`
(2026-12-02). The downloaded public bytes and ten signatures verify. On
Linux/x86_64 the exact production archive and public SDK passed the cancellation,
failed-build, interrupted-install and `port build zlib` cancellation replays
(31/31 and 12/12). The ledger records the five artifact rows. The installed
VSIX and the Linux/aarch64, macOS and Windows cancellation replays stay open.
[Record](docs/acceptance/ci_acceptance.md#cli-050-production-staging-and-linuxx86_64-cancellation-replay-2026-12-02).

## 2026-12-01

### Qualify the first Linux/x86_64 CLI 0.5.0 candidate (D6-04)

Added the production version and per-host release names, and pinned the
published Linux/x86_64 SDK for candidate builds. The
[local qualification](docs/acceptance/ci_acceptance.md#linuxx86_64-cli-050-production-candidate-2026-12-01)
records the native CI, deterministic archive and the packaged CLI's
signature-checked acquisition and C/C++ replay. The hosted release gate
and publication were completed later in the
[0.5.0 production run](docs/acceptance/ci_acceptance.md#publication-2026-12-02).
