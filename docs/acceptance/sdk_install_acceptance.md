# D2 Local SDK Installer Acceptance

Contract: [CLI design section 3](../design/crt_cli.md) (immutable store, transactional install) and the CRT
[install metadata](https://github.com/webos21/crt/blob/main/docs/design/sdk_development_contract.md#install-metadata-format-1-crt-31)
(format 1). Scope: local archives and the explicit Full acquisition delta below;
no automatic updates, project-lock migration or CLI self-upgrade.

## Full SDK installation and selection, macOS/arm64 (P2-01)

The macOS candidate was built with the public Dev SDK 0.6.0 from a scratch
checkout based on CLI `77fa13bc4e411a4fc76a5eab326ca29b41544e2c` plus the
P2-01 changes. It used the **same unpublished** SDK-02.4c inputs that the
public CLI had refused, without repacking or changing the SDK:

| Input | SHA-256 |
| --- | --- |
| macOS CLI candidate executable | `8bfc50d056c1ac60d2dc777f3b6d7187b8075692b269951d7944288ebec7b47c` |
| Full release manifest (local SDK-02.4c rehearsal) | `cdcc0302fa76a555c595dd7d3530759462770c3c299a1f37e6e500ac58b19927` |
| `crt-v0.6.0-full.ci.51898035498.1-macos-aarch64-06-web.tar.xz` | `8610678ca08c08d73013bdeee7ed5d3b116d1e6b7d0688dc15320b4a23d5fa7f` |
| Full extracted content | `04cb5e68488aaa6919a53621eab990731a7efc095c877c194a94f2fc53aad06e` |
| Full portable toolchain | `39d94fd2e9b6c61f81b2c6d414c0b2c84f283cb71570a7adcb49ca610a2292fb` |
| Public Dev 0.6.0 content | `0a60afc9e65b0ab7e1d953ebfb247b7e4eccf435ea23b6f1b5eeaea89dd7ff32` |

- `tools/replay_full_sdk_macos.py`: **23/23** with both producer and consumer
  checkouts hidden and network denied by Seatbelt. Full installed, listed,
  verified, and was selected by exact content identity. The lock retained
  the Full profile, native target, content and contract digests. A locked
  basic C++ project built, tested and ran. Dev and Full appeared together;
  the default still selected Dev, a Dev project rejected a Full reference,
  and an existing lock from the released CLI was byte-identical after a
  warm build with the candidate. A Full manifest without its contract was
  rejected.
- `tools/replay_sdk_acquire_macos.py --full-sdk`: **11/11** with the same
  assets via a private loopback HTTPS fixture, with the source trees and
  private test key directory hidden. A Full descriptor fetched the manifest,
  contract and archive; exact offline reuse made zero fetches. A Dev-default
  descriptor made no payload requests, and a Dev project rejected a Full
  descriptor before making any request.
- Native `sdk-store-test` (124 checks) and `archive-test` (221) passed.
  The synthetic store fixture also proves **same-version** coexistence,
  preserving the previous Dev receipt; the two real input versions above
  are deliberately different. Missing bindings and altered profile or
  toolchain pins fail closed.

Local logs and identities: CRT `out/sdk-02-4d-macos/p2-01-native-final/`
and `p2-01-https-final/`. This is a macOS P2-01 candidate replay, not
public adoption, a five-host qualification, or confirmation that the CLI
yet consumes the upper-runtime policies under P2-02.

## Full SDK application preflight, macOS/arm64 (P2-02)

Reused the exact CLI executable and unpublished SDK inputs from P2-01 on
macOS 27.2.1 with Xcode 27.3. The CLI app-building sources match the merged
CLI `00a9dec` (`#98`); the SDK producer was `109c8249`. Seatbelt hid both
checkouts, denied networking, and blocked undeclared interpreters/build tools.
The CLI installed the pinned Full SDK into a private store. Each test
project selected it by content digest and declared the native Xcode tools
explicitly (Clang, Clang++, Darwin ld and ar). No SDK compiler wrapper or
hand-written linker flags were added to the CLI projects.

| Application | Shared CRT linkage | Static CRT linkage |
| --- | --- | --- |
| GFX software frame | Created a hidden native window and submitted a software frame | Link failed on CoreGraphics and Objective-C symbols |
| Media WAV demux/decode | Decoded an 8 kHz mono WAV with the packaged runtime | Link failed on FFmpeg symbols |
| Core UI | Pixel, widget and 40-cycle lifecycle checks passed | Same checks passed |
| Skia CPU raster | Link failed on `SkSurfaces::Raster` and other Skia symbols | Same failure |
| Web C API | Loaded `libcrtweb` and checked its API version; no worker exercised | Not applicable; shared-only API |
| Packaged WebView example | Build rejected `crtui_skia` because the flat library map has no shared variant | Not attempted |

All five passing application/linkage cases completed
`new --sdk-profile full`, explicit `configure --sdk <content-sha256>`,
`build`, `test`, `run`, project Doctor (binding check), and an offline warm
build with zero executed actions and a byte-identical lock. The UI check
is a renderer smoke, not an interactive window acceptance run.

The [CRT producer replay](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#full-portable-toolchain-contract-sdk-024b)
used the same SDK bytes and exercised Skia and WebView directly from the
portable contract. The CLI currently resolves only `libraries` entries,
so it misses the ordered link inputs, system arguments, compiler options
and driver policies under `full.components`. In particular, the SDK
explicitly supports linking the static UI Skia companion into a shared
CRT application; treating that companion as a requested dylib is incorrect.
Consume that component contract and apply `full.web_runtime` to worker,
font and resource resolution before repeating the native WebView launch.
This preflight did not exercise interruption/recovery, owned-worker cleanup
or a new Dev replay; it does not close P2-02.

Local logs and receipts: CRT `out/sdk-02-4d-macos/p2-02-preflight/` and the
corrected GFX replay under `p2-02-gfx/`. The latter supersedes the first
GFX attempt, which had a syntax error in the temporary fixture.

### Component and Web runtime replay

The CLI now resolves Full component closures and the packaged Web runtime
policy. The same macOS arm64 host and unpublished SDK inputs above passed
all ten application/linkage cases with the updated CLI (local executable
SHA-256 `eeeb3a414aca4cc35613c540ad718d420122f0b94b43bec9e998417ed786364a`):

- GFX software frame, Media WAV decode, Skia CPU raster and core UI renderer:
  all four passed with both static and shared CRT linkage.
- Shared Web C API: version probe passed. Static selection was refused
  at configure, before linking.
- Shared WebView: the packaged browser example built with the static UI
  Skia companion and shared CRT/GFX dependencies. Both CLI `test` and
  `run -- --smoke` reported `load=pass pixels=pass script=pass` using
  the installed host, worker layout and fontconfig. No worker from the
  replay's SDK path remained after exit.

The passing cases reused their warm build with zero executed actions and
unchanged locks; project Doctor validated the binding. The Seatbelt
replay hid producer/CLI source and build trees, denied undeclared
interpreters/build tools, and allowed Unix-socket IPC for WebView only,
not IP traffic. The Python harness orchestrates these checks outside the
restricted consumer process. It supplies only the test source and WAV,
not headers, libraries, worker paths or linker flags. Non-Web app-run
environments had no Web variables. Separately, the P2-01 native replay
passed 23/23 with the updated CLI, retaining the public Dev 0.6.0 default,
byte-identical Dev project lock, and zero-action Dev warm rebuild.

Reproduce with `tools/replay_full_apps_macos.py --cli <staged-cli>
--full-release <sdk-02.4c-assets> --crt-source <crt-checkout>
--manifest-sha256 <P2-01-manifest-sha256> --output <new-results-directory>`.
Local evidence: CRT `out/sdk-02-4d-macos/p2-02-apps-final/` (per-command
JSON/stderr and summary) and `p2-02-dev-control/`. This supersedes the
preflight app failures above. Forced interruption/recovery was not part of
the macOS run; the hosted replay below records that coverage separately.

## Full SDK native application and recovery replay (P2-02 closeout)

The unpublished SDK-02.4a archive and extracted content pins were retained:
CRT run `51918060321` for Linux x64/arm64 and `51898035498` for Windows
x64/arm64. The producer's SDK-02.4c collector attached portable toolchain
and install metadata without repacking the archives. The native CLI
executables were the tested stage-2 artifacts from
[PR #99 CI](https://github.com/webos21/crt-cli/actions/runs/52191300191)
(PR head `22e5540`, CI checkout `1bca6b8`, merged as `e64d1f9`).

| Host | CLI executable SHA-256 | Portable toolchain SHA-256 |
| --- | --- | --- |
| Linux x64 | `fb99c236aeb7408b8f9a26fd41570575004cd35e5194b0970ee4c054d8415708` | `bf8dca067b66afcefb11449bb0e9664d0cde649b9b1b62d80ae51b6aff463f13` |
| Linux arm64 | `c326c6026c5f388a661838775375e33ddaffda5825e36421f925734493d8103f` | `9fffb4a461677d62abab1963e145bada8d86d40aaf5281003a3ef97b05a06500` |
| Windows x64 | `8199eda208134c2cbe1085e382802e4ce334e223be9774b50bea4dcdf25ab993` | `ee2a9ff03e1f059a64a5a4684982a3d2063e14e584aa4680f74afa8cae1cac57` |
| Windows arm64 | `74d5f59c2146eb85b3dcbcab4f99af27642c227c33ac149c878fe8b8c1906e18` | `c1b36d5e57fa1cc41693e4f93cc4928b0fc07ac6e1a74b6ec339250147a6849a` |

[Native run 52197406339](https://github.com/webos21/crt-cli/actions/runs/52197406339)
passed ten app/linkage cases and two forced recovery cases per Linux host.
Both Windows hosts passed eight app/linkage cases and both recovery cases.
The Windows Web C API and WebView built, but the harness incorrectly
compared a mixed-separator directory string to a normalized one and
stopped before execution. The test-only
[Windows follow-up 52208199850](https://github.com/webos21/crt-cli/actions/runs/52208199850)
compared paths with `PureWindowsPath` and ran just those two Web cases on
each Windows host. The CLI, SDK archive, extracted content, portable
contract and local release manifest digests matched the first run.

- **Apps (10/10 per host):** GFX software-frame submission, Media WAV
  decode, Skia CPU raster and core UI rendering each passed with static
  and shared linkage. Shared Web C API passed its version probe; the
  separate-process WebView passed HTML load, JavaScript and pixel checks
  through both `test` and `run -- --smoke`. The Windows receipts confirmed
  that only the direct Web C API adds the private DLL directory to the
  application's startup PATH. All positive cases passed project Doctor
  and warm rebuild with zero executed actions and an unchanged lock.
- **Recovery (2/2 per host):** forcibly stopping installation during
  extraction published no SDK. `sdk recover` removed the dead transaction
  and a fresh install verified. Forcibly stopping the CLI during build
  left an unkeyed partial object; retry recompiled and relinked, ran the
  recovered program, and kept the lock. The test supervisor terminated the
  parked compiler; this is not evidence of automatic worker cleanup after
  an uncatchable CLI kill.

These hosted commands used a fresh SDK store, explicit native tools and
app builds from the installed SDK only. Python orchestrated outside the
CLI app builds. The hosted runners did not repeat the macOS source-hiding
and network-denial controls. The macOS normal Web worker shutdown and the
Dev 0.6.0 control are recorded above.

Reproduction entry point:
[`tools/replay_full_candidate_native.py`](https://github.com/webos21/crt-cli/blob/c7a35e23882af68fabd259669c50b483a4936cc6/tools/replay_full_candidate_native.py)
(`prepare`, then `replay`; use `--windows-web-only` for the Windows follow-up).
Local receipts are under CRT `out/p2-02-native-reports-52197406339/` and
`out/p2-02-native-reports-52208199850/`. This closes P2-02's unpublished
candidate workflow, not signed SDK/CLI qualification or publication (P2-03/04).

## Public Full SDK 0.6.0 serial 2 on Linux x64 (P2-03)

On 2026-12-29, Ubuntu 26.04.1 LTS x86_64 (glibc 2.43) used Ubuntu LLVM
21.1.8 and the reviewed Linux x64 stage-2 CLI candidate from
[CI 52191300191](https://github.com/webos21/crt-cli/actions/runs/52191300191).
The CLI build commit was `1bca6b8cf05994039431fad5ea5d3f55ec78e366` and
its executable SHA-256 was `fb99c236aeb7408b8f9a26fd41570575004cd35e5194b0970ee4c054d8415708`.

| Input | Verified SHA-256 |
| --- | --- |
| [Public Full SDK serial 2](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bfull.linux.x64.2) release manifest | `985f85cc7d5cfb4e383661dd644a15f33176c2dbf9cb597d4d0cfd829dca3b63` |
| Full SDK archive | `9584ffd318b17b26730ff63bdd42f967b087ec2890280bbfeaa884e0811ac042` |
| Installed Full SDK content | `5e6b230d7347e1dfe8a8bf82cc085338baa1ac4e13be67fa4acf929cfcb4a304` |
| Full portable toolchain | `1e166f635d4ddfead7f3893121323fcff941425fd09595dd19bcf94f9fadbbb4` |

Explicit HTTPS `sdk acquire` installed the release from an empty private store.
It reported `signature_verified` for the archive and zero downloads on exact
reuse. Independent verification checked the publisher signatures on the
manifest, archive and toolchain. Same-version signed Dev and Full SDKs listed
together and passed `sdk verify` before and after the editor replay. Default
selection picked Dev. A Full project rejected the Dev SDK with its unresolved
lock intact. Explicit Full selection and editor first build recorded native
target, profile, content and toolchain identities. Warm builds reused every
action and preserved the resolved Full and Dev locks.

**Original candidate result.** The hosted CLI app-run environment dropped
`XDG_RUNTIME_DIR` and `WAYLAND_DISPLAY`. Both visible apps built through
installed VSIX 0.5.0 and then exited 1 without a window. The same binaries
exited 0 with those two variables added to the CLI-reported environment.
Test-only fixtures supplied those variables explicitly for subsequent editor
runs. Local receipts and the baseline controls are under the editor
checkout's `out/vf06-full-060-2-linux-x64/results/`.

### Linux Wayland app-run follow-up

The local CLI built from `057ca3cce04e46dd4656750da17b6df558a67a6d` with the
Wayland environment change used signed Dev SDK 0.6.0 and Ubuntu LLVM
21.1.8. The executable SHA-256 is
`b6b0f170c6a3224ddd5c224ce86c5611086a09c5cbe14f4f88ef477949e6127d`.
It acquired the same public Full SDK serial 2 from the exact pinned HTTPS
inputs in a fresh private store and reported `signature_verified`.

Linux application and test processes inherit `XDG_RUNTIME_DIR` and
`WAYLAND_DISPLAY` when present. Environment checks covered the installed
Full UI and Web projects, the Dev project, the absent-variable case, and
the control and app-build profiles. Inherited values stay out of the
diagnostic result. Web host, worker and font paths still come from the
selected SDK contract. The Linux native suite passed 1,057 checks and
the Editor API suite passed 389 checks.

Using the installed signed VSIX 0.5.0 with VS Code 1.151.1, the source-built
CLI passed visible UI and Web Build, Test and Run. The fixture sources
contained no Wayland variable assignments. Both projects passed terminal
Ctrl-C and Stop Task, then relaunched with unchanged project locks.
The Linux x64 desktop result applies to this local CLI build. P2-03 replay
on the other hosts and P2-04 publication remain open. Local CLI build and
test receipts are in `out/wayland-app-run-linux-x64/results/`; editor
receipts are in the editor checkout's
`out/vf06-full-060-2-wayland-linux-x64/results/`.

### Hosted public Full SDK replay

The [Full SDK pins](../../.github/ci/full-sdk-pins.json) identify the signed
0.6.0 serial-2 release, archive, manifest, toolchain, and installed content
for each of the five native hosts at [CRT producer publication](https://github.com/webos21/crt/blob/fcbb95d51f0a5e5e2b24ea6d3e16eb94fd9c8a90/docs/acceptance/release_qualification.md#full-sdk-060-serial-2-public-releases).
The replay uses per-host stage-2 executable digests from the successful
[main CI run 52470418407](https://github.com/webos21/crt-cli/actions/runs/52470418407)
at `1da44fd3c902779d9c728f3dd70c01d4f34d1632`.

[Replay public Full SDK](../../.github/workflows/replay-full-sdk.yml) runs
Linux arm64, macOS arm64, Windows x64 and Windows arm64. Each job verifies
the public manifest and toolchain signatures and runs the pinned CLI's
HTTPS acquire with the archive signature. It checks same-version Dev/Full
selection, project Doctor, warm build and unchanged locks, then verifies
the installed SDKs again. The UI renderer and shipped WebView smoke check
pixels and the native Web worker path on hosted runners. The Linux x64
desktop replay above covers visible-window presentation and editor tasks.

The per-host `full-sdk-replay-<host>` artifact contains the exact input
identities, native tool versions, CLI results and per-command logs. A local
replay uses `python3 tools/ci_full_sdk_replay.py --host <host> --work
<new-directory>` with `--llvm-bin` on Linux or Windows. It requires access
to the retained CI artifact for the pinned executable.

## Linux/x86_64 isolated replay (2026-11-03)

`tools/replay_sdk_install_linux.py` runs every CLI call in bubblewrap: user/ipc/uts/net namespaces (no network), read-only
root, source and producer trees hidden, cleared environment with an empty PATH, private `/tmp`, one writable directory
(store + sentinel tree). The PID namespace is shared on purpose: lock/transaction owners are PIDs, and a fresh PID
namespace per run would recycle small PIDs. Inputs: the dev archive and `release-manifest-dev-linux-x86_64.json` of a
`crt-dev-release` **rehearsal** (tag `v0.0.1-rehearsal.1`, uncommitted code in a scratch clone; not a release candidate),
CLI = the seed dev-loop binary (not a self-built, SDK-only CLI). Result: **48/48 checks**, evidence retained outside the
repositories (`result.json`, work tree).

| Area | Checks |
| --- | --- |
| Install from pinned manifest | identity equals the promised one; one SDK directory; `.staging`/`.locks` empty; `list`, `verify`; reinstall idempotent; host recomputation of the identity equals the manifest's |
| Immutability | flipped byte in an installed file: `verify` fails, reinstall refuses ("immutable"); restoring the byte passes |
| Tampered inputs | flipped archive byte, extra trailing byte, wrong pinned manifest digest: refused, nothing published |
| Hostile archives (digest supplied) | traversal, absolute path, absolute/escaping symlink, write-through symlink, hard link, device node, case collision, not an SDK: refused; no SDK, no staging, no locks; nothing outside the store; sentinel tree unchanged |
| Interruption | SIGKILL during extraction: nothing published, leftovers present, `recover` removes them, next install and `verify` pass |
| Concurrency | two parallel installs with `--lock-wait`: both succeed (one new, one already installed), one SDK, bookkeeping empty |
| Read-only store | refused |
| Zip | a zip of the same SDK installs with the identical identity; `verify` passes |

The first run exposed a harness error (killing only bwrap's process group left the CLI running, so `recover` correctly
kept its live transaction); the replay now kills the CLI by its command line. The harness failing there is also evidence
that `recover` does not remove a live owner's transaction.

## macOS/arm64 isolated replay (2026-11-04)

`tools/replay_sdk_install_macos.py` is the Seatbelt counterpart of the Linux driver. Every CLI call runs under a profile
with no network, writes denied everywhere except one scratch directory (the SDK store plus a sentinel tree) and a private
temporary directory, the CRT and CLI checkouts and the producer worktree denied for reading and writing, and a cleared
environment (empty `PATH`). Seatbelt cannot make the root read-only or give each run a private `/tmp`, so the write
boundary is the deny rule and escapes are also searched for afterwards. macOS has no PID namespaces; lock and transaction
owners are ordinary PIDs. A read-only store is a store whose directory the profile denies writing. The interruption case
finds the CLI by its command line (`ps`) and kills it with SIGKILL.

Inputs: a **rehearsal** `crt-dev-release` of clean CRT `53b1a80` (`feat(sdk): ship xz port and install metadata in
Development SDK releases`) built natively in a detached worktree with tag `v0.0.1-rehearsal.2` (not a Git tag, not a release
candidate). Its `release-manifest-dev-macos-aarch64.json` (SHA-256 `fed6e5db...e52b`) carries install metadata format 1 for
`crt-v0.0.1-rehearsal.2-macos-aarch64-dev.tar.xz` (6,673,896 bytes, SHA-256 `7446cb5e...aa20`): 2,786 entries (2,598 files,
178 directories, 10 symlinks), 116,934,449 uncompressed bytes, identity `80bfe046...e1da`. The SDK ships `liblzma`
(static and shared). The CLI is **self-built and SDK-only**: the bare executable of the macOS contract replay of the same SDK
(`f1d9f925...d688`, 3,876,216 bytes, imports only `libSystem`, no RPATH): 16 sources, cold self-build 16 executed / 0
reused, unchanged rebuild 0 / 16, previous-binary bootstrap loop (stage1 and stage2 identical in code and data; only
`LC_UUID` and `__LINKEDIT` differ), native suite 807 checks plus 158 archive and 66 SDK-store checks, SDK-hidden
help/version/doctor.

Result: **48/48 checks**, the same cases as the Linux table above, evidence in `result.json` and the retained work tree
(outside both repositories). macOS-specific points: the case-collision archive (`A` and `a`) is refused although the default
APFS volume is case-insensitive; an interrupted install leaves recoverable staging that `recover` removes, after which a new
install and `verify` pass; two parallel installs give one new and one already-installed result with one SDK directory and
empty bookkeeping; a zip of the installed SDK reproduces the identity.

An earlier invocation of the driver stopped at an argument error (its work directory was inside a hidden checkout); no CLI
call had run. Nothing in the CLI changed for this replay.

## Windows/x64 isolated replay (2026-11-04)

**Pass, native Windows/x64; local/unpromoted.** `tools/replay_sdk_install_windows.py` is the Windows counterpart of the Linux and
macOS drivers. Every CLI call runs through CRT's `crt_windows_trace`: a restricted token naming a per-run SID, an empty `PATH`,
redirected stdio and a job object that records every process the call starts. The work directory (the store, a sentinel tree,
hostile archives; Hangul and spaces in its name) is private to that SID, and a native probe built with the SDK under test
proves the CRT checkout, the CLI sources, the producer clone and the SDK/source of the CLI build unreadable under it. Windows has
no network namespace and no read-only root, so **network denial is not claimed**: the `sdk install` command has no network path,
and the recorded images are only `crt-cli.exe` and `conhost.exe`. A read-only store is a directory whose ACL gives the run SID read
access only. The interruption case reads the transaction's recorded PID from `.staging/*/txn.json` and kills it with `taskkill /F /T`.

### Inputs

| Input | Identity |
| --- | --- |
| Host | Windows 11 Pro 10.0.26100 x64, LLVM/Clang 22.1.8, Windows SDK imports `10.0.28000.0/um/x64`, Developer Mode on (not changed) |
| Producer | clean CRT [`1ee0379`](https://github.com/webos21/crt/commit/1ee037923ef6a3460c6f99c6e426d294fe5b7025) (CRT `a48000c` plus the three Windows fixes below), fresh clone, `CRT_RELEASE_TAG=v0.0.1-rehearsal.3` (not a Git tag, nothing uploaded) |
| Producer gate | `crt-development-sdk-test` exit 0; `crt-c-test` 168 of 169 pass, one skip (`fork_heap_snapshot_test_runs`), 317 s; `crt-dev-release` exit 0 |
| Release asset | `crt-v0.0.1-rehearsal.3-windows-x86_64-dev.zip`, 146,453,507 bytes, SHA-256 `fc3eeb74...810b` |
| Release manifest | `release-manifest-dev-windows-x86_64.json`, SHA-256 `fe86e1d1...5886`; install metadata format 1: `zip`, root `dev`, 2,917 entries (2,736 files, 181 directories, 0 symlinks), 402,317,041 bytes, identity `075d5eb3...2c4d` |
| CLI | the **self-built, SDK-only** executable of the Windows contract replay of that SDK: SHA-256 `9948bcd9...fe2d`, 29,552,640 bytes, imports only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`; source `2df5610` plus the edits described below (source export `90e1ec49...4ad1`) |
| CLI build | 16 sources; cold self-build 16 executed / 0 reused, warm 0 / 16; native suite 857 checks, archive test 151 and SDK-store test 66 checks; 503 recorded processes, no forbidden image; SDK-hidden help/version/doctor |

### Result: 62/62 checks

The same cases as the Linux and macOS tables, with Windows-specific hostile names, and the archive formats exchanged (the Windows
release asset is a zip, so the variant is a tar.xz of the installed SDK): install from the pinned manifest gives the promised
identity (`v0.0.1-rehearsal.3-075d5eb36d10`), one SDK directory and empty bookkeeping, list/verify pass, a reinstall is idempotent, and
the host recomputation of the identity (CRT's `crt_sdk_install_metadata`) equals the manifest's; a flipped byte in an installed file
is detected by `verify` and a reinstall refuses to replace it; a flipped archive byte, a trailing byte and a wrong pinned manifest
digest are refused with nothing published. Fourteen hostile archives are refused with no SDK, staging or lock left and nothing outside
the store: path traversal, absolute path, drive-letter path, reserved device name (`con.txt`), alternate data stream (`file.txt:stream`),
absolute and escaping symlinks, write through a symlink, hard link, device node, case collision, not-an-SDK, and the zip forms
(backslash traversal, drive letter, `NUL.txt`). Killing the installing process mid-extraction publishes nothing and leaves
recoverable leftovers; `recover` removes them, then a new install and `verify` pass. Two parallel installs with `--lock-wait`
give one new and one already-installed result, one SDK and empty bookkeeping. A read-only store is refused with nothing written, and
a tar.xz of the installed SDK installs with the identical identity. The input files are unchanged by every run.

**Windows lock-owner semantics.** Lock and transaction owners are PIDs checked with `kill(pid, 0)`. On CRT's Windows PAL it
reports a killed owner as dead (`recover` and the next install take over its leftovers) and a live installer as alive (the second
parallel install waits and then reports the SDK as already installed). The `lzma` link name resolves through the `lzma.lib` alias
the xz port installs, and the runtime is `bin/liblzma-5.dll`.

### What the replay found

Three **producer** defects stopped the Windows Development SDK before any CLI call, so they are fixed in CRT with commits
[`f9dc911`](https://github.com/webos21/crt/commit/f9dc911) and [`1ee0379`](https://github.com/webos21/crt/commit/1ee037923ef6a3460c6f99c6e426d294fe5b7025): `tools/build_dev_sdk.py` recorded the nonexistent
`lib/lzma.dll` instead of `bin/liblzma-5.dll` as the xz runtime artifact, so `verify_dist` rejected the SDK ("missing xz shared
runtime: liblzma"); the Windows shared consumer lane never linked `liblzma.dll.a`; and `crt_sdk_install_metadata` let Windows raise
`OSError` instead of `ValueError` for an escaping symlink target. Two **CLI** items were needed: `archive.cpp` and the tar fixture passed a
`std::filesystem::path` to `std::ifstream`/`std::ofstream`, which the imported libc++ rejects on Windows (the code now passes
`path.string()`, as `core.cpp` already did), and `archive_test` asserted POSIX mode bits that CRT does not report on Windows
(those checks now run on the other hosts only; the product still sets the bits where the host has them). Retained, not adopted:
a producer build that reused an older libc++ source cache (rejected by CRT as non-canonical), and two CLI replays that stopped at the compile
error and at the mode-bit assertion. The first two full installer runs were 61/62 because the driver's "nothing escaped" search
matched the legitimate libc++ header `escaped_output_table.h` of the installed SDK; the driver now looks for the exact hostile name.

### Evidence and limits

Raw evidence (logs, `result.json`, per-call stdout/stderr, process images, the failed attempts) is under the ignored
`out/windows-d2-20261104/`; `bin/win-x64/crt-cli.exe` is replaced by the self-built executable above and the previous
bytes are kept there. Windows/x64 only. This is a rehearsal release asset, not a published release. Mode bits and
execute permissions have no Windows counterpart in this record. The positive symlink path is covered only by `archive-test` (Developer
Mode is on); the Windows Development SDK contains no symlinks. Not run: Windows/arm64, a restricted-token network boundary, disk-full and
power-loss behavior, Full-stage archives and the path where Developer Mode is off.

## Linux/aarch64 isolated replay (2026-11-04)

**Pass, native Linux/aarch64; local/unpromoted.** The unchanged `tools/replay_sdk_install_linux.py` runs every CLI call in
bubblewrap as on x86_64: user/ipc/uts/net namespaces (no network), read-only root, the CRT checkouts and the CLI sources hidden,
cleared environment with an empty `PATH`, private `/tmp`, one writable directory (store plus a sentinel tree), shared PID namespace.
Nothing in the CLI changed for this replay.

### Inputs

| Input | Identity |
| --- | --- |
| Host | Ubuntu 26.04 aarch64 QEMU guest (Linux 7.0.0-42), 4 CPU, Clang/LLD/llvm-ar 21.1.8 |
| Producer | clean CRT [`ffd0405`](https://github.com/webos21/crt/commit/ffd0405924e0660b2ed775e2c15b9d6f44e47532) in a detached worktree, preset `linux-host-ninja-debug`, `CRT_RELEASE_TAG=v0.0.1-rehearsal.4` (not a Git tag, nothing uploaded) |
| Producer gate | `crt-development-sdk-test` exit 0; `crt-c-test` 147/147, no skips; `crt-dev-release` exit 0 |
| Release asset | `crt-v0.0.1-rehearsal.4-linux-aarch64-dev.tar.xz`, 9,065,788 bytes, SHA-256 `4058bcae...b9dd` |
| Release manifest | `release-manifest-dev-linux-aarch64.json`, SHA-256 `0cd62bf7...9cbe`; install metadata format 1: `tar.xz`, root `dev`, 2,797 entries (2,602 files, 178 directories, 17 symlinks), 206,258,306 uncompressed bytes, identity `0d11df55...8c48` |
| CLI | the **self-built, SDK-only** executable of the Linux/aarch64 contract replay of that SDK: SHA-256 `fc7842f3...172c`, 15,974,328 bytes, no `DT_NEEDED`, interpreter `/lib/ld-linux-aarch64.so.1`; source `02c6735` |
| CLI build | 16 sources; cold self-build 16 executed / 0 reused, warm 0 / 16; native suite 779 checks, archive test 158 and SDK-store test 66 checks; 24 distinct executed paths in the strace audit, none forbidden; SDK-hidden help/version/doctor; SDK inventory unchanged |

### Result: 48/48 checks

The same cases as the x86_64 table: the install from the pinned manifest gives the promised identity (`v0.0.1-rehearsal.4-0d11df55b226`),
one SDK directory and empty bookkeeping; list/verify pass; a reinstall is idempotent; the host recomputation of the identity equals the
manifest's; a flipped byte in an installed file is detected by `verify` and a reinstall refuses to replace it; a flipped archive byte, a trailing
byte and a wrong pinned manifest digest are refused with nothing published; the hostile archives (traversal, absolute path, absolute and
escaping symlinks, write through a symlink, hard link, device node, case collision, not an SDK) are refused with no SDK, staging or lock left and
nothing outside the store; killing the installer during extraction publishes nothing, `recover` removes the leftovers and a new install and
`verify` pass; two parallel installs with `--lock-wait` give one new and one already-installed result with one SDK directory; a read-only store is
refused; and a zip of the installed SDK installs with the identical identity. The SDK ships 17 symlinks and they survive the
install (the Windows record has none).

### Evidence and limits

Raw evidence (`replay/result.json`, `d2/result.json`, logs, per-call output) is under the ignored `out/linux-arm64-d2-20261104/`;
`bin/linux-arm64/crt-cli` is replaced by the self-built executable above and the previous bytes are kept there. This is a rehearsal release asset, not
a published release. The producer commit contains the aarch64 `faccessat` access-mode fix (`a48000c`). Not run: Windows/arm64, Full-stage archives,
disk-full and power-loss behavior, a published release.

## Windows/arm64 isolated replay (2026-11-04)

**Pass, native Windows/arm64; local/unpromoted.** The unchanged `tools/replay_sdk_install_windows.py` runs every CLI call under CRT's
`crt_windows_trace` as on Windows/x64: a restricted token naming a per-run SID, an empty `PATH`, redirected stdio and a job object that records every
process. The private work directory (Hangul and spaces in its name) holds the store, a sentinel tree and the hostile archives, and a native probe built
with the SDK under test proves the CRT checkout, the CLI sources and the producer clone unreadable under the run SID. As on x64, network denial is not
claimed. No CLI code changed for this replay.

### Inputs

| Input | Identity |
| --- | --- |
| Host | Windows 11 arm64 VM (QEMU, 4 vCPUs, 10.0.26300), LLVM/Clang 22.1.8, Windows SDK imports `10.0.28000.0/um/arm64`, Developer Mode on (not changed); native arm64 shell and Python (an x64 Git Bash configures the x86_64 sources) |
| Producer | clean CRT [`b20a460`](https://github.com/webos21/crt/commit/b20a4604cc131362c2bc564d2263d1676b3a0c5d) in a detached worktree at a short ASCII path, `CRT_RELEASE_TAG=v0.0.1-rehearsal.6` (not a Git tag, nothing uploaded) |
| Producer gate | `crt-development-sdk-test` exit 0 (1,669 s); `crt-c-test` 169 of 169, one skip (`fork_heap_snapshot_test_runs`); `crt-dev-release` exit 0 |
| Release asset | `crt-v0.0.1-rehearsal.6-windows-aarch64-dev.zip`, 141,785,359 bytes, SHA-256 `7b63ccdd...7bec` |
| Release manifest | `release-manifest-dev-windows-aarch64.json`, SHA-256 `488c2ac6...5f95`; install metadata format 1: `zip`, root `dev`, 2,917 entries (2,736 files, 181 directories, 0 symlinks), 398,216,734 bytes, identity `1239f18c...b043b37` |
| CLI | the **self-built, SDK-only** executable of the contract replay of that SDK: SHA-256 `3f587b71...2c52`, 29,425,664 bytes, imports only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`; source is this repository at `13bba78` (driver source inventory `dcb82a50...a90a`) |
| CLI build | 16 sources; cold self-build 16 executed / 0 reused, warm 0 / 16; native suite 870 checks, archive test 151 and SDK-store test 66 checks, all three test executables exit 0; 471 recorded processes over the contract replay, only the declared native tools, the CLI and its generated executables (`clang`, `clang++`, `ld.lld`, `llvm-ar`, `conhost`); SDK-hidden help/version/doctor; SDK inventories unchanged |

### Result: 62/62 checks

The same cases as the Windows/x64 table: install from the pinned manifest gives the promised identity (`v0.0.1-rehearsal.6-1239f18c392c`), one SDK
directory and empty bookkeeping, list/verify pass, a reinstall is idempotent and the host recomputation of the identity equals the manifest's; a flipped
byte in an installed file is detected by `verify` and a reinstall refuses to replace it; a flipped archive byte, a trailing byte and a wrong pinned manifest
digest are refused with nothing published. Fifteen hostile archives are refused with no SDK, staging or lock left and nothing outside the store: path
traversal, absolute path, drive-letter path, reserved device name, alternate data stream, absolute and escaping symlinks, write through a symlink, hard link,
device node, case collision, not-an-SDK, and the zip forms (backslash traversal, drive letter, reserved device name). Killing the installing process
mid-extraction publishes nothing and leaves recoverable leftovers; `recover` removes them, then a new install and `verify` pass. Two parallel installs with
`--lock-wait` give one new and one already-installed result with one SDK and empty bookkeeping. A read-only store is refused with nothing written, and a
tar.xz of the installed SDK installs with the identical identity. The input files are unchanged by every run.

### What the replay found

One **producer** defect stopped the replay before the installer was reached, and it is fixed in CRT with commit
[`b20a460`](https://github.com/webos21/crt/commit/b20a4604cc131362c2bc564d2263d1676b3a0c5d). The contract replay of the first producer (CRT `e3deb32`,
`rehearsal.5`) self-built the CLI and passed 858 native checks, but `archive-test` and `sdk-store-test` aborted (exit 134) with `libc++abi: terminating due to
uncaught exception of type crtcli::Error` at the first `unsafe archive path` they were meant to catch. The throwing frame's caller was a bogus address: the
DWARF CFI of `extract_archive`, which allocates about 149 KB through `__chkstk`, still said `CFA=sp+96` after the `sub sp, sp, x15, lsl #4`. clang enables
asynchronous unwind tables by default for aarch64-w64-mingw32 once `-fhosted` is given (the CLI's native driver compiles programs that way), and LLVM 22.1.8
then omits the CFA adjustment for stack-probed frames; with `-fno-asynchronous-unwind-tables` it emits it, and x86_64 always does. The CRT wrappers now pass
that flag for Windows/aarch64, so the policy the exporter records for the CLI carries it. This is a toolchain issue rather than a CLI one: any CRT-native
program with a frame above the guard page and an exception passing through it was affected. Retained, not adopted: the first producer and its contract
replay (`contract-first-attempt-failed`), and a producer release that was refused because the earlier release output existed (moved aside, not replaced).

### Evidence and limits

Raw evidence (logs, `result.json`, per-call stdout/stderr, process images, the failed first attempt) is under the ignored
`out/windows-arm64-d2-20261104/`; `bin/win-arm64/crt-cli.exe` is replaced by the self-built executable above and the previous bytes (`6fce97e0...787c`) are kept
under `previous/`. Windows/arm64 only. This is a rehearsal release asset, not a published release. Mode bits and execute permissions have no Windows
counterpart in this record; the Windows Development SDK contains no symlinks, so the positive symlink path is covered only by `archive-test`. The CLI
executable is PE machine `0xAA64`; Strawberry Perl (an emulated x64 build) was on `PATH` for the producer builds. Not run: a restricted-token network
boundary, disk-full and power-loss behavior, Full-stage archives and the path where Developer Mode is off.

## Not verified

A release
candidate that is an actual published release; Full-stage archives; disk-full and
power-loss behavior; very large archives beyond the 186 MB dev SDK.

## Toolchain contract and project SDK selection replay (Stage 2, Linux/x86_64, 2026-11-05)

The replay scripts share the cases in `tools/replay_sdk_contract_cases.py`: the contract the release ships is stored beside
the SDK, a project selects the only installed SDK and its contract with no `--sdk` and no `--sdk-contract`, the toolchain
builds, tests and runs, and damage is caught. The store is now `$HOME/.crt/sdks` of the sandbox (HOME is writable
scratch), because `configure` looks there.

| Input | Value |
| --- | --- |
| Release | `crt-dev-release` rehearsal `v0.0.1-rehearsal.3` (scratch clone, nothing uploaded, **uncommitted code**), archive + toolchain contract + manifest |
| CLI | built from this checkout's sources by the committed `bin/linux-x64/crt-cli` against a local, dirty-marked Dev SDK (`--allow-dirty-sdk true`); not a CLI built from the SDK under test |
| Isolation | bubblewrap as above; the project workflow runs the host `clang`, `ld.lld` and `llvm-ar` read-only from the root |

Result: **69/69** (the earlier 48 plus 21 new cases), evidence outside the repositories. New cases: the installation kept the
contract byte for byte; `sdk list` reports it; `configure` selects the only SDK and records identity, contract digest and
`contract_source: store` with no SDK or contract path and no machine path in the lock; `build`, `test`, `run`; a modified
stored contract is refused by the lock and works again once restored; a missing one is reported; `--os-sdk` is refused where
the contract needs none; a release without its contract asset, with a flipped byte and with a trailing byte is refused with
nothing published. Known limit (closed the same day, see "`sdk verify` covers the stored contract" below): `sdk verify` did not cover the
stored contract (a changed contract is caught by a locked project, not by the store); a project that runs `configure` again would lock the changed bytes.

### Other hosts

`replay_sdk_install_macos.py` and `replay_sdk_install_windows.py` run the same cases but were **not executed** on their hosts
in this change; they are written from the Linux script and checked only for syntax. (Update 2026-11-05: the macOS script was
then executed, see the macOS Stage 2 record below.) Both now need the native tools
(`--cc --cxx --linker --ar`), and the release must come from a collector that had the OS SDK at collection time (Xcode;
`CRT_WINDOWS_SDK_LIBPATH`). On Windows the same variable must be set for the replay itself, and the process accounting
accepts images from the tools' directories and the scratch tree during project calls. The macOS case expects the
`macos-xcode-sdk` kind, the Windows case `windows-um-import-libraries`; discovery (`xcrun`, the variable) runs inside the
sandbox, so a Seatbelt or token restriction that blocks it shows up as a failed `configure`, not as a skipped case.

## Toolchain contract and project SDK selection replay (Stage 2, Linux/aarch64, 2026-11-05)

**Pass, native Linux/aarch64; local/unpromoted.** The unchanged `tools/replay_sdk_install_linux.py` (with the shared
`tools/replay_sdk_contract_cases.py`) runs in bubblewrap exactly as on x86_64; the store is the sandbox `$HOME/.crt/sdks`, and the
project workflow runs the host `clang`, `ld.lld` and `llvm-ar-21` read-only from the root. Nothing in the CLI changed for this replay.

| Input | Value |
| --- | --- |
| Host | Ubuntu 26.04 aarch64 QEMU guest (Linux 7.0.0-42), 4 CPU, Clang/LLD/llvm-ar 21.1.8 |
| Release | `crt-dev-release` rehearsal `v0.0.1-rehearsal.5` of **committed** CRT [`78ed80f`](https://github.com/webos21/crt/commit/78ed80f20db967ddb5e9af90462705327fe61d35) (detached worktree, nothing uploaded): `crt-development-sdk-test` and `crt-dev-release` exit 0, `crt-c-test` 147/147. Assets: archive `crt-v0.0.1-rehearsal.5-linux-aarch64-dev.tar.xz` (9,059,308 bytes, SHA-256 `89f6437e...aa70`), contract `...-dev-toolchain.json` (403,527 bytes, SHA-256 `8dbb76b9...e9df`), manifest SHA-256 `cf246f85...7ca5`; install metadata format 1: 2,797 entries (2,602 files, 178 directories, 17 symlinks), identity `9f8f07ac...8191` |
| CLI | the **self-built, SDK-only** executable of the Linux/aarch64 contract replay of that SDK, built from this checkout (`9d711d2`): SHA-256 `69118ac1...bfef`, 16,352,720 bytes, no `DT_NEEDED`; cold self-build 16 executed / 0 reused, warm 0 / 16; 841 native, 158 archive and 83 SDK-store checks; 24 distinct executed paths, none forbidden; SDK inventory unchanged |

Result: **69/69** (the earlier 48 plus the 21 Stage 2 cases), first run: the installation kept the contract byte for byte; `sdk list`
reports it; `configure` selects the only SDK and records identity, contract digest and `contract_source: store`, with no SDK or
contract path and no machine path in the lock; `build`, `test` and `run` use the stored contract; a modified stored contract is
refused by the lock and works again once restored; a missing one is reported; `--os-sdk` is refused because the Linux contract needs
none; a release without its contract asset, with a flipped byte and with a trailing byte in it is refused with nothing published.
Compared with the Linux/x86_64 record, the CLI here is built from the SDK under test rather than by a committed binary against a
dirty-marked SDK, and the release comes from committed code. The limit noted there still holds: `sdk verify` does not cover the stored
contract.

Evidence (ignored): `out/linux-arm64-s2-20261105/` (`replay/result.json`, `d2/result.json`, `d2.log`). Not run here: the macOS and Windows scripts.

## Toolchain contract and project SDK selection replay (Stage 2, macOS/arm64, 2026-11-05)

**Pass, native macOS/arm64; local/unpromoted.** `tools/replay_sdk_install_macos.py` with the shared
`tools/replay_sdk_contract_cases.py` runs every CLI call under Seatbelt (no network, writes only to the scratch and private
temporary directories, the CRT and CLI checkouts and the producer worktree denied, cleared environment with an empty `PATH`).
The store is the sandbox `$HOME/.crt/sdks`; the project workflow runs the Xcode `clang`, `clang++`, `ld` and `ar` from the real
root, and `configure` discovers the OS SDK with `xcrun` inside the sandbox.

| Input | Value |
| --- | --- |
| Host | native arm64, macOS 27.2 |
| Release | `crt-dev-release` rehearsal `v0.0.1-rehearsal.6` of **committed** CRT [`784389b`](https://github.com/webos21/crt/commit/784389b) (detached worktree, nothing uploaded): archive (6,675,764 bytes, SHA-256 `bf0d92a1...c1a9`), toolchain contract `crt-v0.0.1-rehearsal.6-macos-aarch64-dev-toolchain.json` (402,864 bytes, SHA-256 `200d9a10...faec`, `os_sdk.kind` = `macos-xcode-sdk`), 02/03 stage-source assets; manifest SHA-256 `c08c25e8...156b`; install metadata format 1, 2,786 entries, identity `72d1b375...0b4c`; all four `SHA256SUMS` entries verify |
| CLI | the **self-built, SDK-only** executable of the macOS contract replay of that SDK, built from this checkout (`da3f3a9`): SHA-256 `acb4f7e1...5b62`, 3,927,832 bytes, imports only `libSystem`; cold self-build 16 executed / 0 reused, warm 0 / 16; bootstrap loop from the previous committed binary (stage1 and stage2 identical in code and data, differing only in `LC_UUID` and `__LINKEDIT`); 869 native, 158 archive and 83 SDK-store checks |
| Producer gate | `crt-development-sdk-test` and `crt-dev-release` exit 0; `crt-c-test` **146/146** (Linux counts 147; one test is host-conditional) |

Result: **69/69**, the same cases as the Linux records: the 48 installer cases and the 21 contract and project-selection cases.
On macOS `configure` selects the only installed SDK and its stored contract, records identity, contract digest, `contract_source:
store` and the OS SDK **kind** (`macos-xcode-sdk`) in `crt.lock`, and keeps the OS SDK **location** (the Xcode `MacOSX.sdk` path)
in the ignored local state only, with no machine path in the lock; `build`, `test` and `run` use the stored contract; a modified
stored contract is refused and works again once restored; a missing one is reported; a non-existent `--os-sdk` directory is
refused; a release without its contract asset, with a flipped byte and with a trailing byte is refused with nothing published.
The limit noted for Linux holds: `sdk verify` does not cover the stored contract.

The first invocation of the macOS driver (`install-replay-r1-cwd`) failed all nine project-workflow cases with `getcwd failed:
Operation not permitted`: the driver ran the CLI from the CLI checkout, which its own profile hides, and the project workflow now
reads the current directory. This is a driver defect, not a CLI one; the driver now starts every call from the work directory.
Nothing else was changed to reach 69/69, and no CLI or producer code changed for this replay.

Evidence (ignored): `out/s2-macos/` in the CRT checkout (`install-replay/result.json`, `replay-cli/result.json`, the failed
`install-replay-r1-cwd/`) and the producer worktree `crt-s2-784389b/out/s2-macos-20261105/`. Not run here: Full-stage
install metadata, a published release asset and promotion.

## Toolchain contract and project SDK selection replay (Stage 2, Windows/arm64, 2026-11-05)

**Pass, native Windows/arm64; local/unpromoted.** This is the first execution of `tools/replay_sdk_install_windows.py` with the shared
`tools/replay_sdk_contract_cases.py`, and the first Windows collection of the portable toolchain contract. Every CLI call runs under CRT's
`crt_windows_trace` as in the D2 record (restricted token naming a per-run SID, empty `PATH`, redirected stdio, job-object accounting; no network
denial is claimed). The store is `%USERPROFILE%\.crt\sdks` of the private work directory (Hangul and spaces in its name), because `configure` looks
there; project calls may start the native `clang`, `ld.lld` and `llvm-ar`, and `CRT_WINDOWS_SDK_LIBPATH` is passed for OS SDK discovery.

| Input | Value |
| --- | --- |
| Host | Windows 11 arm64 VM (QEMU, 4 vCPUs, 10.0.26300), LLVM/Clang 22.1.8, Windows SDK imports `10.0.28000.0/um/arm64`, Developer Mode on (not changed); native arm64 shell and Python |
| Release | `crt-dev-release` rehearsal `v0.0.1-rehearsal.7` of **committed** CRT [`0631131`](https://github.com/webos21/crt/commit/0631131dbced786efff8162817b3c8764ca5f57a) (detached worktree at a short ASCII path, nothing uploaded): archive `crt-v0.0.1-rehearsal.7-windows-aarch64-dev.zip` (141,785,345 bytes, SHA-256 `976150ba...6294`), contract `crt-v0.0.1-rehearsal.7-windows-aarch64-dev-toolchain.json` (441,104 bytes, SHA-256 `08ae2c51...1d68`, `os_sdk.kind` = `windows-um-import-libraries`), manifest SHA-256 `167f3260...2b4e`; install metadata format 1: `zip`, 2,917 entries (2,736 files, 181 directories, 0 symlinks), 398,216,734 bytes, identity `c4b35201...1233` |
| Producer gate | `crt-development-sdk-test` exit 0 (2,339 s); `crt-c-test` 169 of 169, one skip (`fork_heap_snapshot_test_runs`); `crt-dev-release` exit 0 (78 s) |
| CLI | the **self-built, SDK-only** executable of the Windows contract replay of that SDK, built from this repository at `b03d127`: SHA-256 `a366b26a...21f8`, 30,089,728 bytes, PE machine `0xAA64`, imports only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`; cold self-build 16 executed / 0 reused, warm 0 / 16; 932 native, 151 archive and 83 SDK-store checks, all three test executables exit 0; 487 recorded processes, only the declared native tools, the CLI and its generated executables; SDK inventory unchanged |

Result: **83/83** on the first run of the corrected sources (the Windows installer cases are 62, plus the same 21 contract and project-selection cases as the 69 of
the other hosts): the installation kept the contract byte for byte beside the SDK (`.contracts/v0.0.1-rehearsal.7-c4b352012b42.json`); `sdk list` reports it; `configure`
selects the only installed SDK and its stored contract with no `--sdk` and no `--sdk-contract`, and records identity, the contract digest, `contract_source: store` and the OS SDK **kind**
(`windows-um-import-libraries`) in `crt.lock`, while the OS SDK **location** (`C:/Program Files (x86)/Windows Kits/10/Lib/10.0.28000.0/um/arm64`) stays in the ignored local state and no
machine path is in the lock; `build`, `test` and `run` use the stored contract; a modified stored contract is refused by the lock and works again once restored; a missing one is reported; a
non-existent `--os-sdk` directory is refused; a release without its contract asset, with a flipped byte and with a trailing byte in it is refused with nothing published. The limit noted for
Linux holds: `sdk verify` does not cover the stored contract.

### What the replay found

One **CLI test** defect, fixed in `b03d127`. The first contract replay of the Windows SDK self-built the CLI and passed 932 native and 151 archive checks, but `sdk-store-test` failed
`an SDK without a contract installs`: the test looked at the newly installed SDK as `list()[1]`, and `SdkStore::list()` sorts by directory name, which ends in the content hash. The hash of
that fixture depends on the target, so on `windows/aarch64` the new SDK was evidently not the second entry and the check read another SDK (the sort order itself was not printed; the Linux and macOS
targets pass with the positional lookup). The test now finds the SDK by its identity (`content12`); no product code changed, and the corrected sources pass all 83 store checks, which is the confirmation. Retained, not adopted: the first replay
(`contract-first-attempt-failed`). No producer (CRT) change was needed on this host, and the Windows `@OS_SDK@` discovery worked without one.

### Evidence and limits

Raw evidence (logs, `result.json` files, per-call stdout/stderr, process images, the failed first attempt, the previous binary `3f587b71...2c52` under `previous/`) is under the ignored
`out/windows-arm64-s2-20261105/`; `bin/win-arm64/crt-cli.exe` is replaced by the self-built executable above. Windows/arm64 only: the Windows/x64 run of the same script is not part of this
record. This is a rehearsal release asset, not a published release. The Windows Development SDK contains no symlinks, and there is no network denial or read-only root on this driver.

## Toolchain contract and project SDK selection replay (Stage 2, Windows/x64, 2026-11-05)

**Pass, native Windows/x64; local/unpromoted.** The second Windows execution of `tools/replay_sdk_install_windows.py` with the shared `tools/replay_sdk_contract_cases.py`, run unchanged from the Windows/arm64 record.
Every CLI call runs under CRT's `crt_windows_trace` (restricted token naming a per-run SID, empty `PATH`, redirected stdio, job-object accounting; no network denial is claimed). The store is
`%USERPROFILE%\.crt\sdks` of the private work directory (Hangul and spaces in its name); project calls may start the native `clang`, `ld.lld` and `llvm-ar`, and `CRT_WINDOWS_SDK_LIBPATH` is passed for OS SDK discovery.

| Input | Value |
| --- | --- |
| Host | Windows 11 Pro 10.0.26100 x64, LLVM/Clang 22.1.8, Windows SDK imports `10.0.28000.0/um/x64`, Developer Mode on (not changed) |
| Release | `crt-dev-release` rehearsal `v0.0.1-rehearsal.8` of **committed** CRT [`436b4f2`](https://github.com/webos21/crt/commit/436b4f2e18db4ce2ac5d1eb56d6f2c7b37606296) (detached worktree at a short ASCII path, nothing uploaded): archive `crt-v0.0.1-rehearsal.8-windows-x86_64-dev.zip` (146,110,051 bytes, SHA-256 `2575deb4...f304`), contract `crt-v0.0.1-rehearsal.8-windows-x86_64-dev-toolchain.json` (440,297 bytes, SHA-256 `e9758d59...aeab`, `os_sdk.kind` = `windows-um-import-libraries`), manifest SHA-256 `2ce6c779...30f3`; install metadata format 1: `zip`, 2,917 entries (2,736 files, 181 directories, 0 symlinks), 396,523,706 bytes, identity `e80fa143...7159` |
| Producer gate | `crt-development-sdk-test` exit 0 (1,154 s); `crt-c-test` 169 of 169, one skip (`fork_heap_snapshot_test_runs`); `crt-dev-release` exit 0 (88 s) |
| CLI | the **self-built, SDK-only** executable of the Windows contract replay of that SDK, built from this repository at `f984387`: SHA-256 `c65c6e47...5e8a`, 30,184,448 bytes, imports only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`; cold self-build 16 executed / 0 reused, warm 0 / 16; 919 native, 151 archive and 83 SDK-store checks; 559 recorded processes, only the declared native tools, the CLI and its generated executables; SDK inventory unchanged |

Result: **83/83** on the first run (the 62 Windows installer cases plus the same 21 contract and project-selection cases as the other hosts): the installation kept the contract byte for byte beside the SDK
(`.contracts/v0.0.1-rehearsal.8-e80fa143094e.json`); `sdk list` reports it; `configure` selects the only installed SDK and its stored contract with no `--sdk` and no `--sdk-contract`, and records identity, the
contract digest, `contract_source: store` and the OS SDK **kind** (`windows-um-import-libraries`) in `crt.lock`, while the OS SDK **location** (`C:/Program Files (x86)/Windows Kits/10/Lib/10.0.28000.0/um/x64`) stays in the ignored
local state and no machine path is in the lock; `build`, `test` and `run` use the stored contract; a modified stored contract is refused by the lock and works again once restored; a missing one is reported; a non-existent
`--os-sdk` directory is refused; a release without its contract asset, with a flipped byte and with a trailing byte in it is refused with nothing published. The limit noted for Linux holds: `sdk verify` does not cover the stored contract.

### What the replay found

Nothing needed fixing: no CRT defect and no CLI defect on this host. The `b03d127` fix (the store test looked the SDK up by position) is what let this run pass the 83 store checks on a second Windows target. The only new input was the
pinned `xz-5.8.3.tar.gz`, downloaded with the owner's permission and equal to the recipe's SHA-256.

### Evidence and limits

Raw evidence (logs, `result.json` files, per-call stdout/stderr, process images, the previous binary `9948bcd9...fe2d` under `previous/`) is under the producer worktree's ignored `out/s2-windows-x64-20261105/`;
`bin/win-x64/crt-cli.exe` is replaced by the self-built executable above. Windows/x64 only. This is a rehearsal release asset, not a published release. The Windows Development SDK contains no symlinks, and there is no network
denial or read-only root on this driver. Full-stage install metadata, a published release asset and promotion are not run.

## `sdk verify` covers the stored contract (Linux/x86_64, 2026-11-05)

**Pass on Linux/x86_64 (unit level); not replayed on other hosts.** `sdk verify <dir>` used to recompute only the SDK's content identity. When
`.contracts/<dir>.json` exists it now also requires the stored file to be a regular file that parses as a supported `crt.experimental.native-toolchain`
format 1 contract, to name no machine path (`external_os_sdk`), and to carry `sdk_content_sha256` equal to the verified identity of that SDK. Each failure
is reported with the SDK directory and the reason ("unreadable", "not a supported contract", "names a machine path", "belongs to another SDK"). An SDK
installed without a contract verifies as before.

What this does **not** check: the contract's own digest. The store does not record it; the project lock does (`contract_sha256`), so a contract that is
valid for the SDK but different from the locked one is still caught only by `build`/`test`/`run` of the locking project, and a repeated `configure`
would lock the new bytes. Closing that needs the store to record the digest at install time, which is a later decision.

Evidence: `sdk-store-test` 89 checks (83 before; six new: intact contracts accepted, machine path, other SDK, unsupported format, unreadable, restored),
`native-test` 829 and `archive-test` 158, all green in a project build with the self-built Linux/x86_64 CLI against the current Development SDK
(`--allow-dirty-sdk true`, explicit contract; a developer check, not an SDK-only replay). The replay scripts were not changed or rerun for this
increment, and `bin/*/crt-cli` was not refreshed.

## Installation receipts and explicit repair (Linux/x86_64, 2026-11-05)

**Pass for the bounded Linux developer candidate.** This implements the next
local-store integrity increment after the first-user-flow planning review.
Original five-pair Stage 2 results keep their original clean SDKs/binaries;
this is neither a new common-source matrix nor production adoption.

### Inputs and provenance

Reviewed producer `6f2892d` and CLI `4aa9a8198c71fd04b4153c6304e9a4e61e485605`.
The implementation is an uncommitted CLI snapshot; `out/d2-receipts-20261105/candidate.json`
retains its sorted `[relative-path,SHA-256]` input list (`src`, `include`,
`crt.json`), compact JSON hash, artifact/provenance data and isolated results.

| Input | Identity |
| --- | --- |
| CLI source snapshot | `e380f275fffe299fcb6ab1fde1bea641e44ace9ef55c230554f51ed148f08694` |
| Tested CLI | `68f0535d03ec40d1ea719c8f9f214a1a884c7afeec30eff10bc0bc135cb553a7`, 16,661,360 bytes |
| Copied SDK content | `ecbb920a8e63e337095c0839b2d897f653f012162164a1b7b4e85a66486b32cd`, version `development`, native dev |
| Portable provider | `30e67672117ae9b8d3b3d9476f381c3ec4049291bb593208abe541966953d956` |
| Local fixture manifest | `14e77d7cdf3e43e2931eac61a365a0d4734f639b29614333007bbb162d21316a` |
| Fixture archive | `crt-development-linux-x86_64-dev.tar.xz`, 9,228,316 bytes, `76453fe2cbf8c82aeab5d750ec275b682a54c6ad309ff99950d9bd4d61643337` |

The already built SDK is copied from CRT's `out/linux-host-ninja-debug/dist/dev`
to an external handoff under `crt-cli-replay/d2-receipts-d2x4hb21/SDK space 한글/dev`.
Its producer/base/compile snapshot is `b6bf52be64047e718dc0f2870472a5ffece913f9`
with **working_tree_dirty: true**. Build and replay explicitly opt in to that
provenance; it is not relabeled clean. It already provides liblzma. No CRT
runtime/Web/GFX rebuild is needed for this consumer metadata change.

The archive/manifest are local regression fixtures assembled with existing
archive/install-metadata/export tools from those exact SDK bytes. They are not
`crt-dev-release` outputs, official publisher metadata, release candidates or
promoted assets. The provider is 402,956 bytes. Compiler/linker/archiver
identities and exact commands are retained in the configure/test receipts.
SDK/runtime, install metadata, native-provider and project-lock formats do not
change; [the receipt format](../reference/bootstrap_contract.md#installation-receipt-cli-owned-format-1)
belongs to CLI, outside the SDK inventory.

### Measured results

- `store-test-r4`: **114 checks pass**, covering original install/transaction
  behavior plus installation pins, required/absent contracts, valid-looking
  policy edits, explicit repair, unchanged payload identity, legacy receipts,
  attempted pin changes/downgrades, wrong repair identity, missing trusted
  metadata, unknown/symlinked receipts, interrupted contract addition and
  live/dead receipt writers.
- `native-test-r4`: **834 checks pass**, including a fresh configure rejecting
  valid modified policy bytes while preserving both project binding files.
  Synthetic provider/OS-SDK fixtures declare their own trusted receipts; these
  fixtures are not product migration or producer-compatibility evidence.
- Producer's existing metadata/exporter fixtures: **14 checks pass**. They
  retain the format-1 archive/identity/contract handoff, without a new SDK schema.
- `isolated-r1`: **84/84 pass** via `tools/replay_sdk_install_linux.py` and
  shared contract cases: actual install/list/verify, idempotence, stored-contract
  project build/test/run, receipt tamper/absence, explicit repair, preserved
  project pins, hostile archives, process interruption/recovery, concurrent
  installs, read-only store and zip identity. Rejections publish no accepted
  installation; incomplete metadata is not trusted automatically.
- `isolated-payload-delta`: **3/3 pass** under the same sandbox. Even with
  trusted release inputs, repair refuses a changed installed SDK payload and
  preserves its bytes plus receipt/contract; verify succeeds after the fixture
  restores the payload. These focused cases are also added to the shared replay
  helper for future hosts; the unchanged 84-case run was not repeated.
- ELF audit: no DT_NEEDED or RPATH/RUNPATH; interpreter is the declared OS
  `/lib64/ld-linux-x86-64.so.2`. No new runtime dependency was introduced.

The isolated work is `crt-cli-replay/d2-native-prb94y6e/`. Bubblewrap hides CRT,
CLI, the frozen producer worktree and the original build/SDK/provider/fixture
handoff, denies network, clears environment/PATH and exposes read-only inputs
plus private writable scratch. Installed SDKs are reconstructed from the copied
archive. A shared PID namespace preserves lock-owner liveness semantics.
`isolated-invocation-r1.json` records the full command, including explicit
`--allow-dirty-sdk`; `isolated-r1/result.json` retains that opt-in.

The source export is built with the committed CRT-native seed and the copied
SDK, then the resulting CLI explicitly configures lock format 1 and drives its
own tests. `store-test-r2` retains the old-seed format-0 binding refusal;
`store-test-r3` retains a wrapped-fixture identity-probe mistake, corrected in
the test helper before final execution. No product fallback or SDK mutation
was used to hide those failures. Root locks, ignored default SDK selection and
committed `bin/*` binaries are unchanged by this increment; use the tested
candidate at `source/out/native/crt-cli` in the handoff above.

### Remaining scope

The subsequent [macOS replay](#installation-receipts-and-explicit-repair-macosarm64-2026-11-05)
passes. Replay the receipt/repair delta on native Windows using existing
identified SDKs, especially metadata replacement and writer recovery. Do not
substitute the earlier Stage 2 runs for that new evidence. Installed-SDK host
path/tool/DLL collisions remain a separate D2 task. Automatic first build,
remote acquisition, generic profiles, official trust/promotion and self-upgrade
remain planned. This result closes the Linux receipt implementation/validation
slice, not all D2 or the first-user-flow preview.

## Installation receipts and explicit repair (macOS/arm64, 2026-11-05)

**Pass for the bounded native receipt/repair replay.** This exercises the Linux
implementation on macOS 27.2 (26B123), arm64, using existing identified SDK
bytes. It does not replace the original Stage 2 qualification or close all D2.

### Inputs and provenance

Reviewed CRT handoff `c3daf0888882a70883b713b38728c8e54d8a8f9d` and CLI
`502992e76e58f271114dc4abf97930cd5979d17d`. The sorted `src`, `include`,
`crt.json` input snapshot is
`e380f275fffe299fcb6ab1fde1bea641e44ace9ef55c230554f51ed148f08694`,
identical to the Linux receipt increment. No product/test source fix is needed.

| Input | Identity |
| --- | --- |
| Tested CLI | `4e5ac5236fe81dac2dc94565909c95cbdc9cda051c6e3e12f09d11b083cd558d`, 3,946,616 bytes |
| SDK | Clean CRT `784389b0aaad10545598eda4d2b7e3134e640a71`, `v0.0.1-rehearsal.6`, native dev |
| SDK content | `72d1b37593abb2f5dd9d58a8338f44191b0b2023d6cbf2621cf7cd688ce80b4c` |
| Original archive | `crt-v0.0.1-rehearsal.6-macos-aarch64-dev.tar.xz`, 6,675,764 bytes, `bf0d92a1948e8eb44b674bdf0cd6cf1c120fe2d2ede0735b231ad5712c26c1a9` |
| Original portable contract | `crt-v0.0.1-rehearsal.6-macos-aarch64-dev-toolchain.json`, 402,864 bytes, `200d9a105283deaa6c23b31e451555208a930de23aaa4990efc246d5f070faec` |
| Original release manifest | `release-manifest-dev-macos-aarch64.json`, 1,638 bytes, `c08c25e8abd3ba71d90db89690db40f5ccec8001402675f9d82a9991213d156b` |
| Explicit self-build provider | `6ffbf5560c4932e6cc509056feea11cb4d6734141f063618849674558641d2e7` |

The SDK is copied from CRT's retained `out/s2-macos/dev`, with symlinks
preserved, to an external `SDK space 한글/dev`. It is read-only during build;
both inventories remain unchanged. The SDK already provides liblzma. The
committed macOS seed (`acb4f7e1...15b62`) cold-builds the current CLI using
the SDK's explicit native policy. The self-build provider records a local
Xcode SDK path; the separate original release contract is portable, declares
`os_sdk.kind=macos-xcode-sdk`, and is what installation/repair pins.
No dirty-SDK opt-in, fresh runtime build or newly assembled release fixture is
used. Xcode Clang 21, `ld` and `ar` are explicit external tools; full paths,
SHA-256s and command arrays are retained in `candidate.json` and build receipts.

### Measured results

- SDK-only self-build: cold **16 executed / 0 reused**, warm **0 / 16**.
  `sdk-store-test` passes **114 checks**, including required/absent contract
  pins, immutable known pins, legacy and malformed/symlinked receipts, explicit
  repair, payload preservation and live/dead receipt/contract temporary writers.
- `tools/replay_sdk_install_macos.py` with the current shared contract cases:
  **87/87 pass**. Actual install/list/verify, stored-contract project
  new/configure/build/test/run, valid-looking policy edits, fresh-configure
  lock preservation, original-release repair and legacy recovery all pass.
  The payload refusal cases included in this run leave the changed payload and
  original metadata untouched; verify succeeds after fixture restoration.
  Hostile archives, interruption/recovery, concurrent installs, read-only-store
  rejection and ZIP identity also pass. This is the Linux 84-case replay plus
  its three later payload-preservation cases, now executed together.
- Existing CRT metadata/exporter fixtures: **14/14 pass**. No producer schema
  or SDK identity changes. Unchanged full native/archive/runtime suites are
  not rerun; the affected fresh-configure guards execute in the isolated cases.
- Mach-O audit: only `/usr/lib/libSystem.B.dylib` is imported, no RPATH,
  CRT-owned malloc and no foreign binding of audited CRT symbols. A bare
  doctor run succeeds with source/SDK/provider reads and compiler execution denied.

Self-build Seatbelt policies deny network, original CRT/CLI/producer-tree
access and SDK writes; execution is restricted to the declared tools, CLI,
boundary probe and generated native outputs. Boundary probes confirm source
reads and undeclared shell/Python/make/CMake/Ninja execution are denied.
The separate installation driver uses its existing Seatbelt profile: hidden
original inputs, no network, cleared environment/empty PATH and writes only to
scratch/private temp (plus `/dev`); it does not impose an exec allowlist.
Its private HOME supplies `$HOME/.crt/sdks`; external Xcode tools and OS-SDK
discovery are allowed. No real user SDK store or global environment is changed.

### Evidence, retained failures and limits

Evidence is in CRT's ignored `out/d2-receipts-macos-20261105/`:
`candidate.json`, `build-r2/`, `isolated-invocation.json`, logs and
`isolated/result.json` (SHA-256
`c580cd5b380b08131e03db6d0b79fd45a4237a66099f64619a2e25294487b39f`).
Self-build handoff:
`/private/var/folders/p3/z_1_279n4bq6kgrrs25d8bdc0000gn/T/crt-receipts-macos-qml94nju`;
installation work: `/private/tmp/crt-receipts-macos-20261105/d2-native-11s_4o3a`.
The tested candidate is `bare/crt-cli` in the self-build handoff, not a refreshed
committed `bin/macos` snapshot.

Initial local build-harness attempts failed `Clang resource directory query`
when stdout/stderr log FDs pointed into the denied original CRT tree. The same
policy succeeds with pipe-captured output or logs in the visible work tree.
The accepted continuation captures pipes in the host checker, then writes
evidence outside the child. Failed attempts and diagnostic comparisons are
retained; no sandbox rule, product code or SDK byte was relaxed to pass.

Native Windows receipt replay remains open, as do installed-SDK path/tool/DLL
collisions, automatic first build/acquisition and production trust/promotion.
This is neither a latest-CRT-runtime qualification nor a five-pair receipt
matrix. Root locks, defaults, committed binaries and STATUS are unchanged.

## Installation receipts and explicit repair (Windows/x64, 2026-11-05)

**Receipt/repair boundaries pass; the whole Windows replay remains open after
one concurrent-install native crash.** This is native Windows/x64, OS build
10.0.26100. It is not a five-pair receipt qualification or current-CRT runtime
rebuild. The first failed run remains failed even though a continuation passes.

### Inputs and identities

Reviewed CRT `dc62e8db883ad0218b32c442915d7d76fe7f5b5e` and CLI
`51f1dc092444b529cbddb01785727f8dbe9ff0b8`. Product/test input snapshot
(`src`, `include`, `crt.json`, normalized LF, sorted path/hash compact JSON):
`e380f275fffe299fcb6ab1fde1bea641e44ace9ef55c230554f51ed148f08694`,
identical to implementation `502992e` and the Linux/macOS increment.

| Input | Identity |
| --- | --- |
| Tested CLI | `086fba31a9beffb41faea65ac33b415d6c08a2e593b82064af04b1676b932cd8`, 30,440,960 bytes |
| SDK producer | Clean CRT `436b4f2e18db4ce2ac5d1eb56d6f2c7b37606296`, native dev, `v0.0.1-rehearsal.8` |
| Installed SDK identity | `e80fa143094eae0338716e0d1419bda07ea455ceadc21e0309c7e88622487159` |
| Original archive | `crt-v0.0.1-rehearsal.8-windows-x86_64-dev.zip`, 146,110,051 bytes, `2575deb4cacc3144dbd9ad03165a5a2b85f9a1e597abd61525bfeb44d42cf304` |
| Original portable contract | `crt-v0.0.1-rehearsal.8-windows-x86_64-dev-toolchain.json`, 440,297 bytes, `e9758d599f359949274ef69bd378b84a4973190970adfaf1fdf5984adbc9aeab` |
| Original release manifest | `release-manifest-dev-windows-x86_64.json`, 1,696 bytes, `2ce6c779b83a0174cd57e7cd2b5539b592278a38cfd28578067df8b9070730f3` |
| Explicit self-build provider | `aec144c03bbc3aa83cdbaa77d698096a54095117de910d9483167006ec4e7146` |

Reused the producer's retained
`C:/Users/Lee/s2/c/out/s2-windows-x64-20261105/build/dist/dev`
and original `build/release/dev` inputs. No source/SDK bytes, release inputs or
provenance were relabeled. The self-build provider has its local Windows SDK
path; installation and repair use the original portable release contract,
`os_sdk.kind=windows-um-import-libraries`. LLVM 22.1.8 is explicitly selected
under `C:/Program Files/LLVM/bin`; Windows import libraries are
`C:/Program Files (x86)/Windows Kits/10/Lib/10.0.28000.0/um/x64`.
Exact tool/resource hashes and argv remain in the build receipts. No dirty-SDK
opt-in or newly assembled release fixture is used.

### Measured scope

- SDK-only CLI self-build: cold **16 executed / 0 reused**, warm **0 / 16**.
  `test --project <exported-source> --target sdk-store-test --json` passes
  **113 checks**, including required/absent pins, immutable known pins,
  malformed/legacy receipts, explicit repair, payload preservation and
  live/dead receipt/contract temporary writers. The Windows source branch
  excludes the symlink-receipt unit check, so 114 is not claimed.
- A separate real Windows symlink fixture passes **3/3**: regular receipt
  verifies, a host-created symlink to identical valid receipt bytes is refused,
  then the restored regular receipt verifies. The copied SDK inventory and
  link-target bytes remain unchanged. This uses the actual self-built CLI
  under a restricted token; host Python only prepares the fixture. No security
  setting or Developer Mode is changed.
- Producer metadata/exporter fixtures: **14/14**. Bare help/version/doctor and
  CRT allocation ownership pass with source/SDK/provider hidden. Imports are
  only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`. The scoped build
  records 101 processes, limited to declared tools, CLI/probe and generated
  executables. Original and copied SDK inventories are unchanged.
- The ordinary isolated replay records **93 passing checks** through
  interrupted-install recovery. These include stored-contract project
  new/configure/build/test/run, valid-looking policy edits, failed configure
  preserving locks, original-release repair, legacy recovery, payload-preserving
  repair refusal and hostile archives. It then fails in concurrent installation.
- A fresh continuation of phases 7–9 passes **9/9**: boundary probe, two
  concurrent installs (one new/one existing, one SDK, empty bookkeeping),
  read-only store refusal and tar.xz identity/verify. The probe overlaps the
  first run: there are **101 distinct cases covered across attempts**, not a
  single passing 101/101 run or a waived concurrency failure.
- Unchanged full native/archive/runtime suites are not rerun for this metadata
  delta. Earlier Stage 2 evidence keeps its own code/artifact identities.

Self-build uses a scoped copy of CRT's `replay_cli_contract_windows.py`, keeping
its restricted-token probes, process accounting, cold/warm builds and inventory
checks; only the selected native test and removal of dirty-SDK opt-in differ.
Installation uses `tools/replay_sdk_install_windows.py` with the exact rebuilt
CLI, original release directory, SDK-built probe, explicit LLVM tools and
`--hide` roots for both checkouts, producer worktree and self-build handoff.
Commands are retained in `status.json` and each phase's `commands.json`.

All consumer calls have empty PATH, private HOME/store/temp and redirected
stdio, with job-object process accounting. Original CRT/CLI/producer roots
are proven unreadable. Windows does not enforce per-image launch denial or
network denial here, and no read-only root is claimed. Installer HOME contains
spaces and Hangul; the self-build SDK path contains spaces. The original SDK
has zero symlinks. No real user SDK store or global environment is changed.

### Retained failure and next action

The first concurrent pair's `call-056.stderr` reports native `0xc0000005`
(SIGSEGV) at `0x00007ff75d2c4b83`, with empty stdout; its peer successfully
installs. The former checker then sorts `None` with a Boolean and raises
TypeError, so `isolated/result.json` is incomplete. **Do not mark it passed.**
The checker now retains raw concurrent traces, fails absent/non-Boolean values
without throwing, and includes timeout/stray-image failures. Four focused
reporting fixtures pass (success, empty crash, timeout, unknown process).
This changes reporting only; it does not fix the native failure.

The passing concurrent continuation does not establish a root cause. Five
small missing/empty/malformed/dead/live lock-owner diagnostic fixtures behave
as expected without a crash. A later base sample of the same failed executable
(`0x7ff75d190000`) would map its earlier fault to RVA `0x134b83`,
`free_unlocked` at `libc/src/malloc.c:431`. This is an **address candidate**,
not fault-time module/stack evidence or proof that the allocator is defective.
Capture a bounded concurrent reproduction with the actual module base, stack
and invalid-pointer caller before changing CLI/PAL or replacing SDK inputs.

Raw evidence stays in CRT's ignored `out/d2-receipts-windows-20261105/`:

| Result | SHA-256 |
| --- | --- |
| `build/result.json` | `e051ad19e152b16cdc3790c15d1a115192cf439b9f3aff5b3bc0d8e885286f26` |
| Failed/incomplete `isolated/result.json` | `b67427e63113e94f4a93b0a99826ca8989c8df5a280d01d5372fbc9b3f6d54e8` |
| `remaining-r2/result.json` | `a52cfd852879b7cdc9c8e41e3986aafc07da7ad6537585fa2f34a899af82626a` |
| `receipt-symlink/result.json` | `8d84db3009db54a0599838f1b964f0462c22bc90489cdd40166ad8a15382c92a` |

`candidate.json`, invocation/status/logs, scoped/continuation drivers,
`lock-owner-probe/`, `symbol-candidates.json` and `report-fixtures.json` are
retained there. Self-build handoff:
`C:/Users/Lee/AppData/Local/Temp/crt dev external lxutjgnb`;
first installation work:
`C:/Users/Lee/AppData/Local/Temp/crt receipts Windows 1793871858`;
continuation:
`C:/Users/Lee/AppData/Local/Temp/crt receipts Windows continuation 20261105 r2`.
The first local continuation omitted a helper and failed with NameError before
concurrent calls; it is preserved separately from the native failure and the
passing corrected continuation.

Windows/x64 native concurrency closure, Windows/arm64 receipt delta replay,
installed-SDK collisions and automatic acquisition remain open. No SDK/runtime,
committed binary, default selection, root/project lock, trust or STATUS refresh
or public artifact promotion is performed.

## Installed SDK selection and search-path collisions (Linux/x86_64, 2026-11-05)

This is the Linux slice of D2 / CRT 3.2. Reviewed CRT
`d856a009358dcf6391c89ee0af7390b54db2419b` and CLI base
`483e76d846808aa3391b329908c4b5883c815c66`. A content reference longer than
12 digits previously matched only the directory's first 12 digits. The bounded
reproducer accepts incorrect 13-, 32- and 64-digit references on the old CLI;
the fix checks every supplied digit against the installation receipt before
normal SDK/provider content validation. Receipt, provider, project-lock and
producer metadata formats are unchanged.

### Inputs and reproduction

| Input | Identity |
| --- | --- |
| Product/test source snapshot (`src`, `include`, `crt.json`, sorted path/hash compact JSON) | `af4627c71ee295c942ef858882a08b25753139ea385eb5b295725ace344b1268` |
| Fresh CLI | `f4b965d79326d567b12b8a9982795a5851ca1329fca4456103e0fda6dc5e9ef1`, 16,668,520 bytes |
| Reused SDK content | `ecbb920a8e63e337095c0839b2d897f653f012162164a1b7b4e85a66486b32cd` |
| Portable provider | `30e67672117ae9b8d3b3d9476f381c3ec4049291bb593208abe541966953d956` |
| Release-fixture manifest | `14e77d7cdf3e43e2931eac61a365a0d4734f639b29614333007bbb162d21316a` |

The SDK, archive and provider are the explicitly dirty local developer fixture
from [the Linux receipt increment](#installation-receipts-and-explicit-repair-linuxx86_64-2026-11-05),
not a clean release or promoted producer candidate. No runtime/source-stage
rebuild was needed. The exact SDK provenance and external LLVM/resource hashes
are retained in `candidate.json` and the self-build lock. The fresh source/SDK
handoff is `/home/syszone/GitLocal/crt-cli-replay/d2-selection-build-nesdfklg`;
its `source/out/native/crt-cli` is tested, not the committed binary.

Host-test entry point: `tools/replay_sdk_selection_linux.py` with `--cli` that
executable, `--release-dir` the receipt handoff's `release-fixture`, explicit
`--cc /usr/bin/clang --cxx /usr/bin/clang++ --linker /usr/bin/ld.lld
--ar /usr/bin/llvm-ar-21`, `--allow-dirty-sdk`, fresh `--output`/`--work-parent`,
and `--hide` for both repositories, the frozen worktree and both handoffs.
`tools/replay_sdk_selection_cases.py` owns reusable selection cases; other
native adapters still need to invoke them for their own collision acceptance.
Python, bubblewrap, readelf and the tiny host-built trap are test-host tools,
not application or CLI runtime dependencies.

### Measured scope

The SDK-only fresh CLI build executes **16 commands / 0 reused**.
`<fresh-cli> --json test --project <fresh-source> --target native-test` passes
**855 checks**, including correct/incorrect long identity references and
ambiguous-selection lock preservation (834 at the previous Linux baseline).
The bounded isolated selection replay passes **65/65**:

- Correct 8/12/13/32/64-digit references select the same exact identity;
  mismatching 13/32/64-digit references and too-short references are refused.
- Two SDKs of the same version but different real content identities both
  verify. Automatic selection refuses ambiguity, explicit selection reaches
  either identity, and the existing project builds from its original lock.
  The second SDK is a private resolver fixture: a copied payload plus a marker,
  matching inventory/provider/receipt. It is not a producer release.
- Missing/nonexistent declared compiler/linker/archiver, script substitution,
  modified locked tool bytes and ambiguous/incorrect SDK selection preserve
  both `crt.lock` and `.crt/local.json` byte for byte on refusal.
- Paths contain spaces and Hangul, including HOME/store and selected LLVM
  aliases. The working directory and PATH contain colliding native tool names;
  loader/include/library variables and CRT root variables point to fake
  runtime/header inputs. No trap executable runs. Static and shared consumers
  actually build, test and run with the selected tools and installed SDK.
- Original SDK file bytes, receipt/contract pins and release inputs remain
  unchanged. Final `sdk verify` passes.

Bubblewrap clears the environment then sets the hostile variables, denies
network access, hides source/handoff trees, exposes a read-only root and makes
only private scratch writable. Child environment filtering and explicit tool
paths are exercised; no general execution-denial or Windows DLL result is
claimed. ELF inspection finds no `DT_NEEDED` on the CLI/static consumer. The
shared consumer imports CRT `libc.so` and the declared host ELF loader, with
RUNPATH to the selected installed SDK; no glibc/GNU C++ runtime is imported.

### Evidence and limits

Ignored CLI `out/d2-selection-20261105/` retains `inputs.json`, `candidate.json`,
configure/build/native-test argv and logs, `after/result.json` and per-call
stdout/stderr/commands, ELF reports and consumer import identities. The
accepted scratch root is recorded in `after/result.json`. The accepted result
SHA-256 is `894acbd1c9f3c0a2df3a1f406db656ae8f502f99652c355f3165526eea592ad1`;
`candidate.json` binds command/import/reporting evidence digests as well.

Failed `before/` used an invalid generated-project basename; `before-r2/`
retains the three real identity-reference failures and three synthetic-fixture
failures caused by sorting generic path strings instead of CRT path components.
The fixture order was corrected without changing SDK inputs. After the passing
run, an exception-reporting guard was added to the driver; the deliberate
`harness-failure/` probe and `harness-failure-check.json` prove it emits a failed
result and exit 1. The accepted success-path driver hash and final reporting
probe hash are separately retained.

The matcher fix needs affected-host macOS/Windows replay before adoption there.
Windows/x64 concurrent-install fault-time module/stack investigation,
Windows/arm64 receipt replay and actual Windows tool/DLL collision checks remain
open. Automatic first-build binding/acquisition is the next workflow increment;
this record does not implement it or qualify default downloads. Root locks,
local defaults, committed binaries, STATUS and public artifacts are unchanged.

## First build without configure (Linux/x86_64, 2026-11-06)

An unresolved format-1 project can now select an installed native Dev SDK,
build and record exact pins without a separate configure command. Subsequent
build/test/run uses those pins. The implemented boundary belongs to
[the first-build contract](../reference/bootstrap_contract.md#first-build-without-configure).
This is a consumer workflow increment, not remote acquisition or a new producer
schema/profile/ABI. It is qualified here on Linux/x86_64 only.

### Reviewed inputs

Producer baseline `c9e6aa9ecb73c85c73ba32761b2715d0b09fbe71`; consumer base
`8788b59a77841537033915b34bbbf3c9a013b906`. Product/test snapshot (sorted
`src`, `include`, `crt.json` path/hash compact JSON):
`b29a00baa8f322701f5d6ebf6223ae5a216ee7f7511754d25f3f13fbf60eefe0`.
Tested CLI SHA-256
`a1716e06ab60c42e052f792d5b973082a7a1ee63204275000a1e521ea85ca6f6`,
16,766,136 bytes. It has no ELF `DT_NEEDED` entries.

Reused the explicitly dirty Linux developer SDK/release fixture from
[receipt acceptance](#installation-receipts-and-explicit-repair-linuxx86_64-2026-11-05):
content `ecbb920a8e63e337095c0839b2d897f653f012162164a1b7b4e85a66486b32cd`,
portable provider `30e67672117ae9b8d3b3d9476f381c3ec4049291bb593208abe541966953d956`.
Its original provenance is preserved with explicit dirty-SDK opt-in. No new SDK,
source-stage/runtime rebuild, producer promotion or production lock is involved.
The source/SDK handoff is
`/home/syszone/GitLocal/crt-cli-replay/first-build-bootstrap-0_1ixkc8`.
SDK-only self-build first executes 16 commands; the strict lock classification
and help review then rebuilds three commands, reusing 13. Tests use that final
binary, not the earlier output or committed binary.

### Reproduction and exercised behavior

Use `tools/replay_sdk_selection_linux.py --cases first-build`, with the exact
handoff `source/out/native/crt-cli`, the retained receipt `release-fixture`,
explicit native LLVM paths, `--allow-dirty-sdk`, fresh output/work paths and
`--hide` for both repositories, frozen worktree and original/current handoffs.
Host Python/bubblewrap and ELF inspection tools are outside the product boundary.
The shared cases live in `tools/replay_first_build_cases.py`; native adapters
must exercise them before claiming the feature on another host.

The replay uses a private HOME/store, source trees hidden, network denied,
read-only root, private writable scratch, spaces/Hangul paths and explicit LLVM
aliases. Hostile PATH/cwd, loader/include/library variables and CRT root variables
point to fake tools/headers/runtime files. No trap tool executes. Cases cover:

- Source-only `new`; explicit LLVM first build; plain build with `.sdk.json`;
  exact SDK/portable-contract/provenance/LLVM/resource pins after success.
- Missing or relative tools, absent/ambiguous SDKs, changed stored policy and
  unknown build target refusal without changing either binding file.
- Legacy/fractional/malformed/duplicate-key/unresolved-with-selection locks
  and partial binding publication are never migrated or re-resolved implicitly.
- An explicit SDK resolves competing same-version content identities; a bound
  project keeps its pin despite ambiguity or changed configure defaults. A
  missing resolved local binding requires explicit configure.
- Compile failure preserves the unresolved lock; repairing the source permits
  first build and run. A read-only bind on `crt.lock` forces failure after local
  metadata publication: rollback preserves the original lock, removes its new
  local file and staging, and a writable retry succeeds.
- Bound-build and publication retry caches each execute zero commands and reuse
  three. Installed SDK bytes, receipt/contract and release inputs remain intact.

The initial replay records 80/80 command/assertion cases. ELF review then finds
that this retained provider's `executable-shared.link_c` uses `libc.a`/static
runtime inputs: its C shared request emits no dynamic dependencies. This is
recorded as a producer-policy limitation, not native C shared proof. The final
replay separates static C (including `--target`) from actual C++ shared runtime
build/test/run. The existing provider/SDK pin is not modified to hide the finding.
Pure C shared policy needs producer review before that mode is advertised.

### Evidence and remaining scope

CLI ignored `out/first-build-20261106/` retains `inputs.json`, `candidate.json`,
configure/build/final-build/native-test argv and logs, initial `isolated/`, final
`isolated-r2/`, per-call commands/stdout/stderr, consumer import/cache checks and
ELF reports. The candidate binds exact source, CLI, SDK/tool selection and test
input hashes. The final result and native counts below are the accepted scope;
the earlier C shared request is retained separately with its limitation.

Remote pinned metadata/archive/contract acquisition, publisher trust/promotion,
macOS/Windows first-build replay and the existing Windows installer/DLL gates
remain open. No current-source support matrix on those hosts, power-loss
binding durability, concurrent same-project builds, public release, root lock,
committed binary, default or STATUS refresh is claimed.

The final isolated replay passes **85/85**. ELF review confirms no dynamic
imports on the C/C++ static consumers and CRT `libc.so` plus the declared host
loader on the C++ shared consumer; no host glibc/GNU C++ runtime is imported.
Accepted `isolated-r2/result.json` SHA-256:
`2a172599e425314999fafe5a619e5a39814dfbd5bc0886d85cb275acbd2b98fc`.
Native `native-test` passes **881 checks** (855 at the previous selection baseline).

## Pinned HTTPS SDK acquisition (Linux/x86_64, 2026-11-06)

Explicit SDK source format 0 now connects native HTTPS fetch, release-based
installation and first-build binding. The [implemented contract](../reference/bootstrap_contract.md#explicit-pinned-https-sdk-source-experimental-format-0)
owns fields, limits, reuse and rejection semantics. No channels, official
publisher/default trust, generic registry or new producer wire format is added.

### Reviewed inputs and build

CRT `6e064f2cc2ff84b5507d7be8000668c730dfe73a`; CLI base
`4f55a52bd75660b4c8d2543da58da6337efd45de`. Product/test snapshot (sorted
`src`, `include`, `crt.json` path/hash compact JSON):
`f3eadfd5dd025958f6757bb286a0f30715e1d10f9bf9bf49a95ff62d150a4fbe`.
CLI SHA-256 `67cf3ebadaca3bf3545628f15318dec9ee706906d9adca1169996837d10cef3a`,
17,520,544 bytes, no ELF `DT_NEEDED`. A fresh public-SDK handoff/source export
under `/home/syszone/GitLocal/crt-cli-replay/sdk-acquire-build-j40loz93`
builds the candidate; logs and exact tool/resource hashes are retained.

Reused the original dirty local Linux Dev release fixture from
[receipt acceptance](#installation-receipts-and-explicit-repair-linuxx86_64-2026-11-05),
with the same SDK content
`ecbb920a8e63e337095c0839b2d897f653f012162164a1b7b4e85a66486b32cd`,
provider `30e67672117ae9b8d3b3d9476f381c3ec4049291bb593208abe541966953d956`
and manifest `14e77d7cdf3e43e2931eac61a365a0d4734f639b29614333007bbb162d21316a`.
No runtime/SDK rebuild or producer artifact promotion is involved. Dirty-SDK
opt-in remains explicit. The CLI executable, not a shell wrapper or external
curl, performs all consumer requests/installations/builds.

### Reproduction and measured gates

Host entry point: `tools/replay_sdk_acquire_linux.py`, with that exact CLI,
receipt handoff `release-fixture`, explicit native LLVM paths, fresh
`--output`/`--work-parent`, `--allow-dirty-sdk`, and `--hide` for both repositories,
frozen worktree and original/current handoffs. It generates a disposable CA and
server certificate, pins the public CA bytes in an actual source file and serves
the exact metadata/archive/contract over loopback TLS. Private PKI is hidden
from the consumer. This is test trust, not approved publisher trust.

The full replay passes **70/70**:

- Refuses plain HTTP, URL credentials, modified CA pin, untrusted CA,
  wrong-host certificate, redirects, wrong metadata size/digest and unsafe
  archive names/unknown input fields. No verified candidate is replaced.
- Rejects foreign-target/different-content/different-contract/duplicate-asset
  manifests after one metadata GET, before asset downloads. Modified contract
  and archive bytes fail pinned digest checks. Truncated and timed-out transfers
  leave no SDK or staging publication.
- Cold new -> HTTPS metadata/contract/archive -> first build -> test/run succeeds.
  New alone leaves the store absent; tools are validated before networking.
  Cold build makes exactly three GETs, in metadata/contract/archive order, then
  records exact SDK and stored portable-contract pins.
- A bound project refuses explicit source replacement with both binding files
  unchanged and zero GETs. A second project's plain build reads `sdk_source`
  from `.sdk.json` and uses the existing identity. Reuse with unreachable URLs
  reports an empty downloads array; it is not a new remote-manifest verification.
- Different contract pins and missing receipts cannot be silently adopted or
  repaired. Existing payload and installation checks remain authoritative.
- A controlled slow transfer exposes a live PID-owned fetch transaction;
  recover preserves it. SIGKILL of that exact owned CLI leaves no SDK. Recover
  removes the dead transaction, and the same pinned source then installs with
  empty bookkeeping. No global process-name kill or hidden retry is used.

The focused `--first-build-failure-only` continuation checks the project side:
HTTPS digest failure preserves the unresolved lock and removes staging;
version mismatch refuses before GETs; a valid acquired SDK survives a later
compiler failure while project pins remain unresolved; correcting source builds
without new GETs, then test/run succeeds. The final driver includes these checks
in its own result/exit path. Earlier and final focused runs remain separate.
Native `native-test` also passes **881 checks**, preserving the explicit local
configure, first-build, SDK selection and existing project behavior.

Bubblewrap provides a read-only root, private writable HOME/scratch, cleared
environment, hidden source/SDK/PKI trees and masked interpreters/build drivers.
Strace records owned CLI/tool/generated-program execution; no Python or shell
runs inside consumer invocations. Networking is shared for the controlled
loopback server; no general network-denial claim is made. Test-host Python,
OpenSSL, bubblewrap and strace are not product prerequisites. Expected test-server
EOF/reset diagnostics during rejected transfers are retained as host noise,
not native CLI crashes or a waived failure.

### Evidence and limits

CLI ignored `out/sdk-acquire-20261106/` retains `inputs.json`, `candidate.json`,
SDK-only configure/build/native argv/logs, `isolated-r1/`, initial
`first-build-failures/` and final `first-build-failures-r2/`. Per-call argv,
stdout/stderr, exact source/CA pins, server GETs, killed-job evidence and process
traces are included. Accepted full `isolated-r1/result.json` SHA-256:
`0b0d9a97dcd32225acf1771c6a9fced8a7cc4b3217cd480ebc616fb091d9c7f5`.
The candidate records tested source, CLI and both host-driver snapshots rather
than relabeling the earlier full replay as a new run.

The Linux developer handoff is technically exercised. Public/default source
URLs, approved publisher trust, actual producer promotion/preview assembly,
macOS/Windows first-build/acquisition replay and existing Windows installer/DLL
blockers remain open. This does not refresh root locks, local defaults,
committed binaries or STATUS, qualify pure C shared policy, or publish an SDK/CLI
release. Raw archives are not persistently cached/resumed; installed SDK identity
reuse is implemented and failed transactions are retried explicitly.

The final first-build failure/retry continuation passes **12/12**; its result
SHA-256 is `7df43ad4a9a892150e1a3415a461f758d2b90ce24cab2100b18a9fb3dc30f504`.
The host-driver-only control-flow cleanup includes final trace checks in the
exit status. Product inputs are identical across the 70-case replay, 12-case
continuation and 881 native checks. No already-passing artifact/runtime suite
was reopened for this reporting change.

## Selection, first build and pinned HTTPS replay (macOS/arm64, 2026-11-06)

**Pass for the bounded three-increment native workflow.** Reviewed CRT
`82466be582e57c8770a6816f1c6b9ed0bf819f76` and CLI `1dc3c03`:
full-identity matching `8788b59`, first-build binding `4f55a52`, and explicit
HTTPS acquisition `1dc3c03`. This is native macOS 27.2/arm64, not a runtime
rebuild or current-source five-pair qualification.

### Inputs and consumer correction

Reused clean CRT `784389b0aaad10545598eda4d2b7e3134e640a71` Development SDK
and the original `v0.0.1-rehearsal.6` archive/portable contract/manifest, with
the exact [receipt-replay identities](#installation-receipts-and-explicit-repair-macosarm64-2026-11-05).
SDK content is `72d1b37593abb2f5dd9d58a8338f44191b0b2023d6cbf2621cf7cd688ce80b4c`;
no dirty opt-in, new SDK fixture, producer rebuild or artifact promotion is used.
The explicit self-build provider remains `6ffbf556...41d2e7`; project/acquisition
cases install the original portable contract `200d9a10...70faec` instead.

| Input | Identity |
| --- | --- |
| Initial product/test snapshot (`src`, `include`, `crt.json`) | `f3eadfd5dd025958f6757bb286a0f30715e1d10f9bf9bf49a95ff62d150a4fbe`, identical to the Linux implementation |
| Initial CLI | `97ea4d802aa69fb5ac148e8a62d03b0d860026a0eda9e840b9b0ca565b47b4cf` |
| Envelope-corrected build snapshot | `34c4a11de974664f9d8e943e9e7b09f5a615f8d8dd04b19c793557bd865f4424` |
| Final tested CLI | `94ddda0ee179b3e47bf4dbfc91502415ef33209dfa9945706f7cb1116fd9ea8d`, 4,004,968 bytes |
| Final snapshot including the native-test fixture correction | `12683a1e5e558a5542e05331cefcb9a393d185e36752643bef502e3b76a2579a` |

The initial HTTPS replay fails on the real producer manifest after one GET:
`sdk_acquire.cpp` requires a top-level `format`, which neither the original
nor current `tools/crt_sdk_release.py` emits. Version 1 belongs to each SDK
archive's `install` object. The shared consumer correction drops the invented
envelope requirement, not the real install-format/version/target/profile/
identity/size/digest checks. No source release bytes/pins are edited. The shared
TLS cases add unsupported `install.format` rejection before asset downloads.
The earlier Linux fixture pass is retained, not claimed as proof of this fix
or compatibility with an original producer envelope.

### Measured gates

All four focused suites below use the **final tested CLI**:

| Gate | Result |
| --- | --- |
| SDK-only cold/warm self-build | 17 executed / 0 reused, then 0 / 17 |
| Installed selection and hostile search paths | **66/66** |
| First build without configure | **86/86** |
| Pinned HTTPS acquisition | **73/73** |
| Acquisition/first-build failure and retry | **12/12** |
| Full native regression with the corrected fixture | **922 checks pass** |
| Four consumer Mach-O import/binding audits | pass |
| Fast macOS policy-generation tests | **5/5**, including inside-Seatbelt DYLD injection |
| Producer metadata/exporter/Dev SDK fixtures | **44 passed, 2 Windows-only skipped** |

Selection tests cover matching 8/12/13/32/64-digit identities, mismatching full
references, two real content identities, explicit tool validation, hostile
PATH/cwd/header/library/DYLD variables and preserved project/installation pins.
The second SDK is a labeled resolver fixture, never a promoted producer asset.
First-build tests cover source-only new, exact selection/tool/contract pins,
ambiguous/partial/malformed state, compile failure and success-only binding.
Seatbelt denies the final `crt.lock` rename after local metadata publication:
rollback preserves the unresolved lock and removes its own staging/local file;
retry and bound-build cache each execute **0**, reusing **3** commands.

HTTPS cases use explicit disposable test CA pins and serve the exact release
bytes over native loopback TLS. Wrong CA/host, insecure URLs, redirects,
size/digest/identity/format failures, timeout/truncation, cold new/build/test/run,
zero-download reuse and live/dead fetch recovery all pass. The focused retry
suite proves acquisition failure leaves the project unresolved, a later compile
failure keeps the valid SDK reusable, and repaired source succeeds without GETs.
No system trust, credential, external curl or interpreter is used by the CLI.

C/C++ static consumers import only the declared libSystem PAL dependency.
Actual C++ shared consumers import the installed CRT `libc`, `libm`, `libdl`,
`libc++` and `libc++abi` dylibs, with RPATH to that exact store SDK; four consumer
binding audits find no foreign CRT-symbol bindings or mixed allocators. The
bare static CLI imports only libSystem, has no RPATH, owns malloc and passes
doctor with SDK/source/provider reads and compiler execution denied. This does
not close Linux's retained pure-C shared-provider-policy audit.

### Reproduction, isolation and retained failures

Use `tools/replay_sdk_selection_macos.py --cases selection|first-build` and
`tools/replay_sdk_acquire_macos.py` (also `--first-build-failure-only`). They
reuse the same selection/first-build/HTTPS cases as Linux. Supply the final
candidate, original release directory, explicit Xcode LLVM paths, fresh output/
work roots, and `--hide` for both repos, producer worktree and original handoffs.
Exact invocations and tool/resource SHA-256s live in CRT's ignored
`out/first-workflow-macos-20261106/`; `run_suite.py` is local orchestration only.

Seatbelt hides source/SDK/input trees, denies writes outside scratch/private
temp (plus `/dev`), and allows declared LLVM/vendor-discovery helpers, the CLI,
test probe and generated scratch executables. Boundary probes verify hidden
reads and shell/Python/make/CMake/Ninja execution are denied. Selection/first
build denies network; HTTPS shares host networking for the controlled loopback
server, **not** a loopback-only OS network filter. Private server keys/PKI are
hidden from consumers. Python, OpenSSL, host C probes and Seatbelt are test-host
tools, not product prerequisites. Original/copy SDK inventories and release
input bytes remain unchanged; no real user SDK store/global environment changes.

Retained attempts include the host trap compile without an explicit Xcode
sysroot, native policy missing ranlib's canonical libtool helper, the original
HTTPS envelope failure (`acquire/`, 43/50), and a native test fixture copying
machine-specific policy into a portable store. Host setup is made explicit.
The native fixture now separately pins a synthetic portable policy and projects
declared vendor SDK children into its synthetic SDK root; it does not weaken
store checks, edit the SDK or fabricate platform capability. Actual original
portable release policy is exercised independently in every focused suite.
An intermediate fixture revision used an unavailable JSON traversal API and
failed compilation; it is retained under `fixed-build/native-test.*`. The final
structured-iterator implementation passes **922 native checks** on the same
CLI executable as the focused suites, recorded in `native-test-r2.*`. Only test
sources differ from the corrected CLI's self-build snapshot.

Original accepted results: `selection-fixed/` **66/66**, `first-build/` **86/86**,
`acquire-r2/` **73/73**, `acquire-fail/` **12/12**. `candidate.json` binds their
result/driver/CLI/input identities; per-call commands/stdout/stderr, test-only
policies, CA pins, GET evidence and killed-owner records remain at those paths.
`fixed-build/` retains build/native receipts and `consumer-imports.json` plus
`consumer-bindings.json` retain the four inspected consumers. Failed/earlier
results are not relabeled as runs of the corrected source.

The subsequent [private-dylib replay](host_environment_acceptance.md#macosarm64-private-dylib-host-tools-replay-2026-11-06)
exposes a test-boundary limitation: sandbox-exec strips the caller's DYLD keys.
`replay_macos_sandbox.py` now uses its native test probe to inject those keys
after that boundary, rather than relying on a pre-sandbox environment. The
stronger `selection-dyld/` and `first-build-dyld/` runs pass **66/66** and
**86/86** on the same CLI/SDK, and four fresh consumer binding audits pass.
`candidate-dyld.json` links those result/driver hashes to the original
`candidate.json`; TLS 73/73, retry 12/12 and native 922 retain their original
tested-driver/input receipts. They are not claimed as new runs of the changed
test probe. The five fast policy tests cover the added injection argv boundary.

Windows feature/concurrency/DLL gates and Linux/Windows original-producer-asset
replay of the envelope correction remain open. Broader profiles, default/public
trust and URLs, production promotion/preview assembly and self-upgrade are not
qualified. No committed binary, root lock, default, SDK asset or STATUS refresh.

## Release-envelope correction with original producer assets (Linux/x86_64, 2026-11-06)

**Pass, native Linux/x86_64; local/unpromoted.** Reproduces the macOS finding of
[the macOS record](#selection-first-build-and-pinned-https-replay-macosarm64-2026-11-06) (CLI `6b6fe73`: a CRT release
envelope has no top-level `format`) against an **original** Linux producer release instead of the earlier fixture.
The earlier Linux HTTPS replay (70/70) is kept as it was; it is not a run of the corrected CLI or of an original envelope.

| Input | Value |
| --- | --- |
| Producer | detached worktree of **committed** CRT `4db4c85`, preset `linux-host-ninja-debug`, `CRT_RELEASE_TAG=v0.0.1-rehearsal.9` (not a tag, nothing uploaded); `crt-development-sdk-test` exit 0, `crt-c-test` 147/147, `crt-dev-release` exit 0 |
| Assets | archive `crt-v0.0.1-rehearsal.9-linux-x86_64-dev.tar.xz` (9,227,020 bytes, SHA-256 `4dde1871...42da`), portable contract `...-dev-toolchain.json` (402,958 bytes, `070054dd...d9d1`), manifest `release-manifest-dev-linux-x86_64.json` (`5898c893...1021`); `SHA256SUMS-dev-linux-x86_64` verifies all four assets; SDK content `808364840249...f6190` |
| Envelope | top-level keys `profile`, `version`, `target`, `source_commit`, `assets` -- **no `format`**; the archive entry's `install.format` is 1 |
| CLI before | CLI repository `1dc3c03` (before the correction), SHA-256 `ce1dd036...b6a7`, built with the explicit-local-SDK flow below |
| CLI after | CLI repository `5290791` (contains `6b6fe73`), SHA-256 `fa0342cf...aea31`, 17,513,120 bytes |

Result, same replay driver (`tools/replay_sdk_acquire_linux.py`, bubblewrap, loopback TLS with a disposable CA, `--hide` for the repositories and worktree):

- **Before: 46/53, fails as on macOS.** Every case that needs the real manifest (cold acquisition and first build, interrupted and timed-out archive, modified archive/contract bytes) stops with
  `key 'format' not found` (`invalid_input`); the driver then ends on a missing-file harness exception. Retained as `out-pre/`.
- **After: 73/73.** The same cases pass, including the new `unsupported install metadata format` refusal (rejected before any asset GET). The acquisition-failure retry continuation passes **12/12**
  (`--first-build-failure-only`). The CLI's own regressions pass: native **881**, archive **158**, SDK store **114** checks.
  (macOS counts 922 native checks because its fixture also projects vendor SDK children; Linux needs none.)

Limits: both CLIs were built by the earlier self-built Linux CLI against this release's SDK with explicit `--sdk-root`/`--sdk-contract` pins (a developer flow, not the SDK-only self-build of earlier records), so the
binary is **not** committed or refreshed. The driver's trust is a disposable test CA, not publisher trust. Not run: Windows, Linux/aarch64, Full-stage metadata, a published release asset, promotion.

Evidence (outside the repositories): `/home/syszone/envrepro/` (`out-pre/result.json` `4ed54e1c...`, `out-post/result.json` `53428480...`, `out-retry/result.json` `3a9fd0d9...`, logs), producer logs `/home/syszone/crt-r-*.log`, release `crt-r-4db4c85/out/linux-host-ninja-debug/release/dev/`.

## Selection, first build and pinned HTTPS replay (Windows/x64, 2026-11-06)

**Pass, native Windows/x64; local/unpromoted.** Replays the Linux and macOS increments of the receipt/selection/first-build/acquisition work on this host with a CLI self-built from this repository at `ea9b8cd`, against the **existing**
identified SDK of the Stage 2 record (CRT `436b4f2`, rehearsal.8, content `e80fa143...7159`). CRT `main` has moved to `4db4c85`, but the delta since `436b4f2` is host-tools and documentation only; the SDK was not rebuilt and no producer
claim is made for `4db4c85`. Every CLI call runs under CRT's `crt_windows_trace` (restricted token naming a per-run SID, empty `PATH`, redirected stdio, job-object process accounting; accounting, not denial); the declared
LLVM tools are the only host programs a project call may start; no network denial is claimed (the acquisition suite uses loopback).

| Input | Value |
| --- | --- |
| Host | Windows 11 Pro 10.0.26100 x64, LLVM/Clang 22.1.8, Windows SDK imports `10.0.28000.0/um/x64` |
| SDK / release | original rehearsal.8 release assets of committed CRT `436b4f2`: archive 146,110,051 bytes, contract `e9758d59...aeab`; the manifest has **no top-level `format`** (keys `profile`, `version`, `target`, `source_commit`, `assets`), archive `install.format` 1 |
| CLI | self-built, SDK-only, from `ea9b8cd`: SHA-256 `01bfa8c7...1e37`, 32,499,200 bytes, imports only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`; cold self-build 17 executed / 0 reused, warm 0 / 17; native integration suite passes; 609 recorded processes, only the declared native tools, the CLI and its generated executables; SDK inventory unchanged |
| Drivers | new `tools/replay_sdk_selection_windows.py` (`--cases selection|first-build`) and `tools/replay_sdk_acquire_windows.py`, which run the unchanged shared case modules `replay_sdk_selection_cases.py` / `replay_first_build_cases.py` and the Linux acquisition case list; the existing `tools/replay_sdk_install_windows.py` |

| Suite | Result |
| --- | --- |
| Installed-SDK selection and search-path collisions (full-identity matcher, synthetic competing SDK, missing/nonexistent/script/changed tools) | **68/68** |
| First build without `configure` (missing tools, malformed locks, ambiguity, failure/retry, targets, static C and shared C++ runtime, locked-lock publication failure) | **86/86** |
| Pinned HTTPS acquisition (13 source mutations, 5 manifest mutations, cold acquire and first build, reuse, killed transaction and recovery) | **74/74** |
| Installer, receipts, explicit repair, contract and selection (existing driver, unchanged) | **101/101** |

The release-envelope correction is exercised by construction: all four suites install or acquire from the original producer manifest without a top-level `format`. No "before" run is made, because the earlier Windows binary
(`c65c6e47...`) predates `sdk acquire` and the changed envelope handling.

### What the replay found

No CRT defect and no CLI product defect. Four harness findings, each fixed in the Windows driver rather than hidden:

- **Working-directory DLL search.** The first selection run failed the shared-runtime consumer (test and run exit 47) because the harness had planted junk `libc.dll`/`libc++.dll` in the CLI's working directory, and Windows
  searches that directory before the child's `PATH`. The same decoys are harmless on Linux/macOS. The CLI does not defend against this and was not changed: the junk libraries now live in a separate directory, a clean
  working directory is exercised first, and one explicit case documents that a planted `libc.dll` in the working directory shadows the runtime. Whether the CLI should set the child's working directory is a design question, not decided here.
- **Locked-lock publication.** A file ACL cannot make `crt.lock` unreplaceable: the parent's delete-child right still allows the rename (3 failures on the first first-build run, 83/86). The case now holds an open handle without `FILE_SHARE_DELETE`; the
  CLI's publication fails and the unresolved binding and staging are preserved.
- **Archive transfer time.** The 146 MB archive crosses a single-threaded Python TLS server; the fixture's total 10 s timeout fired (51/54 on the first run). The fixture now uses 180 s; the `slow` case still sets 1 s.
- Windows OpenSSL needs an explicit minimal `OPENSSL_CONF` for the disposable PKI (already known from the fetch replay); the PKI lives outside the work directory and the visibility probe proves the run SID cannot read it.

The concurrent-install native crash recorded for this host did **not** reproduce in this one full-driver run (the concurrent cases passed within 101/101). A single passing run does not close the open item.

### Evidence and limits

Raw evidence (logs, `result.json`, per-call stdout/stderr, process images) is under the producer worktree's ignored `out/s3-windows-x64-20261106/` (`selection*`, `firstbuild*`, `acquire*`, `d2`, `contract`; the failed first attempts are kept as
`selection`, `selection2`, `firstbuild`, `acquire`). `bin/win-x64/crt-cli.exe` is replaced by the executable above. Windows/x64 only; Windows/arm64 receipt/selection/first-build/acquisition replay, Full-stage metadata,
a published release asset, official trust and promotion are not run. The acquisition trust is a disposable test CA.

## Windows/x64 concurrent-install SIGSEGV fix (2026-11-06)

**Pass, native Windows/x64; local/unpromoted.** Closes the native crash recorded by the
[receipt replay](#installation-receipts-and-explicit-repair-windowsx64-2026-11-05). Root cause and fix are producer-side (CRT commit
`05b5678`, libunwind recipe patch; design note in CRT `docs/design/cxx_runtime.md`): the pinned libunwind did not restore the callee-saved
XMM6-XMM15 when a catch resumed, so a zero kept in XMM6 across a throwing call (clang's `std::basic_string` initialiser) became stack garbage in the next
`std::wstring`, and path conversion overran the stack or freed a wild pointer. The lock-wait loop throws and catches on every poll, hence the intermittent failure.

| Input | Value |
| --- | --- |
| Producer | detached worktree of **committed** CRT `05b5678` (local commit, then pushed with this record), `CRT_RELEASE_TAG=v0.0.1-rehearsal.10` (not a tag, nothing uploaded); `crt-development-sdk-test`, `crt-c-test` and `crt-dev-release` exit 0; the three pinned LLVM clones were copied from the rehearsal.8 build (no network) |
| Release | archive `crt-v0.0.1-rehearsal.10-windows-x86_64-dev.zip` (SHA-256 `d886eeb1...`), SDK content `b984ec30b4b2...`; the SDK's `libunwind/src/Registers.hpp` contains the `_xmm` copy |
| CLI | self-built, SDK-only, from `ea9b8cd` against that SDK: SHA-256 `1661a16d...0be8`, 32,498,688 bytes, imports only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`; cold 17 executed / 0 reused, warm 0 / 17; 603 recorded processes; SDK inventory unchanged |

Results with that CLI: the installer/receipt/contract driver passed **101/101 three times** (both concurrent installs exited 0 each time: `[0, 0]` x3), selection **68/68**,
first build **86/86**, pinned HTTPS **74/74**.

Evidence that the cause is the one stated: a live debugger stop at the access violation (write at the stack top inside `wstring::resize` called from `path::path<char[6]>`);
the cursor's XMM6 slot holding garbage at `jumpto` while the live register was intact at `__unw_getcontext`; a minimal probe losing XMM6 in 400/400 catches before and 0/400 after;
a probe crashing 16/300 before and 0/300 after; and the original CLI objects relinked with the diagnostic allocator and the unfixed or fixed object, in held-lock pairs: 3/4 crashed (exit 139) unfixed, 0/4 fixed.
The new CRT test `libstdc++/tests/imported_libcxx_eh_registers_test.cc` fails 600/600 without the patch and passes static and shared.

Limits: the crash was intermittent, so three passing concurrent runs are consistent with, not proof of, absence; the root-cause evidence above carries the claim. The regression test checks Windows/x86_64 only.
Windows/arm64 is untested here and its libunwind/CFI path is not claimed fixed or affected. This is a rehearsal release, not a published asset. Raw evidence is under the producer worktree's ignored
`out/s4-windows-x64-20261106/` (`install1..3`, `selection`, `firstbuild`, `acquire`, `contract`; the previous executable is kept under `previous/`).


## Selection, first build and pinned HTTPS replay (Windows/arm64, 2026-11-06)

**Pass, native Windows/arm64; local/unpromoted.** Replays the receipt/repair, full-identity selection, first-build, pinned-HTTPS and release-envelope increments of the Linux, macOS and Windows/x64 records on this host with a CLI
self-built from this repository at `160a4a6`, against the **existing** identified SDK of the Stage 2 record (CRT `0631131`, rehearsal.7, content `c4b35201...1233`). CRT `main` has moved to `a00c6be`, but the delta
since `0631131` is host-tools (a macOS-only dylib closure), a macOS replay script, its tests and `AGENTS.md`; no file the Development SDK contains changed, so the SDK was not rebuilt and no producer claim is made for `a00c6be`.
Every CLI call runs under CRT's `crt_windows_trace` (restricted token naming a per-run SID, empty `PATH`, redirected stdio, job-object process accounting; accounting, not denial); the declared LLVM tools are the only host
programs a project call may start; no network denial is claimed (the acquisition suite uses loopback).

| Input | Value |
| --- | --- |
| Host | Windows 11 arm64 VM (QEMU, 4 vCPUs, 10.0.26300), LLVM/Clang 22.1.8, Windows SDK imports `10.0.28000.0/um/arm64`, Developer Mode on (not changed); native arm64 shell and Python |
| SDK / release | original rehearsal.7 release assets of committed CRT `0631131`: archive 141,785,345 bytes (SHA-256 `976150ba...6294`), contract `08ae2c51...1d68`, manifest `167f3260...2b4e`; the manifest has **no top-level `format`** (keys `assets`, `profile`, `source_commit`, `target`, `version`), archive `install.format` 1 |
| CLI | self-built, SDK-only, from `160a4a6`: SHA-256 `d855f092...0582`, 32,403,968 bytes, PE machine `0xAA64`, imports only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`; cold self-build 17 executed / 0 reused, warm 0 / 17; native integration suite 985 checks, archive test 151 and SDK-store test 113 checks, all three executables exit 0; 531 recorded processes, only the declared native tools, the CLI and its generated executables; SDK inventory unchanged |
| Drivers | the existing `tools/replay_sdk_install_windows.py`, `tools/replay_sdk_selection_windows.py` (`--cases selection|first-build`) and `tools/replay_sdk_acquire_windows.py`, **unchanged**, with the shared case modules |

| Suite | Result | Time |
| --- | --- | --- |
| Installer, receipts, explicit repair, contract and selection | **101/101** | 1,742 s |
| Installed-SDK selection and search-path collisions (full-identity matcher, synthetic competing SDK, missing/nonexistent/script/changed tools) | **68/68** | 557 s |
| First build without `configure` (missing tools, malformed locks, ambiguity, failure/retry, targets, static C and shared C++ runtime, locked-lock publication failure) | **86/86** | 507 s |
| Pinned HTTPS acquisition (source and manifest mutations, cold acquire and first build, reuse, killed transaction and recovery) | **74/74** | 427 s |

The release-envelope correction is exercised by construction: all four suites install or acquire from the original producer manifest without a top-level `format`. As on Windows/x64, a planted `libc.dll` in the CLI's working
directory shadows the shared runtime; the case that documents this limit passes, the CLI does not defend against it and was not changed, and no decoy executable was started in any call of the selection, first-build and acquisition suites (the installer suite has none).

### Concurrent-install stability (not a closure of the Windows/x64 crash)

The first Windows/x64 receipt replay recorded a native SIGSEGV in one of two concurrent installs, and a later run did not reproduce it; that item is still open. The 101/101 run above contains the concurrent cases and they passed. As a bounded
stress on this host, the same scenario was repeated: two simultaneous `sdk install --lock-wait 300` of this SDK into a fresh store, 15 times, with the self-built CLI run directly (no restricted token). In **15 of 15** rounds
both processes exit 0 with empty stderr, one reports `installed:` and the other `already installed:` with the same identity, the store holds exactly one SDK and no staging or lock leftovers remain; each install takes 123-149 s. No crash
occurred. This does not reproduce or explain the x64 fault, which was an allocator candidate on another architecture, and it is not fault-time evidence. The stress script printed `FAIL` for every round because it parsed
the text output as JSON; the first run was kept (`stress-first-run-parse-defect/`), and the rounds were judged from the raw output of the second run, which shares that defect and keeps every stdout. Moving the script to `--json` would remove it.

### What the replay found

No CRT defect and no CLI product defect, and no driver change was needed: the four harness findings of the Windows/x64 replay (working-directory DLL search, locked-file publication, archive transfer time, OpenSSL configuration) are
already handled by the shared drivers, which ran unchanged. The only defect was in the throwaway stress script described above.

### Evidence and limits

Raw evidence (logs, `result.json`, per-call stdout/stderr, process images, `suites-status.log`, the stress runs) is under the ignored `out/windows-arm64-s3-20261106/`; `bin/win-arm64/crt-cli.exe` is replaced by the executable
above and the previous bytes (`a366b26a...21f8`) are kept under `previous/`. Windows/arm64 only. The acquisition trust is a disposable test CA; Full-stage metadata, a published release asset, official trust, promotion and the
Windows/x64 crash closure are not part of this record. Source export of the driver inventory: `1571b9b2...2111`.

## Hardened `tar.gz` reading, D3 step 1 (Linux/x86_64, 2026-11-07)

**Unit-level on one host; no SDK, recipe, store or CLI-command behavior changes.** `extract_archive` now detects `1F 8B 08`
and reads `tar.gz` through the same entry rules as `tar.xz` (the [D3 design](../design/source_port_adapter.md) needs it for zlib's
upstream archive). SDK installation is unaffected: it still requires the format named by the release metadata, which can only be
`tar.xz` or `zip`, so a `tar.gz` SDK archive is refused with the existing "differs from the release metadata" error.

Container rules added: exactly one gzip member; after the tar end marker the rest of the member is read, only zero padding up to
1 MiB may follow, and zlib's CRC-32/length trailer must verify; bytes after the member (a second member, junk, zero bytes) are
rejected; truncation at any point is rejected; the shared decompression-ratio guard applies. A raw zlib stream, a bare tar and a
wrong method byte are "unsupported archive format". A header with FEXTRA, FNAME, FCOMMENT and FHCRC decodes; a wrong header CRC is rejected.

Evidence: `archive-test` 221 checks (was 158), `native-test` 881, `sdk-store-test` 114, all green with the self-built CLI (CRT rehearsal.9 SDK
`808364840249...`, `crt-cli test` in a scratch copy of the working tree). Every tar-level rejection case now runs through both containers
and fails if the xz and gzip results differ. Negative control: with the post-end-marker `finish()` call disabled the suite fails at
"tar.gz accepted: trailer cut off".

The real upstream `zlib-1.3.1.tar.gz` (SHA-256 `9a93b2b7...df23`, equal to the recipe pin) also extracts: 290 entries, 253 files, 37 directories, 4,390,808 bytes. That check ran once in a scratch-only copy of the test, not in the committed suite (no upstream bytes are checked in).

Not covered: other hosts, multi-member streams (rejected on purpose). **Observed, not fixed:** the
`tar.xz` reader likewise stops at the tar end marker and does not read the rest of the xz stream, so its integrity check and trailing-byte
rule are not applied after the last entry; an SDK-install behavior change is outside this step and needs its own increment.

## Recipe subset reader, D3 step 2 (Linux/x86_64, 2026-11-07)

**Unit-level on one host; the reader performs no I/O and executes nothing.** `include/crtcli/port_recipe.h`/`src/main/port_recipe.cpp`
parse the bounded subset of recipe `schema_version: 1` that the [D3 design](../design/source_port_adapter.md#d3-2-fail-closed-on-a-bounded-recipe-subset)
fixes, and carry the compiled-in **adapter table** (seed: the zlib 1.3.1 entry, keyed by the recipe file SHA-256 `dde94498...349b`, host tool `make`, no target ports,
pinned test source `porting/tests/zlib_roundtrip.c` `3d7460fb...e562`). The entry's `crt_review` is `pending`: CRT has not yet reviewed it, and the executor step must decide what to do with that.

Rules enforced: the digest is checked before anything else (any change, even whitespace, is an unreviewed file); duplicate JSON keys, unknown keys at every level,
unknown OS names, `build.system` other than `configure`, `path_prepend`/`include_dirs`/other unsupported build keys, unsupported placeholders (only `@PORT_PREFIX@`,
`@PORT_PREFIX_POSIX@`, `@PORT_PREFIX_MAKE@`, `@CC@`), control characters, invalid UTF-8, oversized files/strings/arrays, non-HTTPS or credentialed source URLs, path-like
archive/source-dir names, non-lowercase-hex digests, recipe `env` names outside `[A-Z0-9_]` or naming `PATH`/`SHELL`/`IFS`/`LD_*`/`DYLD_*`/`BASH_*`, patch files that fail the archive path rules,
test sources the entry does not pin, non-`compile-run` tests and any dependency name the table does not classify. Environment application reproduces the oracle, including its quirk that
the Linux override appends to the already replaced `CFLAGS` (`-O2 -O2 -fPIC` from an initial `-O2`); the result is asserted, not hidden.

Evidence: `port-recipe-test` 137 checks with `native-test` 881, `archive-test` 221 and `sdk-store-test` 114 green in a scratch copy with the self-built CLI (rehearsal.9 SDK); negative control: with the
dependency-role comparison disabled the suite fails at "accepted: unclassified dependency". The fixture is an exact copy of the CRT recipe (`src/test/data/zlib.recipe.json`, see its README).

Not covered: a differential against `crt-port-build.py` (step 6), other hosts, CRT's review of the table and of the accepted subset, and every use of the reader: nothing in the CLI calls it yet.

## `crt-cc` under the bundle's `mksh` (Linux/x86_64, 2026-11-08)

Experiment only, no CLI code: the installed host-tools bundle (`v0.1.0-hosttools.20261102.3`, `system/bin` = `mksh`, `make`, toybox applets incl. `sed`/`dirname`/`uname`) with `PATH` set to that directory alone (`env -i`),
the rehearsal.9 Dev SDK's `tools/crt-cc` and host `clang` via `CRT_HOST_CC`. Results:

* `mksh -c 'crt-cc h.c -o h && ./h'` compiles, links and runs: the wrapper's `sed`/`dirname`/`uname`/`pwd` needs are met by the applets. Under `bundle make` with `SHELL=mksh` the same compile-link-run passes.
* **The linker is not found** with a bundle-only `PATH`: `clang -fuse-ld=lld` fails with `posix_spawn failed` (`ld.lld` is not next to `/usr/lib/llvm-21/bin/clang`; a `PATH` entry holding an `ld.lld` symlink did not help). `--ld-path=/usr/bin/ld.lld` works. The executor must therefore pass the
  configured linker explicitly (the CLI already has `--linker`), not rely on `PATH`; a recipe's `configure` cannot add it, so the executor needs a CRT-supported way (flag injection or wrapper) that is separately reviewed.
* **`make` with a spaces-containing `SHELL`** (the test bundle path is `tools space 한글/...`) fails (`make: .../tools: No such file or directory`, exit 127); a space-free path to the same `mksh` works. The executor has to use a space-free shell path
  (e.g. a per-job symlink or `.SHELLFLAGS`-safe launcher); the existing `@PORT_PREFIX_MAKE@` escaping covers the prefix only.
* Not exercised: `configure` itself, `crt-ar`/`ranlib`, `crt-c++`, other hosts. The produced executable's runtime identity (CRT libc, no host `DT_NEEDED`) was not analysed here; step 4's audit owns that.

## Port executor, D3 step 3 (Linux/x86_64, 2026-11-08)

`port_build.h/.cpp` run a parsed recipe in one new job directory: copy of the pristine tree, `configure --prefix=<job>/prefix`, the recipe's `post_configure_patch`, `make -j`, `make install`, then the recipe's compile-run tests, all through the pinned host-tools bundle (job rootfs from `HostTools::create_job`). Logs (stdout+stderr merged, stdin `/dev/null`) are kept per step; a failing step throws with its log path and keeps the job.

What the work established:

* `CC`/`CXX` are `/system/bin/sh /crt-bin/crt-cc` (job-generated thin wrappers over `/crt-sdk/tools/crt-cc`, both virtual paths in the job rootfs, so they are one shell word whatever the real paths contain). The wrappers append `--ld-path=<configured linker>` unless the command is compile-only (`-c`/`-E`/`-S`, crt-cc's own rule): `LDFLAGS` is not enough, zlib's link probes do not carry it (first attempt failed: "No shared library support"), and the flag on a compile-only command is an unused-argument warning that breaks configure's no-output probes.
* Scripts are always started as `<bundle sh> <script>`. A `#!/bin/sh` line executed by the kernel would run the host's `dash`; `strace -f -e execve` over a full build shows only the bundle shell (`<job>/rootfs/system/bin/sh`) and bundle applets, plus the declared host programs `clang`, `ld.lld`, `llvm-ar`, `llvm-ranlib` and the test binaries. No `/bin/sh` or `/usr/bin/dash` was executed.
* The job path contains spaces and non-ASCII text, so the install prefix does too: the recorded `post_configure_patch` (`@PORT_PREFIX_MAKE@`) was applied once and `make install` and the installed `zlib.pc` use the real prefix.
* Test sources come from the SDK (`porting/tests/zlib_roundtrip.c`), must match the adapter table's SHA-256, and are checked before any job directory exists. `expect_stdout` is a fragment of the output (as in the oracle).
* AR/RANLIB are the configured `llvm-ar` and the `llvm-ranlib` beside it (required to exist). Toolchain paths with whitespace or shell metacharacters are refused (the Makefile expands `$(AR)` unquoted); an alias or compiler bridge is the later answer.

Evidence: `port-build-test` 35 checks (not run by `crt-cli test`, which clears the environment: it reads `CRT_CLI_TEST_PORT_PROJECT`, `_HOST_TOOLS`, `_HOST_TOOLS_SHA256`, `_ARCHIVE` and reports "skipped" without them), about 13 s, with `native-test` 881, `archive-test` 221, `sdk-store-test` 114 and `port-recipe-test` 137 green, rehearsal.9 SDK, host-tools `v0.1.0-hosttools.20261102.3`, zlib-1.3.1 (source SHA-256 verified). Negative control: a wrapper that never names the linker makes the build fail at the link. Both recipe tests pass (`zlib_roundtrip_test: ok`); `libz.a`, `libz.so{,.1,.1.3.1}`, headers and `zlib.pc` are installed; the pristine tree is untouched.

Not covered: audit of the produced binaries (`DT_NEEDED`, rpath), store publish and build keys (step 4), the consumer proof (step 5), the oracle differential (step 6), other hosts, other recipes, a CLI command that calls the executor (the unit test is the only caller), and the stale `-O2 -O2 -fPIC` duplication the oracle also produces. Three scratch directories from failed intermediate runs remain under the system temp directory.

## Binary audit, build key and port store, D3 step 4 (Linux/x86_64, 2026-11-08)

`port_store.h/.cpp` add an in-process ELF reader (64-bit little-endian; `DT_NEEDED`, `DT_SONAME`, `DT_RPATH`/`DT_RUNPATH`, found through the program headers with every offset bounds-checked; anything it cannot account for fails the audit instead of being skipped), `audit_port_item`, `port_key_inputs`/`port_build_key`, and `PortStore` (`publish`, `verify`, `list`, `recover`). The lock and process-liveness helpers moved from `sdk_store.cpp` to `src/main/store_lock.h` so both stores share them (SDK store behavior unchanged: `sdk-store-test` 114 still green).

Audit rules (all findings are reported, publication refuses on any): every `DT_NEEDED` must exist in the SDK's `lib/` or be a SONAME of an ELF in the item (so `libc.so.6` and friends fail; the CRT names `libc.so`/`libm.so`/`libdl.so` pass); runpath entries must be `$ORIGIN`-relative or absolute and inside the item's final path or the SDK, with no empty entry, unexpanded token or relative entry; `e_machine` matches the target; every shared object's SONAME exists beside it; symlinks are relative, stay inside the item and resolve to a file; no setuid/setgid/sticky or special files; no file contains a build-job path; and the adapter entry's `expected_files`/`expected_sonames` (new fields, zlib: headers, `libz.a`, `libz.so{,.1}`, `zlib.pc`, `libz.so.1`) are present.

Build key (`format 0`, `executor crt-cli.port-executor.0`): SHA-256 of the sorted compact JSON of recipe name/version/digest, source digest, adapter-entry digest (without `crt_review`), the SDK's content identity, host target, the SHA-256 of `clang`, `clang++`, the linker, `llvm-ar` and `llvm-ranlib`, the host-tools identity, variants, the declared environment (the executor's flag defaults and the recipe's ops) and an empty target-port dependency list. The job path, `-j` and the step timeout are not inputs; no scratch path appears in the inputs. Each of: environment, source digest, compiler binary, linker binary, host-tools identity, SDK identity (and one changed byte in it) changes the key.

Publication: the finished prefix is copied to private staging inside the store (`.staging/<pid>-<tick>/`), the only rewrite is the prefix recorded in `*.pc` files (the job directory becomes the item's final path; counted in the manifest), the audit runs on the staged copy, the build logs are kept under `evidence/logs/`, `manifest.json` (**CLI-owned experimental format 0**: key and inputs, file inventory with SHA-256, libraries, relocations, patches, steps, tests, pending CRT review, unsupported scope; no job paths) is written last, and one directory rename under a per-key lock creates `store/<key>/`. An existing item is re-verified, never replaced. `verify` re-reads the manifest, recomputes the key from its inputs, compares the exact inventory (the first differing path is named) and re-runs the audit.

A real finding: `crt-cc` appends `-Wl,-rpath,$CRT_PORT_RPATH_DIR` to every link, so the first audited zlib build carried an absolute `RUNPATH` at the job prefix in `libz.so.1.3.1` (and the job path in its bytes). The audit refused it. The executor now leaves `CRT_PORT_RPATH_DIR` empty for configure/make/install and sets it only when compiling the recipe tests (which are not published and also get `LD_LIBRARY_PATH`). This is a deliberate difference from `crt-port-build.py`, whose install prefix is also its consumption location; step 6 must expect it.

Evidence: `port-store-test` 86 checks (environment-gated like `port-build-test`; about 50 s including a real zlib build): ELF reader on mutated copies of the SDK's `libz` (truncated header/section, 32-bit, big-endian, core file, program-header table outside the file), the audit rules on one-library items (absolute/escaping/dangling symlink, missing alias, missing expected file/SONAME, leaked path, setuid, patched runpath and `DT_NEEDED`, wrong machine, unreadable ELF, a host `/bin/ls`, skipped evidence/manifest), key variation, refused publications (leaked job path, failing recipe test, missing test, inputs for another SDK or recipe) leaving no item and no staging, a successful publication into a store path with a space and non-ASCII text (item layout, relative SONAME aliases, `zlib.pc` naming the item, manifest contents, SDK byte-identical before/after), an idempotent second publication, two concurrent publications of one key (exactly one creates it, no staging or lock left), tamper detection (changed, added, removed file; manifest naming another key; inputs edited so they no longer produce the key; a damaged item is not replaced by a new publication) and recovery of dead-owner staging/locks while a live owner's staging is kept. `port-build-test` 35, `native-test` 881, `archive-test` 221, `sdk-store-test` 114 and `port-recipe-test` 137 green. Rehearsal.9 SDK, host-tools `v0.1.0-hosttools.20261102.3`, zlib-1.3.1.

Not covered: a project-selected provider and the consumer proof (step 5), the oracle differential (step 6), the exported-symbol check against the version script, license/SBOM data, Mach-O and PE audits, other hosts, other recipes, a CLI command that publishes (the tests are the only callers), `.pc` is the only relocatable text file kind, a moved store root leaves `zlib.pc` stale, and the build key's tool identities are file hashes (no version strings). CRT's review of the adapter table, including the new expected-files fields, is pending.

## Project provider choice and consumer proof, D3 step 5 (Linux/x86_64, 2026-11-08)

A project target may declare `"ports": [{"name":"zlib","provider":"sdk"}]` or `[{"name":"zlib","provider":"port","build_key":"<64 hex>"}]` (**CLI-owned experimental key in manifest format 1**; unknown keys are refused, a first-class manifest/lock design with resolution is D4). The choice is always written down and recorded in the build receipt (`ports`: name, provider, build key, item path).

Rules implemented in `project.cpp`: one provider and one key per port across the whole project; provider `port` needs a key that names a published item, which is re-verified (`PortStore::verify`: inventory, key, audit) at every build, must be a build of that recipe name, and must have been built for the selected SDK's content identity and this target; a link closure (the target plus its transitive dependencies) that lists the SDK library the port replaces (`sdk_libraries: ["z"]`, from the adapter entry's new `sdk_library`) together with the port is an error. For provider `port`, `-I<item>/include` is added when compiling the declaring target and the item's `libz.a` (static) or `libz.so` (shared) is named in the link ahead of the SDK libraries; for shared linkage `-Wl,-rpath,<item>/lib` is added.

Findings that changed code:

* The SDK toolchain contract's link recipes have no `@EXTRA@` slot, so an extra linker argument was dropped silently: the first shared consumer linked, ran, and loaded the **host's** `/usr/lib/x86_64-linux-gnu/libz.so.1` instead of the item's. `Toolchain::invoke` now refuses extra arguments the recipe has no place for, and the rpath travels in the library list (flags there are part of the command key and are not hashed as files).
* Observed and not changed (SDK-provider behavior, outside this step): a consumer linked to the SDK's *shared* libz on Linux carries only `RUNPATH $ORIGIN`, so the loader resolves `libz.so.1` through the host's cache, not the SDK's. Only the port provider adds a search path for its own library. The SDK owner should decide whether the Linux shared consumer contract needs an SDK rpath.

Proof (`port-project-test`, 51 checks, about 30 s with a real zlib build and publish into a scratch `HOME`): static and shared C and C++ consumers round-trip, including the recipe's `zlib_roundtrip.c`; the **static** link command from the receipt re-run with `-Wl,-Map` names `<item>/lib/libz.a` and not the SDK's; the compiler's dependency file shows `<item>/include/zlib.h` and not the SDK's; the **shared** consumer's own `/proc/self/maps` shows `<item>/lib/libz.so.1.3.1` and no host or SDK libz; an unchanged rebuild executes nothing and `run` works; the SDK-provider control's map names the SDK's `libz.a` and its process maps nothing from the item (so the evidence discriminates between providers); refusals (both providers in a closure directly and via a dependency, two providers, two keys, unknown port, bad provider, missing/short key, key with `sdk`, unknown key, extra declaration key) build nothing; a changed header in the item makes the next build fail at verification; the SDK is byte-identical before and after. `port-build-test` 35, `port-store-test` 86, `native-test` 881, `archive-test` 221, `sdk-store-test` 114, `port-recipe-test` 137 green.

Not covered: building a port from a project (no CLI command builds or publishes an item; the test drives the executor and store directly), the item-built-for-another-SDK refusal (implemented, not exercised: it needs a second SDK), transitive SDK libraries that themselves link zlib (the closure check sees only declared `sdk_libraries`), `crt.lock` pinning of the key, Windows/macOS, other ports, and the oracle differential (step 6).

## Oracle differential, D3 step 6 (Linux/x86_64, 2026-11-09)

`port-oracle-test` (environment-gated like the other port tests, plus an optional `CRT_CLI_TEST_PORT_PYTHON`) builds zlib-1.3.1 twice from one pristine extracted tree and the same rehearsal.9 SDK: with the native executor, and with the SDK's own `tools/crt-port-build.py --sdk-root <sdk> --port zlib --test` (the packaged oracle, run through `env -i` with a minimal host `PATH`, because the oracle uses the host's shell and `make` by design; the CLI never depends on it). The oracle takes about 2 s.

Result (23 checks): the two prefixes hold the same 8 files/symlinks with identical kinds and symlink targets. Byte-identical: `zlib.h`, `zconf.h`, `zlib.3` and `libz.a`. `zlib.pc` is identical once its install prefix is normalized. `libz.so.1.3.1` has the same SONAME, `e_machine` and `DT_NEEDED` (`libc.so`, `libm.so`, `libdl.so`) and differs in bytes only through its runpath: both carry crt-cc's standard `$ORIGIN:<sdk>/lib`, and the oracle's has its own install `lib` appended (the `CRT_PORT_RPATH_DIR` difference recorded under step 4; the native one names no job path). The recipe test output is the same in both for both tests (`zlib_roundtrip_test: ok compressed=3476 decoded=131072 version=1.3.1`). The SDK inventory is unchanged after both builds. Regressions: `native-test` 881, `archive-test` 221, `sdk-store-test` 114, `port-recipe-test` 137 green; the other port tests were not re-run for this test-only increment, no CLI source changed.

Not covered: other recipes (zlib is the only one in the adapter table), other hosts, the oracle's duplicate `-O2 -O2 -fPIC` flags (the native executor matches the same accumulation), and hosts where the oracle needs the CRT shell (Windows).

## Port command, D3 (Linux/x86_64, 2026-11-09)

`crt-cli port build <name> --archive <file> --host-tools <dir> --host-tools-sha256 <hex> [--project <dir>] [--jobs n] [--timeout s]`, `port list`, `port verify <key> [--project <dir>]`, `port recover` (**experimental, CLI-owned surface**; `--help` lists them). `build` loads the project's SDK, reads that SDK's `porting/recipes/<name>.json` (only a file whose digest is in the reviewed adapter table is accepted), requires the supplied archive to match the recipe's pinned SHA-256, computes the build key from the pre-build inputs and, when the item already exists, re-verifies it and reports `already_published` without building. Otherwise it extracts the archive into `CRT_HOME/ports/work/<pid>-<tick>/`, runs the executor, publishes through `PortStore`, deletes the work directory and reports the key, item path, tests, audited libraries and the `{"name","provider":"port","build_key"}` declaration for the project's `ports` list. A failed build publishes nothing and the error names the kept job directory.

Evidence: `port-command-test` 33 checks (refusals before any store exists: missing action/name/option, path-like and unknown names, malformed pin, unknown/duplicate options, `--jobs 0`, an archive other than the pinned source; a `--timeout 1` build that fails, names its job directory and publishes nothing; a real build with both recipe tests, audit data and declaration; an identical request finds the item without touching its manifest or building; `list`, `verify` (malformed and absent key refused), `recover`; an added file makes `verify` fail and a rebuild request report the damage instead of replacing the item; SDK unchanged). The built binary ran `port build` twice against a scratch `HOME`: "published", then "already published and verified" (key `9554faab…`), work directory empty. Regressions: `native-test` 881, `archive-test` 221, `sdk-store-test` 114, `port-recipe-test` 137, `port-build-test` 35, `port-store-test` 86, `port-oracle-test` 23, `port-project-test` 51 green. Rehearsal.9 SDK, zlib-1.3.1.

Not covered: fetching the source (the archive is supplied; `fetch` is a separate command), the `crt.lock` pin of the key, other ports (zlib is the only adapter entry) and hosts, a concurrent `port build` of one key from two processes through the command (the store's concurrent publication is covered by `port-store-test`; both processes would still build), and a project-level command that builds the declared ports itself.

## crt.lock port pins, D3 (Linux/x86_64, 2026-11-09)

`crt-cli port lock [--project <dir>]` re-verifies every provider-`port` item the project declares and writes `"ports": [{"name","build_key","manifest_sha256","sdk_content_sha256"}]` (sorted by name) into `crt.lock` through a temporary file and a rename, refusing if the lock changed meanwhile; with no such dependency it removes the list. The field is a **CLI-owned experimental addition to lock format 1** (`Toolchain::load` reads only `selection` and `state`, so it is unaffected). `manifest_sha256` is the digest of the item's `manifest.json`, which lists every installed file's SHA-256 and the key inputs, so the pin names exact content rather than only the inputs.

Enforcement (`Builder::check_pins`, run by `build`, `test` and `run` after the project is read and before anything is built): a lock **without** `ports` behaves as before and the receipt shows `pinned: false`; a lock **with** `ports` must name exactly the project's provider-`port` dependencies (a missing pin, an extra pin, a duplicate, an unknown field, a non-array or an empty list are all errors, so a list cannot be emptied to unpin), each with the declared key, the selected SDK's content identity and the item's current manifest digest. `configure` keeps the pins when it selects the same SDK and drops them, reporting `port_pins: dropped…`, when it selects another.

Evidence (`port-project-test`, now 81 checks, 30 new): receipt `pinned` false before and true after locking; the pin holds the key, the manifest digest and the SDK identity; the lock's `selection` is untouched; a pinned rebuild executes nothing; `port lock` twice is byte-identical; configure keeps the pins byte-identically; refusals for a changed digest, another key, another SDK, an emptied list, an undeclared pin, a duplicate, an extra field and a non-array list; an item whose manifest was rewritten consistently (it still passes the store's own `verify`) is refused by the pin; configure drops pins for another SDK with the visible note; a pin in a project that uses the SDK's zlib is refused and `port lock` removes it; unknown `port lock` arguments are refused; SDK byte-identical. `port-build-test` 35, `port-oracle-test` 23, `port-store-test` 86, `port-command-test` 33, `native-test` 881, `archive-test` 221, `sdk-store-test` 114, `port-recipe-test` 137 green.

Not covered: pins for ports other than zlib, an official lock format for pins (D4), `crt.lock` pins for the SDK provider (it has no item), the pin surviving a *store* move, automatic lock updates when a port is rebuilt (the user must run `port lock`), and Windows/macOS.

## Source-port D3 replay (macOS/arm64, 2026-11-09)

The bounded zlib path is implemented and exercised on native macOS/arm64. This is not global D3 closure, formal CRT
adapter-table approval, an SDK promotion, or a Windows/Linux revalidation of this delta. The original Linux records above
retain their own revisions. No upstream source, producer runtime, pinned recipe, immutable SDK, root repository lock,
default channel or committed CLI binary was changed for this replay.

### Inputs and boundary

- CRT producer: clean `2f4103d97880d5a51c474ef7b65fe810186c49de`, a new local `v0.0.1-rehearsal.7` Dev SDK.
  SDK content SHA-256: `02e67f3ef8e8eef48f4497c1f5f5ad938e2fdc98ff143fd6cdf849b46fec999b`.
- Portable compiler contract: `912094d0016e8d1a8a6c116e1b257867cfc2f284b148de8d5b419f4d6c97e189`.
  Explicit Xcode Clang/Clang++, linker, ar and OS SDK are recorded in `configure.stdout`; no dirty-SDK opt-in.
- CLI base: `1427da0` plus this macOS delta. The compact inventory of `include/`, `src/main/` and `crt.json` hashes to
  `e55ce9ed997e619527aae9b62887a7ebee44d2cfe297c4bf0f2336c97cf80ca7` (SHA-256 over UTF-8 compact JSON rows).
  Tested executable SHA-256: `5564545c6b3e49e8f6b2cc3b0966360552e20c972e3da1a612c4b4ce4e110d84`.
- Independent host-tools manifest: `0a81db3eacb89b54c106d8f57bfd5a0e6bb57a24977e124f583e7c81751f1160`.
  This reuses the identified static bundle, not the separate shared-AWK private-dylib fixture.
- zlib 1.3.1 archive: `9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23`;
  recipe: `dde944984d799197c0af1553ac7cf38139edc7b2e4e673ef9b4c17dd8c1a349b`;
  recipe test: `3d7460fb51e215424ef4fa36593cd7662bdcf83bbd1e986eb0ed746b07aebe62`.

`tools/replay_port_macos.py` copies the public SDK, pinned host tools, source archive, seed and CLI source to
`/private/tmp/d3-macos-adhp3u29`. Seatbelt denies reads/writes of both repositories and the original producer worktree,
networking, writes outside private scratch, and undeclared executable paths. Native recipe jobs execute the bundle's
mksh/make/applets and declared vendor tools, not host shell/make/Python. The boundary probe actually attempts the denied
reads and executable launches. SDK/bundle copies are read-only to children and their full inventories remain unchanged;
the original public SDK is also compared afterwards. Projects/jobs exercise spaces and Korean paths. Archiver and OS SDK
paths still must be a single Makefile shell word; this remains an explicit limitation.

The oracle alone has a labeled wider executable policy: host Python/interpreters/platform utilities and the pinned
SDK's `tools`, `bin` and `system/bin`. This SDK's oracle selects **SDK `system/bin/make`**, while zlib's Darwin configure
uses `libtool` and `/usr/bin/ranlib`. That is reference-driver behavior, not native-executor fallback evidence. Python,
Clang and Seatbelt are replay prerequisites, not new CLI control/app prerequisites.

### Results

| Suite | Passed Checks |
|---|---:|
| Recipe subset / OS adapter fixtures | 141 |
| Archive safety | 221 |
| SDK store | 114 |
| Native configure/build/install/static+shared recipe runs | 40 |
| Mach-O audit / key / publication / tamper / concurrent publication / recovery | 102 |
| C/C++ consumers / provider controls / lock pins | 81 |
| Port commands / cache reuse / failure retention | 33 |
| Packaged oracle differential | 41 |
| Full native CLI regression | 921 |

All nine suites are qualified across their pinned receipts; this is not a relabeling of one uninterrupted green run.
`qualification.json` binds each passing suite and its stdout to a result digest and checks the current product/test
source hashes. The final native-only continuation (`replay-r12`) passes 9/9 requested replay gates. The Mach-O binding
audit and both provider-mapping probes are additional evidence, not substitutes for the recipe and consumer suites.

Both builds install the same eight paths, kinds and symlink targets. Headers/manual are byte-identical and `zlib.pc`
is identical after prefix normalization. The static archive containers differ (`libtool` versus declared ar/ranlib),
but **all 15 member objects are byte-identical**. Both static/shared recipe tests emit the same round-trip result.
The two intended shared differences are asserted, not waived: native install name `@rpath/libz.1.dylib` versus the
oracle's temporary absolute prefix, and oracle `LC_RPATH = native LC_RPATH + @loader_path`. Both carry the selected
SDK's `lib/`; the native dylib names no job path. CPU and dylib dependency lists agree.

The static consumer's linker map and compiler depfile name the port item's archive/header, not the SDK's. The shared
C/C++ consumers run, and the PAL's image enumeration reports the port item's `libz.1.3.1.dylib`. The SDK-provider
control instead reports `<copied-sdk>/lib/libz.1.3.1.dylib`. Separate retained runtime probes pass **2/2**; the existing
CRT Mach-O binding/mixed-runtime audit passes on **nine images** (CLI, five port consumers, two controls and port dylib).
The CLI's sole external dylib dependency is `/usr/lib/libSystem.B.dylib`; no host C++ runtime is substituted.

### Reproduction and retained failures

Raw evidence is in CRT's ignored `out/d3-macos-20261109/`: `replay-r6` carries the first seven passing suites,
`replay-r11` the corrected oracle, `replay-r12` the full native regression, plus `qualification.json`,
`mapped-providers.json`, `consumer-bindings.json` and `cli-bindings.json`.
The retained work directory holds the raw link maps, depfiles and actual consumer images. Resume receipts pin their
predecessors and require unchanged product-source, SDK, archive, seed and bundle inputs before reusing outputs;
changed test fixtures are separately inventoried. Earlier failed records are not relabeled as passing.

For a fresh complete replay, export a matching portable policy with CRT's `tools/export_cli_toolchain.py --portable`,
then supply real paths and independently checked pins:

```text
python3 tools/replay_port_macos.py --source /absolute/crt-cli --sdk-root /absolute/dev \
  --contract /absolute/provider.json --contract-sha256 <policy-sha256> \
  --host-tools /absolute/host-tools --host-tools-sha256 <manifest-sha256> \
  --archive /absolute/zlib-1.3.1.tar.gz --seed /absolute/seed-cli \
  --output /absolute/fresh-evidence --work-parent /private/tmp \
  --hide /absolute/crt --hide /absolute/producer-worktree \
  --cc /absolute/clang --cxx /absolute/clang++ --linker /absolute/ld --ar /absolute/ar
```

The first development runs used rehearsal.6 and are not the final SDK claim. Replay harness failures exposed missing
explicit test-target builds, incomplete alias/TMPDIR execution permissions, a test-only string/path type error, and
Seatbelt's stripping/refusal of new setuid bits. The final negative fixture is created as data before sandbox entry;
the test requires its real setuid bit and the audit rejection, never skips it and never executes it. Oracle-only
failures identified a profile syntax error and the framework-Python/SDK-wrapper/SDK-make launcher chain. Finally,
denied xcrun cache writes changed configure's visibility probe and only 7/15 objects agreed. The oracle now receives
the same explicit compiler and OS SDK plus documented `xcrun_nocache=1`; the 15/15 assertion remains intact.
Native regression initially lacked its required CLI/project argv; the corrected invocation passes 921 checks. Its
retained stderr includes the intentional compilation-failure control, deprecated linker warnings and denied xcrun
cache writes from unrelated native fixture queries; all assertions still pass. The oracle's configure probes are
specifically cache-free, so those diagnostics cannot change the oracle's capability decisions.

Remaining: formal CRT table approval, native Windows static/shared replay, current-delta Linux replay where affected,
other ports/architectures, signature/export auditing and general dyld resolution. The audit is bounded to the declared
item/SDK, not a general loader emulator; a moved store/SDK root, official trust and release promotion are not qualified.

## Source-port D3 replay (Windows/x64, 2026-11-09)

**Common regression replay and a negative D3 result, not Windows D3 acceptance.**
The Linux implementation and macOS replay were reviewed at CLI
`4936df5e2abae90e84cd3a52d452b7a9bb612329` and CRT
`a62d5e2d3a17ed0984e659552413a6d044330f6c`. No CLI product, CRT runtime,
upstream source, recipe, public format or committed executable is changed by this replay.

### Inputs and boundary

Reuse the clean local Dev SDK `v0.0.1-rehearsal.10` built from CRT
`05b56788501b02f71a8b8084cc4041effa1475a9`. The producer diff to the reviewed
CRT tip changes four documentation files only, so no producer rebuild or new SDK
identity is claimed. The public SDK is copied out of its original handoff before
consumption. The root repository lock and ignored local SDK selection stay untouched.

- Compact product-source inventory SHA-256 (`include/`, `src/main/`, `crt.json`):
  `e55ce9ed997e619527aae9b62887a7ebee44d2cfe297c4bf0f2336c97cf80ca7`,
  identical to the macOS replay.
- Native compiler-policy SDK inventory SHA-256:
  `2e7843bcf3b77b09894a4172e8d7639835564ec7e70b2ee565f58762fb0b65e6`.
  Provider SHA-256: `5b1ad5ba0465268a8485035f92066b19e0df9942458c212804cd7121366d29d1`.
  These are exporter inventory/policy identities, not the release install-metadata digest.
- Independent CRT host-tools manifest:
  `513eab805ed0753b67d00939fd8b00e03a577f6f14cbe74b2ad4e3862691b1cf`
  (`v0.1.0-hosttools.20261103.windows.5`, retained local/dirty-assembler provenance).
- zlib archive: `9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23`;
  recipe: `dde944984d799197c0af1553ac7cf38139edc7b2e4e673ef9b4c17dd8c1a349b`.
- Native LLVM 22.1.8 in `C:/Program Files/LLVM/bin`; Windows SDK import libraries
  `10.0.28000.0/um/x64`. No WSL/MSYS/Git Bash substitution.

The producer contract driver exports fresh LF-normalized sources into
`C:/Users/Lee/AppData/Local/Temp/crt d3 한글 20261109 r4` and runs consumers with
an empty PATH under a per-run restricted SID. Native probes prove the repositories,
original SDK and producer worktree inaccessible. The test-only continuation uses a
new disposable workspace/SID for SDK-free help/version/doctor and probes denial of
the exported source/SDK/provider there. The SDK inventory is
compared before/after. Windows process accounting is not executable or network denial.
The driver enables `allow_dirty_sdk` explicitly, while the recorded SDK provenance
itself is clean; this does not promote a release.

### Results

| Check | Result |
|---|---|
| Full native CLI regression | 972 checks passed |
| Archive safety / gzip integrity | 214 checks passed (POSIX-mode-only cases are not Windows claims) |
| SDK store | 113 checks passed |
| Recipe reader / OS fixtures | 141 checks passed |
| Cold / warm self-build | 21 executed, 0 reused / 0 executed, 21 reused |
| SDK-free visibility/help/version/doctor and PE imports | 5/5 passed |
| Native D3 executor/store/project/command/oracle suites | All five compile; all five fail, exit 134 |
| Actual `port build zlib --json` | Exit 1, `the adapter entry for zlib has no layout for windows` |

The input-enabled executor suite fails its existing-path assertion because the
Windows host rejection precedes that check; the store suite expects ELF identity
from an SDK PE DLL; project/command fail at the missing Windows layout; the oracle
stops at `the port executor supports Linux and macOS hosts so far`. No assertion
was weakened or unsupported result converted into success. Default environment-
gated skips in the original aggregate are explicitly not accepted.

The tested CLI is 45,002,752 bytes, SHA-256
`643997d225a873a2155597d02cbbb59d2365c26a19fadbe409c1466ba72287f0`.
Its direct imports are only `kernel32.dll` and
`api-ms-win-core-synch-l1-2-0.dll`. The initial boxed bootstrap/native trace records
634 processes with no forbidden host interpreter/build-tool image. Follow-up traces
contain no undeclared images or timeouts. Original/copied SDK and copied/original
host-tools inventories stay unchanged. These are bounded native Windows/x64
results, not HTTP trust, Windows/arm64 or a release qualification.

### Unsupported Windows boundary

The product deliberately refuses Windows before a native source-port build can run:
`run_port_build` admits only Linux/macOS, the adapter has no Windows `port_layout`,
and `audit_port_item` admits ELF/Mach-O rather than PE. Windows recipe parsing alone
does not implement execution, publication or consumer proof. The pinned recipe's
producer-side Windows support does not confer CLI adapter support.

Static and shared variants therefore have no CLI-native build/link/run acceptance
here. No port item, lock pin or oracle equivalence is accepted. The gated suites are
actually invoked with their inputs; their failures stay failures. Implementing the
Windows executor/tool-path policy, PE audit/closure and provider mapping is the next
bounded feature increment, followed by both linkage variants and oracle comparison.
Formal CRT adapter-table review, Windows/arm64, affected Linux replay, official trust
and release promotion remain separate gates.

### Reproduction and retained failures

Raw evidence lives in this repository's ignored `out/windows-d3-20261109/`:
`contract-r4/` contains source/SDK inventories, commands, process images, raw output
and the failed aggregate; `d3/`, `d3-r2/` and `d3-r3/` contain input-enabled suite results, retained failures
and separate bare checks. `qualification.json` binds each selected receipt, final
fixture hash and unchanged SDK/CLI identity. The original aggregate is not relabeled as passing.
`identities.json` binds the product inventory and exact producer-driver hash.
The exported workspace retains the tested CLI and per-target native executables.
The tracked `bin/win-x64/crt-cli.exe` is intentionally not refreshed by a failed D3 replay.

The first two attempts stopped at stale replay guards: the source scan treated the
recipe JSON's documented `_WIN32` as consumer code, then rejected the private
`src/main/store_lock.h` introduced by D3. The producer driver now scans C/C++ source
and header suffixes and explicitly permits that internal helper. No OS macro was
added to product code. The third attempt failed when native LLD could not write its
argv recorder into the app-container temporary directory. The final invocation uses
an explicit ordinary test-host TEMP/TMP and retains all three failures; no global
security or tool setting is changed. Driver SHA-256:
`3bf505ded4a323aaf57b2a4019ca5ee35de3df57f495ab913cb2e1d43d58bb81`.
Python, SDK-wrapper probe compilation and restricted-token orchestration belong to
the replay host; the CLI control/app path still uses direct native argv execution.

The aggregate next exposed a Windows-only fixture compilation defect: assigning a
`filesystem::path` to the string-valued `os_sdk` relies on a POSIX implicit
conversion that Windows does not provide. The fixture now calls `.string()`; two
other fixtures likewise convert wide paths explicitly before `setenv`. Product
source, native policy, SDK and archive are verified unchanged before synchronizing
only tests. Project/command fixtures also set `USERPROFILE` for the Windows PAL's
home query. Two fstream calls pass `.string()` explicitly because this SDK does
not supply their wide-path overload; this qualifies the UTF-8 narrow calls, not
that overload. The first retry retained the remaining fstream compilation error;
the final command-only retry compiles and reaches the missing-layout rejection.
The continuation records the old/new fixture hashes and builds every
D3 target; the already-passing long native/archive/store suites are not repeated.
This is qualification across retained receipts, not one uninterrupted green run.

Run the existing Windows contract command in the development guide with the inputs
above, then use [the D3 follow-up driver](../guides/development.md#windows-d3-replay)
with its retained evidence directory, disposable build SID, pinned bundle and archive.
Use `--cases` for an explicit changed-fixture subset; retain the earlier receipts.
The follow-up returns nonzero for the unsupported suites rather than accepting skips.
Final follow-up driver SHA-256:
`0732eec9b4c9e624b37833341871020ca686152b372414d3e3f74c14c74c5257`.

## Source-port D3 Windows/x64 implementation and replay (2026-11-09)

The CLI now implements the previously refused Windows zlib slice: CRT-shell/make execution,
Windows layout, PE install audit, immutable port-store publication, project provider selection,
lock checks and the packaged producer-driver oracle. The earlier negative replay above retains
its original sources and outcome. Policy and rationale are owned by
[the Windows adapter design](../design/source_port_adapter.md#9-windows-adapter-policy-2026-11-09).

### Exact inputs and scope

Reviewed CRT `ff6b9e2` and CLI base `3db09d7563b25c2c9c487185dea84fee94a70703` plus the Windows implementation
and fixtures recorded by the final inventory. CRT runtime/SDK/recipe bytes are unchanged:
the existing clean `v0.0.1-rehearsal.10` SDK comes from producer
`05b56788501b02f71a8b8084cc4041effa1475a9`. Native policy is
`5b1ad5ba0465268a8485035f92066b19e0df9942458c212804cd7121366d29d1`; compiler-policy SDK content is
`2e7843bcf3b77b09894a4172e8d7639835564ec7e70b2ee565f58762fb0b65e6`;
the full copied SDK inventory is `69cce5d9c9e1abdca6a1aa3e712b2df5689690c05257c3fe1f886feebf0e34b0`.
Independent host-tools manifest is `513eab805ed0753b67d00939fd8b00e03a577f6f14cbe74b2ad4e3862691b1cf`
(`v0.1.0-hosttools.20261103.windows.5`, existing local/dirty-assembler provenance).
The unchanged zlib 1.3.1 archive is `9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23` and recipe is
`dde944984d799197c0af1553ac7cf38139edc7b2e4e673ef9b4c17dd8c1a349b`.
Native LLVM 22.1.8 and Windows SDK `10.0.28000.0/um/x64` remain explicitly declared inputs.

Final LF-normalized exported source inventory: `d6358a28c73958ec48403fb26b2c303598909f45bac3eb9ed40183f0cc4fd891`.
`qualification-final.json` records each product/test input hash and binds these receipts.
The tested CLI is 45,542,400 bytes, SHA-256 `d2208a85bbe5aa3ce85dd05fc45ddfdfe50ed0d3cb8883f222087d994a7ae07c`;
that exact image refreshes `bin/win-x64/crt-cli.exe` after qualification.
No root SDK/port lock, STATUS, public tag, trust default or release is changed.

### Native results

| Check | Result |
|---|---|
| Native / archive safety / SDK-store regression | 972 / 214 / 113 checks passed |
| port-recipe-test | 141 checks passed |
| port-build-test | 36 checks passed |
| port-store-test | 94 checks passed |
| port-project-test | 83 checks passed |
| port-command-test | 33 checks passed |
| port-oracle-test | 21 checks passed |
| Actual JSON `port build zlib` | Passed, both recipe roundtrips |
| Cold / warm self-build | 21 executed, 0 reused / 0 executed, 21 reused |
| SDK-free visibility/help/version/doctor and PE imports | 5/5 passed |

The project suite builds/runs C and C++ static/shared consumers and checks the actual provider:
static link evidence names the store archive; shared loaded-image evidence names the store DLL.
It exercises lock rejection and SDK-provider separation. This SDK has no declared shared-z variant;
that SDK-provider control is explicitly refused, rather than counted as a successful shared SDK build.
The store suite covers altered CPU, export name, unknown/host-runtime imports, SDK DLL lookup,
unreadable PE, foreign ELF, leaked paths, key sensitivity, publication/verify/recovery and reuse.
Both native and forward-slash job-path spellings are excluded from the published payload.

The oracle builds the unchanged recipe with the installed `crt-port-build.py`, compares the
file set, normalized pkg-config data, headers/man page, PE machine/export name/imports and
both recipe outputs. Its extra `lib/z.lib` must be a byte copy of `libz.a`; this sole layout
difference is explicit. In this run `libz.a` is byte-identical and the PE DLL differs;
machine, export DLL name, imports and recipe outputs agree. This is not a byte-reproducibility claim.

### Isolation, retained failures and reproduction

Fresh contract replay uses `C:/Users/Lee/s8/w`, a per-workspace restricted SID, empty PATH,
visibility probes and job-object process accounting. Repositories and original SDK are hidden;
the SDK-free checks additionally hide the copied source/SDK/provider. All declared product and
test inputs match the current checkout; no fixture synchronization was needed. Original/copied
host-tools and copied SDK inventories are unchanged. Contract replay observed
704 processes. D3 traces have no undeclared images/timeouts. Direct CLI
imports are only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`.
This is an observed process boundary, not network/executable denial or a ban on OS-internal CRT mappings.

Earlier attempts remain in `C:/Users/Lee/s5`, `s6`, `s7` and the unfinished `s8/d3`.
The restricted token exposed denied `llvm-ar` access through the rootfs tool-directory link;
job-local ar/ranlib scripts now execute the declared native tools directly. Replay accounting
then needed the store job directory for generated roundtrip executables. The oracle needed a
workspace copy of its test-host Python because the restricted SID could not read the profile
installation; no existing account/tool ACL was changed. A restart reused `s7/w` and stopped
with `FileExistsError`; final contract replay used fresh `s8/w`. The interrupted `s8/d3` is not
relabelled as complete: `s8/d3-final` reruns every D3 suite and actual command on those same
verified product/SDK inputs.

Use [the Windows replay procedure](../guides/development.md#windows-d3-replay): contract first,
then all follow-up suites with pinned host-tools/archive and the contract workspace SID.
Final follow-up driver SHA-256: `d22a45d9831b59984514a7ad1666224628df818864ca792455278aa091575d06`.
Full receipts/raw logs are retained under `C:/Users/Lee/s8` and copied to ignored
`out/windows-d3-20261109/final-s8/` for checkout-local inspection:

- `contract/inputs.json`: `919c2497af8e1d63c9a5915ab9ed29d6e8049ae688bb83de5ec7487d44e87d0b`.
- `contract/commands.json`: `c6b61aed07202f86e3f526a0a0ce5eb46f1b90c6f84237d9edffb7680b171a1c`.
- `contract/result.json`: `9bbfa8928b29b275d798d6e446dadec21f570f2c59ea933b105164af720f27c4`.
- `d3-final/commands.json`: `7d3a09d08e25bd0bea0a788069931c27af00317dab3a27ea68d08d38882ac535`.
- `d3-final/result.json`: `bf95dada9f0e49589e9530be629eaa5a8bef263b1133f2dbc99c9f31606c1335`.

This qualifies native Windows/x64 only. Formal CRT adapter-table approval remains pending;
affected common-change Linux/macOS replay, Windows/arm64, multi-port dependencies,
official trust and public release qualification remain separate work. Existing host baselines
retain their original inputs. No new producer SDK or runtime acceptance is implied.

## Linux D3 common-change replay and macOS handoff (2026-11-09)

Owner-requested closure baseline: CRT `21b9d0e`, CLI `2ae74d4`. Only documentation
and a Linux replay-host driver are added for this pass; product/recipe/runtime
bytes are not changed and `crt_review` remains pending. Prior Linux/macOS/Windows
records keep their own input identities; this is not a new three-host matrix.

### Exact inputs

LF-normalized `src`, `include`, `crt.json` compact relative path/hash snapshot:
`22720f7d9e223af06e41887ec0bed9ede55568ecdd6b9b5ef3499769893bee16`.
Fresh copied-source CLI: SHA-256
`c1da5728795f79d4f8a9bb610ba2bc3ca2cad08d8a55fd09d74b443fc1e63267`,
23,974,000 bytes. Source/SDK-only cold build executes 21 commands with no reuse.
The CLI is not a refreshed committed binary.

Reused Linux Dev SDK content
`ecbb920a8e63e337095c0839b2d897f653f012162164a1b7b4e85a66486b32cd`
and provider `30e67672117ae9b8d3b3d9476f381c3ec4049291bb593208abe541966953d956`.
This is the retained **dirty, unpromoted** developer SDK from producer
`b6bf52be64047e718dc0f2870472a5ffece913f9`; explicit dirty-SDK opt-in is preserved.
It is not a new clean producer build, rehearsal.9 reuse or release qualification.
Independent host tools `v0.1.0-hosttools.20261102.3` use manifest
`b13ae8a8e392f5c0310de8ae4c342a7c33fb45ac4270306b0fe9a78906fe72d6`;
source SDK is clean `49879bf`, assembler `8616fd6` dirty/local-only as recorded.
No provenance is relabeled. Native Clang/LLD 21 and explicit llvm-ar/ranlib are
identified by path and SHA-256 in the input receipt.

Producer/SDK recipe and test match the adapter exactly:
`dde944984d799197c0af1553ac7cf38139edc7b2e4e673ef9b4c17dd8c1a349b`
and `3d7460fb51e215424ef4fa36593cd7662bdcf83bbd1e986eb0ed746b07aebe62`.
Seeded zlib archive is
`9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23`.
The copied public SDK contains the packaged oracle; its exact bytes are included
in the full SDK inventory rather than substituted from the producer checkout.

### Isolation, scope and observed control limitation

`tools/replay_port_linux.py` copies public inputs outside source/producer trees.
Bubblewrap hides originals, denies network, exposes read-only SDK/host-tools/root
and private writable HOME/tmp/project output with the host PID namespace shared
for owner liveness. A native probe actually fails to read original repositories,
SDK and tools. SDK/source-free version/doctor and ELF inspection find no CLI
`DT_NEEDED`, RPATH or RUNPATH. Execve traces separate the native executor from
the explicitly labeled Python packaged oracle. Python/bwrap/strace are host
replay tools, not CLI/control/app prerequisites.

Input-enabled suite results (a skipped environment-free suite is not accepted):

| Suite | Checks passed |
| --- | ---: |
| port-recipe-test | 141 |
| port-build-test | 35 |
| port-store-test | 87 |
| port-project-test | 81 |
| port-command-test | 33 |
| port-oracle-test | 23 |

The port-provider proof maps the shared library from the immutable item and
names its archive/header in static link/dependency evidence; provider/lock
refusal and packaged oracle checks pass. The **SDK-provider C shared control**
prints `/usr/lib/x86_64-linux-gnu/libz.so.1.3.1`: this is a historical explicitly
unendorsed control in the test, not successful SDK shared binding. Its old
assertion proves absence of the port item only. Static SDK-provider evidence is
separate. Do not use the 81-check result to approve that C shared SDK mode;
producer TODO 6.4 retains C shared/compiler-policy/runtime-search review.
No host fallback is accepted as positive port/SDK binding evidence.

### Native macOS continuation

Use the same product/test snapshot above, with a native macOS SDK/provider,
independent bundle, LLVM/OS-SDK and seed from the identified macOS handoff.
Do not substitute Linux binaries/provider/tool pins. Run the six D3 suites and
native project regression through the [handoff procedure](../guides/development.md#d3-common-change-closure-and-native-handoff),
retaining exact input inventory and no-skips results. Inspect actual SDK and
port mapped-image controls and preserve old failures. Existing Windows/x64
qualification is reused for unchanged policy/product; Windows/arm64 D3 remains
separate. After macOS delta and producer decision, record adoption and only then
change the review marker/close D3. A review-marker-only edit must not change keys.

### Raw evidence

Ignored CLI `out/d3-closure-linux-20261109/replay-r1/` contains full source/SDK/
host-tools inventories, driver hash, per-call argv/stdout/stderr and result.
Work/handoff root is `/home/syszone/GitLocal/crt-cli-replay/d3-linux-819mdo83`.
Native execve traces are in `scratch/traces/`; compiler maps, port manifests,
negative/recovery fixtures and oracle trees are retained by input-enabled tests.
The completed closure is recorded below. This does not promote an SDK, update root/default locks,
refresh binaries, qualify Full installation or grant release approval.

The accepted replay passes **29/29 gates**, including **881 native checks**.
Actual `port build zlib` publishes once, repeats with `already_published: true`
and the same key, then `port verify` succeeds. The key is
`81dda528e5c9d082b0c16b4a77d0ebe6c60a3eb785cf7e458b0bb6ec19ddc46b`.
Warm CLI build executes zero commands. All original/copied SDK and host-tool
inventories and the product/test snapshot remain unchanged. Post-review of
3,473 non-oracle execve lines finds no host shell/interpreter or host
make/cmake/ninja/libtool execution; declared native compiler/linker/archiver,
pinned CRT tools and generated programs retain their own trace scope.

Accepted `result.json` SHA-256:
`817bd2ac03537554e3603ff0f9974f731c6b7737e8f656f1aa444c2adf4d5f10`.
`qualification.json` binds all input/result/command/ELF digests and captures the
unendorsed SDK shared-control output. All suites ran with inputs; no skip is
counted. This closes the Linux affected-common-code replay at this developer
combination only. macOS continuation and final producer/adoption review remain
open; the shared SDK control limitation is not waived by the aggregate pass.

## macOS D3 common-change closure replay (2026-11-09)

**Pass, native macOS/arm64: 29/29 gates on the first complete run.** This is the native continuation
of the Linux handoff above, not another SDK production, automatic adapter approval or a new three-host release matrix.
Review inputs: CRT `2fdce21d687936c313a3a5990d7acdc3ab824c54` and CLI
`938518c4b3bb2c887e921af602082b46ac9be5b4`. The latter's product/test inputs are unchanged from `2ae74d4`;
the later commits add documentation and the Linux replay driver. The macOS driver/fast host tests are the only code
changes made in this pass; `src`, `include`, `crt.json`, the root lock, committed binaries and STATUS are untouched.

### Exact native inputs

The copied LF-normalized `src`, `include`, `crt.json` snapshot contains 46 files and hashes to
`22720f7d9e223af06e41887ec0bed9ede55568ecdd6b9b5ef3499769893bee16`, exactly the Linux handoff fingerprint.
It is a fresh export and output, not reuse of the earlier macOS product binaries. Cold self-build executes **21**
commands with **0** reused. The resulting CLI SHA-256 is
`929f72913e28a4786cd51cb337a8ee7fb59bb4c4650a08ca594c048ee3114175`.

The existing clean local macOS/arm64 Dev SDK from producer `2f4103d97880d5a51c474ef7b65fe810186c49de` is reused:
version `v0.0.1-rehearsal.7`, content `02e67f3ef8e8eef48f4497c1f5f5ad938e2fdc98ff143fd6cdf849b46fec999b`,
portable provider `912094d0016e8d1a8a6c116e1b257867cfc2f284b148de8d5b419f4d6c97e189`.
The producer delta since that SDK is documentation plus the Windows-only contract replay script, which is not shipped
in this SDK. No runtime, wrapper, recipe or public ABI changed, so no SDK/GFX/Web/Full rebuild is required. This does
not relabel the SDK as built from CRT's newer documentation commit or adopt Linux's dirty developer provenance.

Independent host-tools manifest is `0a81db3eacb89b54c106d8f57bfd5a0e6bb57a24977e124f583e7c81751f1160`;
zlib archive `9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23`;
recipe `dde944984d799197c0af1553ac7cf38139edc7b2e4e673ef9b4c17dd8c1a349b`;
test `3d7460fb51e215424ef4fa36593cd7662bdcf83bbd1e986eb0ed746b07aebe62`.
The bootstrap seed is the prior qualified macOS CLI (`5564545c6b3e49e8f6b2cc3b0966360552e20c972e3da1a612c4b4ce4e110d84`).
Explicit Xcode Clang/Clang++, linker, ar, sibling ranlib and OS SDK are identified in the input/configuration receipts;
there is no dirty-SDK opt-in, inherited compiler search path or SDK modification.

### Boundary and evidence ownership

`tools/replay_port_macos.py` creates `/private/tmp/d3-macos-av_7os4h`, copies only the CLI's source/header/manifest inputs
and public SDK/tool/archive/seed payloads, and uses fresh private HOME/tmp/jobs. Seatbelt denies network and original
repository/producer/old-handoff access, outside-scratch writes and undeclared executable paths; generated scratch
programs are permitted. Native recipe execution uses pinned CRT tools plus declared vendor tools, not host shell/make.
This is an executable-path policy with actual denial probes, **not a macOS execve trace** or a general untrusted-code sandbox.

Separate bare-CLI calls hide the copied SDK, source, provider and bundle too. `version` and `doctor --bootstrap` pass,
and a native probe fails to open those inputs. The CLI's only direct dylib import is `/usr/lib/libSystem.B.dylib`.
Only the packaged-oracle call has a labeled wider interpreter/SDK-tool policy; its Python and producer driver are
replay prerequisites, not native CLI/control/app prerequisites. The pre-created setuid data-only audit fixture is
never executed. The source snapshot and original/copied SDK/tool inventories are checked after the suites.

Raw evidence: CRT's ignored `out/d3-common-macos-20261109/replay-r1/` holds the source/SDK/tool inventories, external
tool/driver hashes, per-call argv/stdout/stderr and final result. The retained work directory holds the actual
consumers, link maps, dependency files, negative fixtures and installed items. Run the seven `--cases` in the
[native handoff procedure](../guides/development.md#d3-common-change-closure-and-native-handoff) with fresh output/work
paths and these native identities. Do not substitute Linux SDK/binary/tool pins. Unchanged archive and SDK-store
implementations retain their earlier macOS baselines rather than being counted as newly run suites here.

### Completed results and receipts

| Input-enabled suite | Checks passed |
| --- | ---: |
| port-recipe-test | 141 |
| port-build-test | 40 |
| port-store-test | 102 |
| port-project-test | 81 |
| port-command-test | 33 |
| port-oracle-test | 41 |
| native-test | 921 |

All seven suites ran with inputs; no skip is counted. The actual JSON `port build zlib` publishes once, repeats with
`already_published: true` and the same key, then `port verify` succeeds. The key is
`d1cf55d897313fb79b1b25c5d7ba20027bbd18a4ae2be49a20041db4025e2797`, unchanged from the earlier macOS adapter
qualification. This demonstrates unchanged key inputs on macOS, not byte reproducibility or approval of review metadata.
Warm self-build executes **0** commands and reuses **21**. The tested CLI is **4,494,632 bytes** and is not copied into `bin/`.

The project suite still proves static C/C++ consumption with compiler depfiles/link maps and actual shared loading.
Separate `mapped-providers.json` probes pass **2/2** using the strict native executable policy: the port process names
its immutable item's `libz.1.3.1.dylib`; the SDK-provider control names `<copied-sdk>/lib/libz.1.3.1.dylib`, not host libz.
`consumer-bindings.json` passes the existing CRT binding/mixed-runtime audit on **nine images** (CLI, five port consumers,
two controls and port dylib). The new Windows runtime-path list does not inject `DYLD_*` on macOS; these are actual
Mach-O loader choices. The oracle installs the same eight paths and **15/15 static member objects are byte-identical**;
its intentional absolute install name and extra `@loader_path` entry remain separately asserted.

Original/copied SDK and host-tools inventories and the current product/test fingerprint are unchanged. The owner-process
check finds no remaining child under the new workspace. No product/SDK/recipe correction, fixture synchronization or
failed native replay was required. Seven fast replay-host Python fixtures also pass. Retained native stderr contains
intentional compile-failure controls, deprecated linker warnings and denied xcrun-cache writes from fixture queries;
all assertions pass. Oracle capability probes remain explicitly cache-free as in the prior macOS record.

Accepted `replay-r1/result.json` SHA-256:
`1f9f01cf43914e192e350759d31d734fc48356b0701f9f9ac5fc88480136650b`.
`qualification.json` binds source/CLI/SDK identity, input/command/result digests, suite counts, published key/manifest,
the replay-driver hash and both mapping/binding evidence files; its SHA-256 is
`6c68d56a680a9a20053aad5f66d849ed824b3c88fa28bd2170fbba568154dae2`.
Current source files match the recorded fingerprint. This closes the requested macOS affected-common-code gate only;
older records and failed identities retain their original scope.

Formal CRT adapter approval/adoption and D3 closure stay pending. Review metadata remains excluded from build keys;
no store/project pins, trust defaults, SDK assets or binary snapshots are promoted by this replay. The historical
Linux SDK-provider C shared control's host-libz resolution remains unendorsed under producer TODO 6.4; macOS's
provider controls must be observed on this native SDK independently. Windows/x64 keeps its exact unchanged
qualification; Windows/arm64 D3 and later dependency/preview work remain separate gates.


## D3 review metadata and existing item reuse (2026-11-09)

Scope: adopt CRT's [bounded zlib approval](https://github.com/webos21/crt/blob/90989acc52406bc036789f2f80b06bfb4c184473/docs/acceptance/sdk_split_acceptance.md#d3-adapter-contract-approval-2026-11-09)
after the synchronized macOS affected-source replay. Review baselines are CRT
`dfb83c47791ae4dce85a433e92e268b656cdf34d` and CLI
`8ad11dd95d09c416c62ddf4ea6d393e4f7c5279f`. Product code changes only
`crt_review` from `pending` to `approved`; the header/comment and focused test
changes are included in normalized product/test fingerprint
`dcc249452758589253093f21ed48f98fbf65f94bdfb0d9d00e4362e73550d4e5`.
Executor, key serialization, audits, recipe/test source and provider bytes are
unchanged. Old `pending` manifests are retained publication records, not a reason
to invalidate or silently rewrite a pinned item.

Inputs reuse the prior Linux public handoff: developer Dev SDK content
`ecbb920a8e63e337095c0839b2d897f653f012162164a1b7b4e85a66486b32cd`
(dirty producer `b6bf52be64047e718dc0f2870472a5ffece913f9`, never a clean RC),
provider `30e67672117ae9b8d3b3d9476f381c3ec4049291bb593208abe541966953d956`,
local-only host-tools manifest `b13ae8a8e392f5c0310de8ae4c342a7c33fb45ac4270306b0fe9a78906fe72d6`
and upstream zlib archive `9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23`.
External LLVM21 tool hashes and exact paths are in `inputs.json`. Producer and
SDK recipe/roundtrip-source hashes match the approved table. A fresh export
builds CLI `f926d397a8e83dce7a402bc565c636233dd7ddb355e31466abc291cf56f8d03d`.

Run `tools/replay_port_linux.py` with those inputs, the previous Linux D3 CLI as
`--seed`, `--allow-dirty-sdk`, `--hide /home/syszone/GitLocal/crt` and
`--cases port-recipe-test port-store-test port-project-test`. Exact argv and raw
stdout/stderr live under ignored
`out/d3-approval-linux-20261109/replay-r1/{inputs,commands,result}.json`;
external workspace is `/home/syszone/GitLocal/crt-cli-replay/d3-linux-j2t3sqw4`.
Result: **21/21 gates pass**, with input-enabled `port-recipe-test` **141/141**,
`port-store-test` **90/90** and `port-project-test` **81/81**. The actual CLI port
command publishes then reuses/verifies its new approved item; warm CLI build
executes zero commands. Bare version/doctor and import checks, native source-denial
probe, unchanged original/copied SDK/bundle inventories and no-host-interpreter
trace checks pass. The pure C shared SDK-provider control again maps host libz;
that observation remains unendorsed under CRT 6.4 and is not source-port proof.
`qualification.json` binds the input/command/result and retained-item receipts.
Its SHA-256 is `b3eff423726a92925ea106e469502f8da1eff3bfe9808d8bba6d93eb5f41cff2`; result SHA-256 is
`a6b20a3b1f97b3ba1aa2ede4df84cc6b8db38bdd3933a6229dd673b8f52c2cee`.

The focused store test adds a disposable pending-manifest fixture, proves equal
keys and verification/idempotent publication without changing its manifest
digest, then restores the fixture. No retained user item is edited by that test.

A separate read-only retained-input proof uses the new executable against the
previous run's actual pending items, not only a synthesized fixture:

- The original `port build zlib` inputs recompute key
  `81dda528e5c9d082b0c16b4a77d0ebe6c60a3eb785cf7e458b0bb6ec19ddc46b`,
  report `already_published: true` and pass `port verify`.
- The original command item's manifest stays
  `f5537655c06b1579b4c4c4824093f5a864838f268cdfb0782675759337a77ac0`.
  The prior project-test item has the same key and its own original evidence/
  manifest `56a0372b9545523fbbcc59d6bce09338bde74ac51ba55a284a319728f8cd4281`.
- A fresh copy of the prior pinned consumer's source, manifest, lock and local
  selection builds against that second item. C/C++ static/shared runs pass;
  the shared mapping names the original port item. Original/copied locks,
  manifests and selections, both store inventories, SDK and bundle are unchanged.
  Old roots are read-only in bubblewrap; only the new proof workspace is writable.

The retained-item proof passes **10/10 checks**; exact argv, file/inventory hashes
and outcomes are in `out/d3-approval-linux-20261109/existing-item-reuse.json`
(SHA-256 `111c5b3de8c7522e973a22fbbe2f4f92794e7dfffafc55623348c1630b088ae4`).
This explicitly preserves different immutable manifests for independently
published same-key builds; equal build keys are not byte-reproducibility proof.

This closes bounded D3 with the producer decision and [CLI adoption](../compatibility.md#d3-bounded-adapter-adoption-2026-11-09).
Existing Linux/macOS common-change and Windows/x64 qualification keep their
original exact inputs. No new native macOS/Windows run is claimed for the review
marker; unchanged execution/key/audit policy reuses that evidence. Full native
regression/oracle suites were not repeated for metadata-only adoption. Windows/
arm64 D3, Linux's unendorsed C shared SDK-provider control, D4, Full installation,
production locks, publisher trust and public release remain separate. Root locks,
committed binaries and old SDK/provider bytes are preserved.

## Signed public host-tools D3 replay (macOS/arm64, 2026-11-19)

**Pass: all six input-enabled D3 suites (442 checks), 27/27 replay gates.** This qualifies the newly published independent macOS host-tools
bundle with the pinned public macOS Dev SDK and current CLI source. It is not hosted integration or a CI input promotion.

### Inputs and publisher authentication

Host: macOS 27.2.1 (26B131), arm64, Xcode 27.2 (27B52). Producer checkout `84eec172a9268f58f1d61016f08d10b9cdb368bc`;
CLI checkout `c79d57c4c049ec651076fd648ad0e7b3630a638f`. Only the TODO marker was dirty during execution; no product/test/driver code changed.
Before committing, Windows/x64 documentation was synchronized from CRT `0d9d573` and CLI `2460919` and preserved alongside this result;
those commits change documentation only. The tested CLI source fingerprint still matches after the merge, so no code/input revalidation is implied.
The copied 46-file LF-normalized CLI source/header/manifest snapshot SHA-256 is
`b54ea39ae1bc663dcea6da1a7b72c659998ce289fc621b155642182e4402ec33`.

| Input | Identity |
| --- | --- |
| SDK | Public `v0.0.1-preview.20261110.macos.1`, producer `445f127dc2e1ef4ab538166aa2e374f25773a803`, clean provenance |
| SDK release manifest | `0981110c84e5d24a903dbd3965dbe92eb2fe405edfa89804e3086dfeb75983de` |
| SDK installed content | `e3dc7fb1810a3f78ab8ef33882225ccb562d21f6f5977a2037ab92819326bac8` |
| Portable compiler contract | `d5a100fdd0d38f940fe1c398996f013d57ccc7c4743af2b9ab4988c42b8de464` |
| Bootstrap CLI | Public, signed `v0.1.0-preview.20261117.macos-arm64.1`; executable `afcdf9b6a368e0c9c2efbfc9f2d8ac18945c310c361c627ac6e0c0d3e0df0073` |
| Independent host tools | Public, signed `v0.1.0-hosttools.20261119.macos-aarch64.1`; manifest `27fac5efbb6f846041b471d8b0be8e8004608ef5839ce4a2ef23c62aae8e07b8` |
| zlib 1.3.1 archive | `9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23` |
| Recipe / round-trip source | `dde944984d799197c0af1553ac7cf38139edc7b2e4e673ef9b4c17dd8c1a349b` / `3d7460fb51e215424ef4fa36593cd7662bdcf83bbd1e986eb0ed746b07aebe62` |
| SDK oracle script | `7b6811f8174474898d5c80cb9be46e5a7a6e275b3f88f0331e0c40bf241efc68` |

The public SDK and CLI were freshly downloaded; sizes, digests and signatures agree with `.github/ci/pins.json` for `macos-arm64`.
RSA-PSS SHA-256/MGF1 SHA-256/salt 32 verification uses the pinned publisher SPKI
`59218576956e493476bc36f7385d8e01a03ff9b92946a531b013ad3937d43fa2`. The host-tools archive/signature were already downloaded and verified
from their public release in [CRT's producer replay](https://github.com/webos21/crt/blob/84eec172a9268f58f1d61016f08d10b9cdb368bc/docs/acceptance/host_tools_acceptance.md#macoswindows-host-tools-publication-signatures-and-macos-replay-2026-11-19),
not rebuilt here. The SDK's independent byte verifier passes the original six-asset set; its separately verified detached signature is
kept outside that verifier's exact-set view. An initial attempt including `.sig` was correctly refused as an unexpected asset, not waived.

### Native execution and results

`tools/replay_port_macos.py` copies inputs into `/private/tmp/d3-macos-9eowrq1j`; both original repositories and original SDK/bundle roots
are unreadable to children. Seatbelt denies network, writes outside scratch and undeclared executable paths; copied SDK/bundle inputs
remain read-only. Native recipe jobs use the selected independent CRT shell/make/applets and explicit Xcode compiler/linker/ar/ranlib.
The oracle alone receives its labeled wider host-Python/interpreter/SDK-tools policy. This is not a general execve trace or untrusted-code sandbox.

| Suite | Passed checks |
| --- | ---: |
| port-recipe-test | 142 |
| port-build-test | 40 |
| port-store-test | 105 |
| port-project-test | 81 |
| port-command-test | 33 |
| port-oracle-test | 41 |

No suite was skipped. Static/shared configure/build/install, round trips and C/C++ port consumers pass. Header depfiles and link maps
select the port item; the shared image-enumeration test asserts port libz is mapped and SDK libz is absent. Its SDK-provider control instead
reports `/private/tmp/d3-macos-9eowrq1j/sdk/lib/libz.1.3.1.dylib`. The oracle agrees on eight installed paths, normalized pkg-config content,
both round-trip outputs and **15/15** static member objects. Archive container/shared image bytes intentionally differ: the native install
name is `@rpath/libz.1.dylib`; oracle LC_RPATH equals native LC_RPATH plus `@loader_path`. No difference was suppressed.

The actual JSON port command publishes key `a52143b2082ac5d9aa564edd9a771946694faf5d340ba459dbfa16fa65cfc05e`, then reuses that exact key
with `already_published: true`; `port verify` passes. Fresh CLI build executes 21 commands/reuses 0; warm build executes 0/reuses 21.
The resulting CLI SHA-256 is `d9b822adcc7e463dd21eaf80b3b2f9d77b7727b68a068fa740526cc1966eecdd`. Bare version/doctor, actual denied-read/exec
probes and unchanged original/copied SDK and host-tools inventories all pass. The CLI imports only `/usr/lib/libSystem.B.dylib`.
An additional CRT binding/mixed-allocator audit passes on nine images: CLI, five port consumers, two SDK controls and the port dylib.
No unexpected CRT-owned symbols bind to host libraries and no mixed allocator registry is reported.

### Reproduction, receipts and limits

Use the [macOS replay procedure](../guides/development.md#d3-common-change-closure-and-native-handoff) with these inputs and
`--cases port-recipe-test port-build-test port-store-test port-project-test port-command-test port-oracle-test`, fresh output/work paths,
and `--hide` pointing to the CRT checkout. Explicit Xcode tools and their hashes are in the input receipt; no dirty-SDK flag is used.

Evidence is retained in CRT's ignored `out/d3-hosttools-macos-20261119/`: `public/`, `public-input-verification.log`, `sdk-verification.json`,
`replay-r1/{inputs,commands,result}.json`, all per-call stdout/stderr, and `binding-audit.json`. The temporary workspace retains build jobs,
installed items, consumers, link maps and depfiles. Result SHA-256 is `3f2f3d4bd3ef90c8d7856259096d606d56ff893d0cba89b80f59ef16626d3cd6`;
binding-audit SHA-256 is `5b14c16161479e22cfdf1706a6d5deefe61f2924602850de1e4547c700b11727`. A slow project suite was sampled rather
than weakened: `port-project-sample.txt` shows SDK inventory hashing in lock validation, not a deadlock; the unmodified run completed.

No runtime, upstream, CLI product/test, SDK, root lock, default, binary, CI pin or workflow was modified. Full `native-test`, archive and
SDK-store suites were not repeated for this bounded host-tools replay; their existing baselines remain separate. Hosted macOS integration,
Windows/arm64 consumers/D3, private-DLL collision tests, other ports and production/default pin adoption are not closed by this result.
Windows/x64's separate [public-bundle consumer record](host_environment_acceptance.md#windowsx64-published-host-tools-consumer-replay-2026-11-19)
is preserved, not rerun or superseded by this Mac.
STATUS is unchanged.

## Linux C shared candidate consumer replay (2026-11-20)

This is the local Linux C portion of correctness P1-01, consuming CRT Tranche
6.4 / P0-01. [Compatibility](../compatibility.md#linux-c-shared-local-candidate-handoff-2026-11-20)
records both source/diff and executable identities. The
[producer record](https://github.com/webos21/crt/blob/main/docs/acceptance/sdk_split_acceptance.md#linux-pure-c-shared-provider-correction-2026-11-20)
records original signed Nov18 inputs, host-libz failure, candidate inventory,
wrapper patch and clean-artifact limits. The November 9 host-libz observation
above is preserved as a failure of that policy, not qualification of SDK shared
libraries. No SDK/CI/default/root/project lock is promoted in this pass.

### Native consumers and early refusal

Fresh CLI source is exported outside both repositories and built with only the
installed candidate and declared LLVM 21.1.8 tools. Static CLI self-build is
21 executed / 0 reused; native suite passes **949 checks**. A separate replay
uses bubblewrap with no network, read-only root/SDK, hidden producer/CLI source,
private HOME/tmp, cleared environment and empty PATH. SDK and consumer paths
include spaces and Hangul. The CLI runs directly from its copied executable;
no wrapper, CMake, Python or shell is required for native application builds.
The Python replay driver orchestrates these tests outside the product.

The **23-check** result covers four pure-C application combinations: static
runtime/SDK static zlib, shared runtime/SDK static zlib, shared runtime/SDK shared
zlib, and shared runtime/project DSO/SDK shared zlib. Actual CLI-reported link
argv is repeated with only a link-map output option added. Link maps and ELF
`DT_NEEDED` agree with loaded images; shared consumers map the exact selected
SDK libc/libz, and static controls have no dynamic C/zlib dependency. Project
DSO constructors, one errno address and cross-boundary allocation/free pass.
The same binaries execute with host loader 2.43 and pinned loader 2.39, without
`LD_LIBRARY_PATH`. CLI `run`, zero-command warm rebuilds and stable locks pass.
These loader probes do not substitute for native Ubuntu 24.04 host acceptance.

C and C++ static-runtime executables requesting shared SDK libraries directly,
through static-library dependencies, or via port providers are refused before
configure creates its binding or build creates output. All six manifest cases
retain their original unresolved locks and leave no `out/` or local binding;
focused native assertions cover the same condition. Existing project-DSO
runtime restrictions now run at that early boundary too. Omitting the explicit
dirty-SDK opt-in refuses the local candidate. No corrective compiler flags
are added to CLI or extension policy.

### Actual same-SONAME source-port regression

Run existing `tools/replay_port_linux.py --cases port-project-test` with the
candidate's exact SDK/contract pin, fresh output/source export and explicitly
verified public host-tools bundle. Host-tools input:
`v0.1.0-hosttools.20261116.linux-x86_64.1`, archive SHA-256
`811748496ed027339916609fceaee1a78c806d9dbdbb3aaa8b3a035095972155`, manifest
SHA-256 `9bd3ddf18176c5a875e137846edc4f7e62dc2f178e1f1afcc97533a4cc5f192a`.
Its pinned publisher RSA-PSS signature is independently verified. Pristine zlib
1.3.1 archive SHA-256 is
`9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23`.

The fresh port-project suite passes **82 checks**; adapter **17/17**. Both static
and shared upstream builds/smokes pass and publish one immutable port key,
`0f1d5c5caa2adeed75090f0292c64635b365cd5bef9ddba0465ffca926b96afd`;
reuse verifies the same item. Selected-port link maps and process maps name that
item. The SDK shared control now additionally requires the actual SDK libz
image when the provider declares shared C. Thus the SDK fallback correction
preserves explicit port priority even with the same `libz.so.1` SONAME.
The older provider's control remains explicitly unqualified. SDK and host-tools
inventories remain unchanged, original inputs are denied, warm build executes
zero commands, and execve traces show no host shell/interpreter in native jobs.
This selected suite is not a rerun of every D1/D3 suite or new host qualification.

Local evidence: `/home/syszone/GitLocal/crt-p0-c-shared-20261120/`, including
`cli-build.json`, `native-test.stdout`, `cli-consumer-result.json`,
`cli-replay-evidence/`, `port-project-argv.json`, `port-inputs.json`, and
`port-project-report/{inputs,commands,result}.json` plus stdout/stderr/traces in
the retained work directory. The recorded argv supplies explicit SDK/contract,
host-tools manifest digest, source archive, seed executable, LLVM tools,
`--allow-dirty-sdk`, `--cases port-project-test` and fresh evidence/work paths.

Remaining: clean producer artifact/contract qualification, affected native
Linux/aarch64/macOS/Windows replay of provider policy and generic closure
refusals, then explicit producer promotion and consumer adoption. Windows C++
compile-option correctness remains a separate prerequisite for P1-01 closure.


## Clean Linux C shared candidate replay (2026-11-21)

Use the verified archive and policy from the
[clean producer build](https://github.com/webos21/crt/blob/391ce0a2ec5fff74386a3f709472b9babcd1f532/docs/acceptance/sdk_split_acceptance.md#clean-linuxx86_64-c-shared-sdk-candidate-2026-11-21).
[Compatibility](../compatibility.md#clean-linuxx86_64-c-shared-sdk-candidate-2026-11-21)
records the exact clean SDK, policy, CLI and LLVM inputs. The consumer source
comes from a fresh Git archive of the implementation commit. Configure with
the extracted SDK, the portable contract and its SHA-256, and explicit LLVM
tools. Build the CLI using the pinned seed, then use the rebuilt executable.

The isolated 22-check consumer replay passed without the dirty-SDK opt-in.
It uses the same four C applications and six C/C++ refusals as the
[November 20 replay](#linux-c-shared-candidate-consumer-replay-2026-11-20).
The archive extraction and consumer paths include spaces and Hangul. Producer
and CLI source trees are hidden, SDK/root are read-only, and the network is
denied. Static/shared link maps and actual loaded images agree under the 2.43
and pinned 2.39 loaders on this host. CLI run and zero-command warm builds
preserve the lock. The six mixed-runtime refusals leave no output or binding
and preserve the initial unresolved lock.

The separate CLI `test --target native-test` run against the clean candidate
passes 949 checks. Its subprocesses cover native C/C++ project builds, test
jobs, runtime modes and selection failures.

The first isolated port replay passed the 82-check port-project suite. Its
subsequent public `port build` command refused the SDK's installed recipe
digest `23deb244c9fa1943316803d40f00b89417412b1e709d76a2f56c33a236d0bf5f`.
CRT [`7b84c9d`](https://github.com/webos21/crt/commit/7b84c9dde218b3cb2481221904ce8e4a875d80cf)
added only `source.mirrors` to the existing recipe. The adapter reported 14 of
16 gates passing and then failed while reading the missing success build key.

CLI `d729d29cdedc3cd3cce483af1a4d6f9855fae366` adds the exact mirror-only digest
alongside the previous digest and accepts bounded plain HTTPS mirror metadata.
Both recipes keep the same source archive SHA-256 and build policies. The CLI
build continues to require an explicit local archive and verify its bytes.
Per-recipe identity remains part of the immutable port build key.

Repeat the isolated replay with `--cases port-recipe-test port-project-test`
and a fresh evidence and work root. Use the same signed November 16 host-tools
bundle and pinned upstream zlib archive as the November 20 replay. The
147-check recipe suite, 82-check port-project suite and 19/19 adapter gates
pass. The SDK control maps SDK libz and the source-port consumer maps the
selected port. The command publishes
`5521d4b412cf369943a6597429901a081e07d236b557ec9da8cab886c4222cde`,
reuses it on the second call and verifies all 16 inventory entries. SDK and
host-tool inventories match before and after the replay.

Local evidence in `/home/syszone/GitLocal/crt-p0-clean-20261121` includes
`cli-build.json`, `native-test.stderr` and `cli-consumer-result.json` for the
initial CLI commit. `port-project-report` retains the first refusal.
`port-project-report-r2` retains the corrected CLI's inputs, exact argv,
runtime output, traces and result. Both runs use the same clean SDK artifact.

## Windows/arm64 pure C shared SDK replay and Integration at `44fbf24` (2026-11-22)

Windows/arm64 consumer replay of CRT Tranche 6.4 ([producer record](https://github.com/webos21/crt/blob/main/docs/acceptance/sdk_split_acceptance.md#windowsarm64-consumer-replay-of-the-ci-sdk-for-the-pure-c-shared-provider-2026-11-22)),
and the hosted Integration result for the lock fixes. **The SDK is a CI build, not a release:** nothing is promoted, no pin changes, no signature is claimed.

**Inputs.** SDK: CRT `5325cea0dc0428bc79ac8a40c852a514265bf726`, artifact `sdk-windows-aarch64-5325cea...` of
[SDK integration run 45002729132](https://github.com/webos21/crt/actions/runs/45002729132) (all five hosts succeeded), label `v0.0.1-ci.45002729132`; manifest 1,721 bytes SHA-256
`bf0942ef634a6afc74d2ed8563e518ebb692c6a6eeaf4e839223d76643c31205`, archive 69,784,515 bytes, installed content `12d7d2c82039e8a42463745a551f606b8197d420fc1e8a744b940f500f178cf8`, `bin\libc.dll` SHA-256
`76db2c708f8b59dec8c47bee22fbf73e4eb0c7fde3bd4cad5a411411217840c5`; CRT's independent `ci_sdk_release.py verify` reports `OK` on the downloaded bytes. CLI: `44fbf24048d9c9159bedf9fe7d5fc816c87af5ea`. Windows 11 arm64, LLVM 22.1.8
(`woa64`), roots with spaces and Hangul. Work roots were kept short: the first replays in this series failed on the 260-character path limit.

**Native CLI replay against the new SDK (CRT's `replay_cli_contract_windows.py`).** A hosted C++ seed built the CLI, which self-built (cold 21 executed / 0 reused, warm 0 / 21) and ran its own suites under the per-run
restricted token with an empty `PATH`, hidden producer and CLI trees and job-object accounting: native **1,041** checks, archive 214, SDK store 113, port recipe 147 and store-lock 9; 625 recorded processes; the executable
(46,039,552 bytes, SHA-256 `5b932e71864e2044978670bafe3514374a67954e4b6d344987b4a91099a19bfb`) imports only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`. The C variants (static library 27, shared library 25,
executable 25 checks) pass. Result SHA-256 `3302c02b...6787`.

**C static and shared runtime modes (new `tools/replay_c_shared_windows.py`): 36/36.** The CLI above installs the SDK from its manifest pin into a private store and builds C projects with `build --sdk`, no configure step, in a cleared
environment. Result SHA-256 `a0749e62...d504`.

| Case | Direct imports | Loaded `libc.dll` | Other |
| --- | --- | --- | --- |
| static runtime (control) | `kernel32`, `api-ms-win-core-synch` | none | warm build executes nothing, lock unchanged |
| shared runtime | `kernel32`, `libc.dll` | the installed SDK's `bin\libc.dll` | exits with `STATUS_DLL_NOT_FOUND` (0xC0000135) when the SDK `bin` is not on `PATH` |
| shared runtime + project DLL | executable: `kernel32`, `libc.dll`, `libcrt_provider.dll`; DLL: `kernel32`, `libc.dll` | the installed SDK's `bin\libc.dll`, one libc and one `errno` (checked by the program) | same start failure without the SDK `bin` |
| static executable depending on a shared library | | | refused ("a shared-library consumer must select shared runtime linkage"), no output artifact, lock untouched |

The loaded-image path is reported by the process itself (the producer's `sdk_c_provider_windows_test.c`, SHA-256 `1ae97a42...b9bd`, and `sdk_c_provider_dso.c`, `61d36186...2a42`: identified test inputs, not CLI build inputs) and is the
installed store copy, whose bytes equal the archive's `libc.dll`.

**Contrast with the published SDK.** The same driver and CLI against the published `v0.0.1-preview.20261118.windows.arm64.1` (manifest `354ab45f...eecc`) pass **30/36**; the six failures are the finding that the
correction fixes: the shared-runtime executable has no `libc.dll` import and loads none (it is linked like the static one), and the shared runtime + project DLL executable does not import `libc.dll` while its DLL does (two runtimes), so
it fails to run. Result SHA-256 `4ef3d82f...6561`. This preserves the old behavior as a failing baseline instead of overwriting it.

**Integration at the lock fixes.** [Run 45009815964](https://github.com/webos21/crt-cli/actions/runs/45009815964) (`workflow_dispatch`, scope `all`, `main` at `44fbf24`, 09:54:37-10:11:14 GMT): all 15 jobs succeeded: `pins`
and `redirect` on every host and `ports` on `linux-x64`, `linux-arm64`, `macos-arm64`, `win-x64` and **`win-arm64`**. The earlier manual run [45002751384](https://github.com/webos21/crt-cli/actions/runs/45002751384) (at `753c597`) was the
last ARM64 port pass before the final lock fix. `store-lock-test` is a PR test in `.github/ci/pins.json`, and the `CI` run [45008041906](https://github.com/webos21/crt-cli/actions/runs/45008041906) at `44fbf24` passed all six native legs
(per-leg check counts were not extracted from the logs).

**Scheduled run.** The last scheduled run before the fixes, [44898897532](https://github.com/webos21/crt-cli/actions/runs/44898897532) (2026-11-21 11:23 GMT, at `8374470`), failed only in `ports (win-arm64)`; the two before it passed.
The first scheduled run after the fixes, [45018368929](https://github.com/webos21/crt-cli/actions/runs/45018368929) (`schedule`, `main` at `44fbf24`, 2026-11-22 11:39:10-11:54:51 GMT), **passed all 15 jobs**, including `ports (win-arm64)` and the
other four `ports` jobs. Added after the rest of this record was merged: it started after the manual run above and was not known when that was written. Scheduled runs start between 11:23 and 11:54 GMT, not at the 03:23 GMT slot;
this is one scheduled run, not a proof that the failure cannot recur.

**Not covered.** Any release or promotion of the SDK and any pin change (the artifact is a CI build); the restricted-token adapter for the C replay (it uses a cleared environment, a private HOME and explicit LLVM tools; nothing is hidden and
no network is denied; the contract replay above does use the adapter); Windows/x64 and macOS CLI replays of this correction; Windows C++ `<filesystem>` and the curl compile options (separate CRT items); a Windows zlib or same-name provider
case (loader search differs from ELF); a second maintainer or independent review. Receipts are in the ignored local directories `cw/n1` (SDK verification, contract replay), `cw/n3` (36/36) and `cw/n4` (30/36).

## Windows/x64 pure C shared SDK replay on a hosted runner (2026-11-22)

The Windows/x64 counterpart of the [Windows/arm64 replay](#windowsarm64-pure-c-shared-sdk-replay-and-integration-at-44fbf24-2026-11-22), for CRT Tranche 6.4
([producer record](https://github.com/webos21/crt/blob/main/docs/acceptance/sdk_split_acceptance.md#windowsx64-consumer-replay-of-the-ci-sdk-for-the-pure-c-shared-provider-2026-11-22)). **It ran on a GitHub-hosted `windows-2022` runner, not on a physical x64 machine** (the machine used for the arm64 record is ARM64, and an emulated run would not be native evidence).
The SDK is the x64 artifact of the same CI build, **not a release**: nothing is promoted, signed or pinned.

**Run.** [Run 45032947370](https://github.com/webos21/crt-cli/actions/runs/45032947370), a temporary workflow on a throwaway branch (since deleted; the workflow is disabled), 2026-11-22 14:27:52-14:48:37 GMT, image `windows-2022` 20261111.635 (runner 20261116.370.1),
LLVM 22.1.8 x64 (Chocolatey, as in `ci.yml`), Windows SDK `um\x64` 10.0.26100.0. Inputs: CLI `6f7f8b96fd603da127908053c88e2bce719f8b1e`, checked out into its own path (the branch workflow file is not in the source); its `src/` is identical to `44fbf24`
(the only non-documentation difference is `tools/replay_c_shared_windows.py`). CRT `5325cea0dc0428bc79ac8a40c852a514265bf726` supplied only the replay tool and the two producer test sources. SDK: artifact `sdk-windows-x86_64-5325cea...` of
[SDK integration run 45002729132](https://github.com/webos21/crt/actions/runs/45002729132), label `v0.0.1-ci.45002729132`, manifest SHA-256 `e835d22d2081fd04039bfdd56a3c9b7f31d5fd2b259bfcceac1397115a9a9d4a`, installed content
`6efb616707f4a4b1387d8cf26f2f24e97d4792b46d538bdfef6242a0a32c96cb`, `bin\libc.dll` `2c02d41cea556b8ece5f00d0b03f1893ddc6ca779bf6615d02d5f2505b9301d0`; `ci_sdk_release.py verify` reports `OK` on the downloaded bytes (also run on this machine from the same artifact).

**Native CLI replay (CRT's `replay_cli_contract_windows.py`): passed.** A hosted C++ seed built the CLI, which self-built (cold 21 executed / 0 reused, warm 0 / 21) and ran its suites under the per-run restricted token with an empty `PATH` and job-object accounting
(583 recorded processes). The executable (46,030,848 bytes, SHA-256 `d63fbf45b2316d7a296283ca9d7ddfcbc07aafe3ef1bfa949ccd31feecb3522d`) imports only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`. All ten suites exited 0
(`native-test`, `archive-test`, `sdk-store-test`, `port-recipe-test`, `store-lock-test` and five input-gated `port-*` suites). **The check counts were not captured** (the uploaded receipt holds exit codes, not each suite's output), and the
five `port-*` suites print "skipped" and exit 0 without their host-tool inputs, which this replay does not provide: only the first five suites are substantive evidence here. Result SHA-256 `2e30f0c8...ec41d`.

**C static and shared runtime modes (`tools/replay_c_shared_windows.py`): 36/36** with that CLI and the SDK above; result SHA-256 `528fb7b3...307b`. Same cases and outcomes as arm64: the static control imports no `libc.dll` and loads none; the shared-runtime executable imports `libc.dll`
and the process loads the installed SDK's `bin\libc.dll` (the store copy), and it exits with `STATUS_DLL_NOT_FOUND` (0xC0000135) without the SDK `bin` on `PATH`; shared runtime + project DLL has one libc and one `errno` and the same start failure; a static executable depending
on a shared library is refused with no output artifact and an untouched lock.

**Contrast with the published SDK.** The same driver and the same CLI against the published `v0.0.1-preview.20261110.windows.1` (manifest `b0fca4c8...6976`, content `5bb55372...c7ef`) pass **30/36**; the failures are the same six as on arm64 (the shared executable has no `libc.dll`
import and loads none, so it also starts without the SDK `bin`; the shared runtime + project DLL executable does not import `libc.dll` while its DLL does, and does not run). Result SHA-256 `ac0e8bc8...5c62`. The old behavior stays as a failing baseline.

**First attempt, kept: failed at `build-visibility`.** [Run 45032665028](https://github.com/webos21/crt-cli/actions/runs/45032665028) stopped in the contract replay's visibility probe (exit 10): the restricted token could still read the CLI and producer checkouts because the hosted workspace (`D:\a`)
and `D:\r` inherit broad read grants. It is a workflow fault, not a product result. The retry adds the preparation CRT's `sdk-integration.yml` uses for the same proof (this user, SYSTEM and Administrators get access, `Users`, `Authenticated Users` and `Everyone` are removed) and leaves the
probe's denial check unchanged.

**Not covered.** A physical x64 machine; the per-suite check counts and the port suites' substantive runs; macOS; release, signing or pin adoption of any SDK carrying the correction; Windows C++ `<filesystem>` and the curl compile options (separate CRT items); a Windows zlib or same-name provider case. The receipts
(`win-x64-ci-sdk-replay-receipts`) expire 14 days after the run; the hashes above identify them, and copies are in the ignored local directory `cw/x2`.

## macOS/arm64 pure C shared SDK replay (2026-11-23)

Native consumer replay for CRT **P0-01 / Tranche 6.4** and CLI correctness **P1-01**. CRT `3c8c712`, CLI
`01d25328137b6382612d1900884453faecefc625` and extension `8c13564` were synchronized with clean main branches. The CLI's product and
`src/test` remain unchanged; only replay tooling and documentation are added. No extension process was launched.
[CRT acceptance](https://github.com/webos21/crt/blob/main/docs/acceptance/sdk_split_acceptance.md#macosarm64-pure-c-shared-provider-replay-2026-11-23)
owns the producer artifact, manifest/archive/source-asset hashes and independent verification; [compatibility](../compatibility.md#macosarm64-c-shared-ci-sdk-qualification-2026-11-23)
owns the exercised combination, not a new default pin.

### Inputs and isolation

SDK: macOS artifact ID **14746818377** from [SDK integration 45002729132](https://github.com/webos21/crt/actions/runs/45002729132),
producer `5325cea0dc0428bc79ac8a40c852a514265bf726`, version `v0.0.1-ci.45002729132`. This is the same clean build consumed by Windows,
not a release. Manifest SHA-256 `3ed66f8eb02ef1a2ab6674d7808a74ca632a819d045e2e3a3f3e1369932610c8`, content
`8c5c68594c5845c1f343e8fa452bf0dd4800eb857d3dd20643bb45726ac981b6`, portable contract
`456c37bcdef1de93a07517321a98e80cc982c16f3f44f84a9bb5defacfa389ee`. The SDK verifier reports OK, producer/compile provenance is clean,
and SDK selection uses `allow_dirty_sdk: false`. The producer's macOS contract driver previously hard-coded dirty opt-in; it now has an
explicit `--allow-dirty-sdk` option, default false, checks the selected flag and records it. No SDK bytes are patched.

Host: macOS 27.2.1 (`26B131`), arm64, Xcode 27.2 (`27B52`), Apple Clang 21; explicitly declared Xcode clang/clang++/ld/ar and OS SDK.
The SDK-only CLI executable is **4,427,208 bytes**, SHA-256 `c712e5e2c1e61558bc5624e559301b8952c1336d3fe327a3907e09f2f0cd0a06`.
It imports only `/usr/lib/libSystem.B.dylib`; bare help/version/doctor and the build/bare source/SDK denial probes pass.
The self-build executes **21** commands / reuses **0** cold, then executes **0** / reuses **21** warm. Contract replay result SHA-256
`5d8135597ce7bb94d0e0e4a2deeb2d3237bf424f059b9567640f93c58ee3aa2b`.

The separate C replay installs the archive with its independent manifest pin into a private store, builds through `build --sdk` without
a configure step, and runs under Seatbelt: original CRT/CLI/extension roots and original SDK/CLI inputs are unreadable, network is denied,
only declared build executables and scratch consumers can execute, HOME/temp/PATH are controlled. It is a native C workflow, not a host
compiler/runtime substitute. SDK inventories are compared before/after; this does not claim separate write-denial of the SDK installed
inside the writable scratch area. The orchestrator and `otool`/binding auditor are test-host tools only.

### Results

| Check | Outcome |
| --- | --- |
| Native suite | **984** checks |
| Archive / SDK-store / recipe / store-lock | **221 / 114 / 147 / 9** checks |
| C provider replay on the clean CI SDK | **76/76** gates |
| Same C replay on the existing published Mac SDK | **76/76** gates |
| Actual source-port provider replay | **20/20** gates; recipe **147**, project **81** checks |
| Binding/mixed-runtime audits | **8 + 7** images, no issues/new exceptions |
| Host-neutral replay/parser fixtures + Seatbelt fixtures | **5 + 6**, no skips |

The generic CLI test invocation also runs five input-gated port executables without their input environment; those explicitly print
skipped and exit 0. They are **not** five additional port passes. The separate recipe/project replay supplies the affected source-port
evidence; the other three port suites are not rerun in this bounded pass.

`replay_c_shared_macos.py` covers these cases with captured compiler argv, map-producing relinks, `LC_LOAD_DYLIB` dependencies and
the process's public PAL image report (`crt_dl_iterate_images`, not direct dyld declarations):

- Static runtime / SDK static zlib: SDK libc/zlib archives appear in the map, no CRT libc/libz dylib is mapped.
- Shared runtime / SDK static zlib: SDK libc is mapped exactly once, no libz dylib is mapped, no static CRT is in the map.
- Shared runtime / SDK shared zlib: only the selected installed SDK libc/libz are mapped, not Apple's libz.
- Shared runtime / project dylib / SDK shared zlib: executable and dylib depend on shared CRT, both constructors run, one `errno`,
  and allocation from the dylib is freed by the executable. Exactly one project dylib is mapped.
- Explicit same-install-name provider: a byte-identical copy of SDK zlib in an explicit directory is selected by a controlled relink with
  that RPATH before the SDK fallback. The actual mapped libz is the explicit copy. This is a loader-search control, not a new source port
  or a CLI feature for arbitrary link flags.
- Denying the installed SDK libc makes each shared executable fail to start without the success marker and with a libc loader error.
- Static executables reaching a shared project library, a shared SDK library, or the latter through a static project library are refused
  before binding/output creation; unresolved locks are untouched. Successful cold/warm/run cycles preserve their exact locks.

The C fixture is CRT-owned `libc/tests/sdk_c_provider_images_test.c`, SHA-256
`719999d2e32050f82219fd413e1d6a77cffb216b55bf8b35b7cce0351141082d`; the DSO fixture is unchanged `sdk_c_provider_dso.c`,
SHA-256 `61d361869db2ad18a9529a2a2ca1c0bbc8f4eeb5fdabc0f8d341e9839e4ada42`. They are copied as identified test inputs; the CLI
product never includes producer-private headers or build files. The driver SHA-256 is
`cfb87ae6378262e2ee633b998da821f398ec52959909aae561f4221869d21827`.

### Published baseline and real port

The same rebuilt CLI and final driver on cached `v0.0.1-preview.20261110.macos.1` also pass **76/76**. Manifest/archive/contract pins
were rechecked against unchanged `pins.json`; prior public signature verification is linked from the earlier Mac public-bundle record,
not rerun or claimed as new signature proof. Its manifest is `0981110c...83de`, content `e3dc7fb1...bac8`, contract `d5a100fd...e464`.
Unlike the Windows/Linux baseline, Mac's exported C shared mode already uses CRT dylibs and its SDK RPATH. Neither baseline is overwritten.
Qualification here is of the native exported argv; a raw wrapper invocation setting only the neutral linkage hint is outside this matrix.

The existing `replay_port_macos.py`, with only `--cases port-recipe-test port-project-test`, rebuilds the same CLI product in fresh scratch,
uses the clean CI SDK, the unchanged signed `20261119.macos-aarch64.1` host tools (manifest `27fac5ef...e07b8`) and pristine zlib 1.3.1
(`9a93b2b7...2df23`). It configures/builds/installs both static/shared forms and runs C/C++ consumers with source inputs hidden. A second
direct run under its retained Seatbelt policy verifies the project suite's actual selected paths:

```text
port consumer: .../crt-port-project-DmM3ga/home/.crt/ports/store/4bdfadb269f5eabb97561f67279a5852c4e991daf19dec09927a6ea66244a81f/lib/libz.1.3.1.dylib
SDK control:   /private/tmp/d3-macos-tzsiw8az/sdk/lib/libz.1.3.1.dylib
```

The real JSON `port build` publishes key `5a3ae0a17f64da82240888310be7d8b4526632e5ff49ada548bdb761e62e5c8d`, then reuses exactly that
key and `port verify` passes. The separate project suite uses its own store/key above; those are not conflated. Fresh port-replay CLI
SHA-256 `5575babbab9a77a8ae7ae7c77051994caec20c099916265ef8d2c049dfc4523f` differs by path/build inputs, not a product source change.
Binding audits cover the C/CLI/SDK images and actual port C/C++ consumers/provider, with no unexpected CRT-owned host binding or mixed
allocator registry. No upstream source or compiler-policy override was used to obtain the passes.

### Reproduction and retained failures

Use the producer's `replay_cli_contract_macos.py` with an extracted clean SDK and explicit Xcode tools, **without** `--allow-dirty-sdk`.
Then use the rebuilt `bare/crt-cli` and the manifest-pinned release asset directory:

```sh
python3 -B tools/replay_c_shared_macos.py --cli /absolute/rebuilt/crt-cli \
  --release-dir /absolute/release-assets --manifest-name release-manifest-dev-macos-aarch64.json \
  --manifest-sha256 <independent-manifest-pin> \
  --c-test-source /absolute/sdk_c_provider_images_test.c --c-dso-source /absolute/sdk_c_provider_dso.c \
  --output /absolute/new-evidence --work /private/tmp/new-c-provider-work \
  --cc /absolute/clang --cxx /absolute/clang++ --linker /absolute/ld --ar /absolute/ar \
  --os-sdk /absolute/MacOSX.sdk --hide /absolute/crt --hide /absolute/crt-cli --hide /absolute/crt-vscode
```

Evidence root in CRT's ignored `out/p0-c-shared-macos-20261123/`: C result `c-provider-r3/result.json` SHA-256
`ca747badc9187df0b567374bea75c6836890e6f53e7c659c2e98f8fdc9b176af`, baseline `published-baseline-final/result.json`
`193e5ea9bcfa488b9d23b7f13114b2a10d007c800f63258636f2d81bd38125e1`, port `port-project-replay/result.json`
`a5add0c57871cf768afee0bac9a287e2aa3a18a8ae0e7f42be8b24dab9f4a424`. Full per-call output, commands and maps are retained, as are
`binding-audit.json`, `port-binding-audit.json` and `provider-observations.json`.
The first artifact-root verifier attempt, C replay r1 (alias versus canonical library argv), r2 and first baseline (`sdk verify` needs the
installed directory name, not content hash) are retained as harness failures. Final fresh runs fix the call sites; no product failure,
integrity check, skip or output gate was waived. Source/SDK/bundle inventories are unchanged.

**Limits.** No release/signature/pin promotion, current Windows persona/`<filesystem>` replay, raw neutral-only C wrapper hint test,
extension-host/clangd/debugger execution, other-host rerun, full five-suite port replay, GPU/Web rebuild or STATUS update. This SDK predates
CRT `3c8c712`'s Windows header persona fix. Producer promotion and coordinated consumer adoption remain open; this closes the native Mac
P0 replay slice, not all of consumer P1-01 or producer Tranche 6.4.

## Windows/x64 pure C shared SDK replay on a physical machine (2026-11-23)

The physical counterpart of the [hosted Windows/x64 replay](#windowsx64-pure-c-shared-sdk-replay-on-a-hosted-runner-2026-11-22) ([producer record](https://github.com/webos21/crt/blob/main/docs/acceptance/sdk_split_acceptance.md#windowsx64-physical-machine-pure-c-shared-provider-replay-2026-11-23)). Windows 11 Pro 10.0.26100 x64, LLVM 22.1.8. The SDK is a locally built, unpromoted candidate of CRT `770ed07b`
(`v0.0.1-rehearsal.11`, manifest `92f844b3...57b5`, content `eb41ca93...aeec`); CLI `c297a65`. Nothing is released, signed or pinned.

**Native CLI replay: passed.** The SDK alone built the CLI (`2543b1da...e877`, 46,048,256 bytes), which self-built cold 21 / 0 and warm 0 / 21 under the restricted token with 736 recorded processes; native 1028, archive 214, SDK-store 113, recipe 147 and store-lock 9 checks pass.
**C static/shared modes (`tools/replay_c_shared_windows.py`): 36/36**, result SHA-256 `a695516627fdc3016453f0dc89b74c2772b1038715312a61f29e1f12fa74d5d7`: the loaded `libc.dll` equals the installed SDK's. The published `20261110` SDK passes 30/36 with the same six failures
(result `e8bcd602...8293`), kept as the failing baseline.

**Not covered.** Promotion, signing and pin adoption; the port suites' substantive runs; Windows C++ `<filesystem>` and curl options. Evidence: `C:\Users\Lee\s13\`.

## Windows/x64 external C++17 persona consumer replay on a physical machine (2026-11-23)

Consumer replay of CRT Windows C++ **P1-01**, the Dev profile's `consumer_compile_options` (`-U_WIN32 ...`) that made a consumer's `std::filesystem::path` a `char` string against the packaged
`wchar_t` libc++, fixed by CRT `3c8c712` (CRT-owned `curl/curl.h` and `mbedtls/platform.h` shims, empty `consumer_compile_options`). A single-CLI smoke or the C shared replays do not exercise this. Windows 11 Pro 10.0.26100 x64
(physical), LLVM 22.1.8, Windows SDK `10.0.28000.0`. The SDK is the locally built, unpromoted candidate of CRT `770ed07b` (`v0.0.1-rehearsal.11`, manifest `92f844b3649aae7b59628f33bc59a4f450b50394fa49239b3f417a75e09d57b5`, content
`eb41ca930c9e7ed2dd8e972fa48a3c520380b9c95d2560db7d1fc1956162aeec`) that the [C shared record](https://github.com/webos21/crt/blob/main/docs/acceptance/sdk_split_acceptance.md#windowsx64-physical-machine-pure-c-shared-provider-replay-2026-11-23) used; the hosted
`sdk-integration` run [45099082349](https://github.com/webos21/crt/actions/runs/45099082349) of the same commit passes all six jobs. CLI: the executable `2543b1da...e877` that this SDK built from `c297a65`. Nothing is released, signed or pinned.

**Driver.** New `tools/replay_cpp17_consumer_windows.py` (cleared environment, private HOME, explicit LLVM tools, SDK installed from the manifest pin, `build --sdk` and no configure step). The C++17 project includes `<curl/curl.h>` and `<mbedtls/platform.h>`
first, the order that exposed the defect, then checks `std::filesystem` lexically and on the real file system (create, size, directory iteration, `weakly_canonical`, removal), `curl_socket_t`, libcurl and mbedtls linkage, for a static and a shared runtime; the first cases read the SDK's own
`development.json` and require an empty `consumer_compile_options` and the two shims.

**Corrected SDK: 22/22** (result SHA-256 `b47dd9eac19cc16f88f0da9ed6d20347bfa58fb0706c25fde0f2a2d58c595598`, consumer source `57c82096...`): no consumer option, both shims, cold build executes and warm build none, every check passes and `crt-cli run` works for static and shared runtime.
**The published `v0.0.1-preview.20261110.windows.1` SDK is the failing baseline: 5/16** (result SHA-256 `82f16ab704388771382e6db750552cc30dc7f1a27d63b14911f62f8763b8e4e4`): its contract still lists `-U_WIN32 -U_WIN32_WCE -U__WIN32__ -UWIN32 -U__MINGW32__`, it has no shims, and the consumer does not compile (`curl/curl.h` needs `winsock2.h`).

**Findings, kept.** (1) The first attempt failed to compile the corrected SDK's consumer: `std::ofstream(const std::filesystem::path&)` has no matching constructor, because `path::value_type` is the packaged libc++'s `wchar_t` (4 bytes, CRT builds `wchar_t` as `int`) and its `<fstream>`
has no wide open. The consumer therefore opens the file through `path::string()`; this is a producer follow-up, recorded in CRT TODO, not hidden in the CLI or in a compile option. (2) The SDK declares no shared variant of libcurl, so the shared-runtime consumer links the SDK libraries statically
(`sdk_library_linkage: static`), which the contract allows. (3) The second attempt asserted a 2-byte `value_type` and failed; the assertion was wrong for this persona and now states the type, not a size guess. Retained outputs are in the evidence directory.

**Not covered.** Windows/arm64 (a separate replay on an ARM64 machine), a release, signing or pin adoption, and the hosted x64 artifact. Evidence (outside the repositories): `C:\Users\Lee\s13\` (`cpp17-new-out`, `cpp17-new-out2`, `cpp17-new-out3` and `cpp17-new-final-out`; `cpp17-pub-out` and `cpp17-pub-final-out` for the baseline).

## Windows/arm64 external C++17 persona consumer replay (2026-11-23)

The Windows/arm64 half of CRT Windows C++ **P1-01**: the corrected Dev profile (`consumer_compile_options` empty, CRT-owned `curl/curl.h` and `mbedtls/platform.h` shims; CRT `3c8c712`) consumed from outside the
producer tree by the CLI, with the same new driver and consumer source as the [Windows/x64 replay](#windowsx64-external-c17-persona-consumer-replay-on-a-physical-machine-2026-11-23). A single-CLI smoke or the C shared
replays do not exercise this. Windows 11 Pro 10.0.26100 arm64 (physical), LLVM 22.1.8 (`woa64`), Windows SDK `10.0.28000.0` `um/arm64`; CRT `2136293` (docs only), CLI `6e484cc`.

**SDK.** The `sdk (windows-aarch64)` artifact of the hosted [`sdk-integration` run 45099082349](https://github.com/webos21/crt/actions/runs/45099082349) at CRT `770ed07b65102529fbeeeedebd8753f6497f48d8` (the same commit as the x64 record), CI label
`v0.0.1-ci.45099082349`, downloaded and checked from its bytes: release manifest `84c90909b5341e7a9eaf150e30a2a745ee4ff15642b9c28822f8de606310675a`, archive `f98077fd...273f` (69,787,626 bytes, equal to the manifest), installed content
`b592e3cc13545c0bb3a86f4c5f7222d62b551a5e2a4c634f61a87caa70b4d617`; the profile lists capability `public-header-persona-1`, an empty `consumer_compile_options` and the two shims, with a clean producer tree. A CI artifact, not a release: unsigned, unpromoted, no pin.

**CLI.** CLI `6e484cc` built from a fresh local clone by that SDK alone through CRT's native contract replay (`replay_cli_contract_windows.py`; both checkouts hidden, restricted token, empty `PATH`): cold self-build **21 executed / 0 reused**, warm **0 / 21**,
626 recorded processes, the native suite and the cached-build and bare help/version/doctor steps pass (result SHA-256 `9d5c65809e3ba460b66f242288306da78d4501a96c945cdfa347cb1a2fe5206a`); executable
`02decf655be45388615dcd70e05d58ec3ff4a2f475125fc15a8618e994b3e46c` (46,030,848 bytes). The per-suite check totals were not extracted for this record.

**Corrected SDK: 22/22** (`replay_cpp17_consumer_windows.py --host-arch aarch64`, result SHA-256 `0f62da2552ca7159244633139a955160e0fbb219c2ebef4049dd994ae25dd6ac`, consumer source `57c82096...7635`): the SDK installs from the pinned manifest, declares no consumer
option and ships both shims; for a static and a shared runtime the cold build executes and the warm build executes nothing, every `std::filesystem` (lexical and real file system), `curl_socket_t`, libcurl and mbedtls check passes, `path::value_type` is the packaged
libc++'s `wchar_t` (4 bytes in CRT) and `crt-cli run` works.
**The published `v0.0.1-preview.20261118.windows.arm64.1` SDK is the failing baseline: 5/16** (result SHA-256 `4aaf8f1f58dda802f8318acd44a3a1fc486df9d55f170cb72ae26f9f695c8aaa`, manifest `354ab45f...cecc`, content `3b251637...621f`): its contract still lists `-U_WIN32 ...`, it has no shims and
the consumer does not compile. Same CLI, same driver, same consumer source: the difference is the SDK.

**Isolation and limits.** Cleared environment, private HOME and explicit LLVM tools; not the restricted-token adapter, nothing hidden from the consumer and no network denial (as in the x64 record). The findings of the x64 record stand unchanged on arm64: `std::ofstream(const std::filesystem::path&)` does not compile against the
packaged libc++ (a producer follow-up, now CRT PAL-05) and the SDK has no shared libcurl, so the "shared" consumer links the SDK libraries statically. No product, schema, command, lock or compiler-policy change, and no CLI or extension flag compensates for the producer.
**Not covered:** a release, signing or pin adoption (CI-01 owns promotion; a Windows SDK carrying the correction is not published), macOS and Linux (no shims there; the hosted jobs of the same run pass), and a restricted-token variant of this driver.
Evidence is under the ignored local `C:\Users\cmjo\r1\` (`artifact`, `contract`, `cpp-new-out`, `cpp-pub-out`), outside both repositories.

## Windows/arm64 direct path stream open replay of the PAL-05 fix (2026-11-23)

CRT PAL-05 (`std::ifstream`, `std::ofstream`, `std::fstream` and `std::filebuf` path constructors and `open()` did not compile on Windows against the packaged libc++) is fixed by CRT `111c351`: a private UTF-32 to UTF-8
conversion inside `<fstream>` and the ordinary narrow open, no libc ABI or libc++ export. The [Windows C++17 persona replays](#windowsarm64-external-c17-persona-consumer-replay-2026-11-23) opened their file through
`path::string()` because of this finding; `tools/replay_cpp17_consumer_windows.py` now opens it with the path itself (`ofstream(path)`, `ifstream(path)`, `open(path, app)` and `trunc`), keeping the 22-case structure.
Windows 11 Pro 10.0.26100 arm64 (physical), LLVM 22.1.8, Windows SDK `10.0.28000.0`; CLI sources `183178d`, the CLI executable is unchanged: `02decf65...e46c`, built from `6e484cc` by the earlier SDK (it is not rebuilt by this SDK, and the CLI source did not change).

**SDK.** The `sdk (windows-aarch64)` artifact of the hosted [`sdk-integration` run 45131205714](https://github.com/webos21/crt/actions/runs/45131205714) at CRT `111c351ab7e6c886f33d48619b5591214a53115b` (six jobs pass), CI label `v0.0.1-ci.45131205714`, checked from its bytes: release manifest
`6be77df8bd10b72fd18219f94e33aa253a62137416df10d93d9cee2c764d7945`, archive `165ba38e...9e6b43` (69,795,213 bytes, equal to the manifest), installed content `4a22ccd56e04bb3fccc3860636926468b7cdb5bb55381ef05216f7ef17104b43`; the installed `fstream` carries
`__crt_wide_path_to_utf8` and `_LIBCPP_HAS_OPEN_WITH_WCHAR` is 1 for the Windows persona. A CI artifact, not a release: unsigned, unpromoted, no pin.

**Fixed SDK: 22/22** (result SHA-256 `0233a6d0f11c2e1827f3cf1b19855aa88dea8ddf14d016f05c4ca7f512fcf396`, consumer source `e8f70c8c...b55b`): static and shared runtime, cold build executes and warm build executes nothing, every `std::filesystem`, `curl_socket_t`, libcurl, mbedtls and direct
path-open check passes, and `crt-cli run` works.
**The SDK before the fix is the baseline: 8/16** (CRT `770ed07b`, `v0.0.1-ci.45099082349`, manifest `84c90909...0675a`, result SHA-256 `2a8b71aa6743ab6ada4ead752c67da3659bae7539ddbac3109b102c604f1b817`): same CLI, same driver, same consumer; the persona cases pass and
both builds fail at `std::ofstream out(root / "inner" / "data.bin", ...)` with `no matching constructor for initialization of 'std::ofstream'` in `<fstream>`. The difference is the SDK.

**Limits.** Cleared environment, private HOME and explicit LLVM tools, as before. Not release or pin adoption (CI-01), no CLI, schema, command or lock change. The file name used here is ASCII: names above U+FFFF are a separate libc++ filesystem defect
(CRT PAL-06), and the stream open of such names is covered by CRT's shared SDK consumer. **Windows/x64 is not run here** (this machine is arm64): the hosted `windows-x86_64` job of the same CRT run passes the shared consumer test, and the physical x64 replay is one command
on that machine with the x64 artifact of run 45131205714: `python tools/replay_cpp17_consumer_windows.py --cli <x64 crt-cli.exe> --release-dir <artifact dir> --manifest-name release-manifest-dev-windows-x86_64.json --manifest-sha256 <manifest pin> --output <new> --work <new> --host-arch x86_64 --cc ... --cxx ... --linker ... --ar ... --readobj ...`.
Evidence is under the ignored local `C:\Users\cmjo\r1\` (`artifact2`, `cpp2-new-out`, `cpp2-old-out`), outside both repositories.

### Windows Unicode SDK installation and external C++ consumers (PAL-02, 2026-11-23)

The published signed Windows/ARM64 CLI Preview `v0.1.0-preview.20261118.windows-arm64.1`
(executable SHA-256 `132c8b5ae15f66ed9dd82fcb5a425160e4d682c008ab218353b7eed30f6d3db8`)
installs the PAL-06 Dev SDK from CRT `a149bfe126194e84942e8c24163a759085559b34`,
CI run `45142915867`. Its ARM64 release manifest SHA-256 is
`9040e946abf43a404c3f78ee980285cbc9619f39426b930dd47761a4e627f084`, content
`6fc5c4bc20a57edb6f8e345a24e509361c9c5983eb27c7fb1259e10516a5478c`.
With LLVM 22.1.8, `replay_cpp17_consumer_windows.py` passes 22/22 on native
Windows ARM64 in each of two roots: `u 한글 é` and `u 한글 😀`. The root contains
the CLI, input archive, private SDK store, project sources and generated
outputs. Both static and shared projects build cold, reuse the warm cache, and
run through the CLI with the same paths. The probe opens a path directly with
`std::fstream` and exercises the packaged curl and Mbed TLS interfaces.

The signed x64 CLI Preview `v0.1.0-preview.20261117.windows-x86_64.1`
(executable `feb9779109892cf73235307617398e8dfe70bdadcc86d3dff22ba04642c84df1`)
passes 22/22 in `ux2 한글 😀` under Windows x64 emulation on the ARM64 host.
The SDK is the x64 artifact of the same run, manifest
`32ff64edc91a8e0b1d31ea6982fe042f0e454ea87b4089a0bb4ba366e4f33471`, content
`9aed6f935f8d22c925fd91ed420fe6e978ff27c9c5c3feeecfe505d80936225f`. The first
x64 attempt installed the SDK but stopped at tool selection because its LLVM
executables were ARM64. A verified x64 LLVM 22.1.8 distribution satisfies the
existing tool architecture check. The failed and successful receipts are retained.

The published x64 host-tools Preview `v0.1.0-hosttools.20261119.windows-x86_64.1`
(manifest `cd6cb75e91b8f9202cda82876de9898e19fb4aeb01be981ebcfde9eabb7b7e00`)
also runs through the x64 Preview's `shell` command under emulation, with a
signed archive, empty inherited PATH, awk and GNU make, and a shell-created
`한글 é 😀.txt` checked by its exact host name and bytes. The producer's separate
ARM64 bundle replay passes 18/18 from an emoji and Hangul path. The ARM64
`windows_utf8_narrow_test` checks UTF-8 argument and environment bytes in the
spawned child. These runs preserve the existing Windows 10 1903 minimum and
the process-manifest requirement for hosts that load CRT DLLs.

Evidence is in CRT's ignored `out/pal-followup/` under `unicode-bmp`,
`unicode-supplementary`, `unicode-x64-emulated`, `unicode-x64-llvm`,
`host-replay supplementary 😀` and `x64-host-tools.stdout`. Native x64
end-to-end replay is still open. The CI SDK artifacts remain unpromoted.

## macOS/arm64 PAL follow-up SDK consumer replay (2026-11-23)

Synchronize CLI `6704aa8`, CRT `52881f0` and crt-vscode `119e894`. Native
host: macOS 27.2.1 (`26B131`), arm64, Xcode 27.2 (`27B52`), Apple Clang 21.
The Windows/arm64 work includes common stdio block transfers and the Windows
filesystem/stream boundary fixes. The Windows descriptor-table lock does not
run on this host. CRT owns the fresh core tests, performance comparison and
source-hidden SDK consumer evidence in
[producer acceptance](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#macosarm64-pal-follow-up-replay-2026-11-23).

### Exact consumer inputs

Use the unmodified macOS artifact of CRT `52881f086c44ae22ea257e3d22839ff3b71e1ce7`
from SDK integration run `45159161995`, label `v0.0.1-ci.45159161995`.
Release-manifest SHA-256:
`827aec91e4dea6ad357d0c5e6b573b800d10d45c8a2f548e180c59c8c02bb31d`;
installed SDK content:
`2ff2debd24be8a08fe6695af3b401e9e3afbd77abd4b2468f660462a4556534a`;
portable contract:
`5f99c145e15c3805df4310178ed80baa74289e42dbd43af72d6714f257675ed1`.
Producer and compile provenance are clean, and consumer compile options are
empty. Archive, sources and contract are independently verified by CRT's
`ci_sdk_release.py verify` before replay; these CI assets are unsigned and
unpromoted, not new public releases.

CRT's `tools/replay_cli_contract_macos.py` builds this CLI from SDK-only inputs
in a fresh external source export, with empty tool discovery, explicit Xcode
clang/clang++/ld/ar paths and Seatbelt denying the original CRT/CLI trees.
The selected SDK is copied to `SDK space 한글/dev`; no dirty-SDK opt-in is used.
The SDK-built CLI self-build is cold **21 executed / 0 reused**, warm
**0 executed / 21 reused**.

The complete contract replay passes: native **984**, archive **221**,
SDK-store **114**, port-recipe **147** and store-lock **9** checks. The five
input-gated port-build/store/oracle/command/project suites skip because their
artifact environment is absent; their zero exit codes are not counted as new
port passes. Bare help/version/doctor work with the source, SDK, provider and
build tools inaccessible. The final self-built CLI is 4,427,272 bytes,
SHA-256 `903a4704bd8314ceb015bd6bd945e54403df5a5fbc1df3cbb1a5486b5d99f5df`;
it imports only `/usr/lib/libSystem.B.dylib`, has no runtime RPATH and passes
the CRT binding/mixed-allocator audit. Both SDK inventories are unchanged.
Its actual source export digest is
`a9b6167e0a24d151fb456fa6c10f49718fd7f12f321d652f8f50a303c5dab747`;
the exported local provider digest is
`8305659900ace9c9fb8da4c704520f30b02aee68d73c30c247a99287d8a89dc4`
(distinct from the packaged portable contract).

### CLI-built path and Unicode consumers

A second, retained driver uses the existing `MacSandbox` adapter and a fresh
private HOME to install the same archive through `sdk install` with the exact
release-manifest pin. It creates projects under `projects space 한글 😀` and
uses CLI `build --sdk` without a configure step, compiler-policy reconstruction
or corrective consumer options. Nine CLI invocations (installation, then
new/cold build/warm build/run for each linkage) and the hidden-input/undeclared-
executable denial probe all pass. Network is denied during this replay.

The identified consumer fixture is CRT's
`libstdc++/tests/development_sdk_consumer.cc` at `52881f0`, SHA-256
`6a3343eadac350f28eaae295b0cf5765a0d2805a3c8ea1992c9756a963f26a4f`.
It is copied into the project as `sdk_fixture.inc`, not read from the hidden
producer tree by the compiler. A small generated entry point renames its HTTPS
`main` and calls `utilities(argv[0])`: this exercises its header-persona,
direct-path stream, U+1F600/U+20000 filesystem, JSON, SHA-2, xz and public PAL
checks without doing HTTPS in this CLI run. The independent producer SDK
consumer runs the full HTTPS/trust cases.

Both the runtime and SDK libraries are static in the static project and shared
in the shared project; declared libraries are curl, mbedtls, mbedx509,
mbedcrypto, z, cjson and lzma. Cold builds execute commands, warm builds execute
none, and both `crt-cli run` calls pass. Binding audits confirm the static app
imports only libSystem and owns its allocator; the shared app uses the selected
CRT and port dylibs without owning a second allocator. The CLI seed used here
is SHA-256 `111b2a725998336bc89571f12c21bc40af0e7eea2524e11c77e9d6402cac1a52`,
freshly built from the synchronized CLI sources with this SDK.

### Evidence and scope

CRT's ignored `out/pal-replay-macos-20261123/` retains `cli-contract/`,
`replay_cli_cpp.py`, `cli-cpp-consumer/{commands,result}.json`, per-call logs and
`cli-cpp-binding-audit.json`. The contract workspace is in its `inputs.json`;
the project/store workspace is `/private/var/folders/p3/z_1_279n4bq6kgrrs25d8bdc0000gn/T/crt-pal-cli-unicode-jnd1ffid`.
The reusable contract replay takes `--cli-source`, `--sdk-root`, `--output`
and explicit `--clang`, `--clangxx`, `--linker`, `--ar`; no bootstrap loop with
`--previous-cli` is requested in this pass. The original Windows-only P1/PAL
failure is not claimed reproduced on Mac. No CLI product, upstream source,
SDK payload, default/project pin or STATUS change, and no Extension Development
Host/clangd/debugger acceptance. Windows physical x64 and Linux PAL gates stay
with their recorded owners.

## Native Windows/x64 Unicode and provider replay (2026-11-23)

Physical Windows/x86_64 build 26100, LLVM 22.1.8, Windows SDK
`10.0.28000.0`, Python 3.11.9. Replay drivers are from CLI
`6704aa8b82f22590700ca85d73f526c79eea6fd9`; producer is CRT
`52881f086c44ae22ea257e3d22839ff3b71e1ce7`. This completes the physical
x64 follow-up of the PAL-02 ARM64/emulation record above. The retained
published CLI executable, `v0.1.0-preview.20261117.windows-x86_64.1`, matches
SHA-256 `feb9779109892cf73235307617398e8dfe70bdadcc86d3dff22ba04642c84df1`.
It is not rebuilt or republished in this replay.

The CI SDK is the newer post-descriptor/stdio x64 Dev artifact of
[CRT SDK Integration 45159161995](https://github.com/webos21/crt/actions/runs/45159161995),
label `v0.0.1-ci.45159161995`, release manifest
`b7eeda14c3b857564ebfc2042ed33fdd9fa0f9e23a6270ae8402c99b297f2be0`,
installed content
`408024fb52a6904c53c0082a093e8765cfe3968eca506b481f616c2c2293cab9`.
Original release assets pass producer verification before extraction.
[Producer acceptance](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#native-windowsx64-pal-replay-2026-11-23)
owns archive identities, source-hidden SDK execution, descriptor correctness
and stdio measurements. This CI SDK remains unsigned and unpromoted.

`replay_cpp17_consumer_windows.py` passes **22/22 in each of two fresh roots**,
`u 한글 é` and `u 한글 😀`. Each holds the CLI, archive, private HOME/store,
sources and outputs. Static/shared-runtime consumers build cold, execute no
commands on warm build, open `fstream(path)` directly, exercise filesystem,
curl and Mbed TLS, and run through the CLI. The existing shared-libcurl limit
is unchanged: SDK curl dependencies remain static in this C++ probe.
`replay_c_shared_windows.py` separately passes **36/36**: static, shared,
project DLL, exact installed `libc.dll` mapping, missing-DLL startup failure,
warm lock stability and early mixed-linkage refusal. Both drivers use cleared
environments, private HOME and explicit native x64 LLVM tools. They do not
claim restricted-token isolation; the separate producer test does.

The retained public x64 host-tools bundle
`v0.1.0-hosttools.20261119.windows-x86_64.1` has manifest SHA-256
`cd6cb75e91b8f9202cda82876de9898e19fb4aeb01be981ebcfde9eabb7b7e00`.
Producer `replay_host_tools_windows.py` passes **18/18** from
`host replay 한글 😀/space 한글 bundle`. The same public CLI's `shell`
command takes a Unicode script and working directory, validates that bundle
pin, builds a new job rootfs, runs awk (42) and GNU make, and creates
`한글 é 😀.txt`. Host Python confirms that exact name and `b'unicode-ok\n'`
contents. Inherited PATH is empty; the job receives the bundle's declared
tool path. The producer's native narrow-string and spawn tests additionally
pass exact child argument/environment checks. No changes to PAL-03's narrow
foreign-child hint, Windows 10 1903 minimum or foreign-host DLL manifest policy.

Reproduce with the existing driver, repeating `--work` under both Unicode
roots and passing native x64 paths for `--cc`, `--cxx`, `--linker`, `--ar`
and `--readobj`:

```text
python tools/replay_cpp17_consumer_windows.py --cli <published-x64-exe> --release-dir <ci-assets> --manifest-name release-manifest-dev-windows-x86_64.json --manifest-sha256 b7eeda14c3b857564ebfc2042ed33fdd9fa0f9e23a6270ae8402c99b297f2be0 --host-arch x86_64 --output <fresh-evidence> --work <fresh-unicode-work> --cc <clang.exe> --cxx <clang++.exe> --linker <ld.lld.exe> --ar <llvm-ar.exe> --readobj <llvm-readobj.exe>
```

For the C driver use the same artifact/tool arguments (without `--host-arch`),
plus explicit producer-owned `--c-test-source libc/tests/sdk_c_provider_windows_test.c`
and `--c-dso-source libc/tests/sdk_c_provider_dso.c` from the pinned CRT checkout.
Host-tools command: `python tools/replay_host_tools_windows.py --bundle <bundle> --output <fresh-unicode-output>`
from CRT; shell uses explicit `--host-tools`, `--host-tools-sha256`,
`--work-root`, `--script`, `--directory` and `--json`.

Ignored evidence is retained in CRT's `out/pal-native-x64-20261123/`
(`unicode-bmp`, `unicode-supplementary`, `c-shared`, their logs, and
`shell-unicode-result.json`); private jobs and `host-tools-replay.json` are
under `C:\Users\Lee\s16`. No product, schema, command, lock, default pin,
SDK promotion or editor/debugger acceptance changes. The ARM64 and older
macOS/Linux records retain their own tested combinations. The macOS
follow-up from CLI `76a0f1a` / CRT `cb3e0145` is merged above: it uses the
same producer source/run but different per-host SDK bytes and a freshly built
Mac CLI. Its earlier physical-x64 pending statement is superseded by this
section, without relabeling Mac execution as a Windows test.

## Public Full SDK 0.6.0 serial 2 on five native hosts (P2-03)

The [replay workflow](../../.github/workflows/replay-full-sdk.yml) acquired the
signed public serial 2 of each host from an empty store, verified the pins in
[`full-sdk-pins.json`](../../.github/ci/full-sdk-pins.json), kept Dev and Full
side by side, and configured, built, tested and ran the Dev, UI and Web
applications. All five hosts used one CLI candidate: commit
`1da44fd3c902779d9c728f3dd70c01d4f34d1632`, artifacts of
[CI 52470418407](https://github.com/webos21/crt-cli/actions/runs/52470418407).

| Host | Passing run |
| --- | --- |
| Linux x64, Linux arm64, Windows x64, Windows arm64 | [52481233856](https://github.com/webos21/crt-cli/actions/runs/52481233856) |
| macOS arm64 | [52478030391](https://github.com/webos21/crt-cli/actions/runs/52478030391) |

The macOS job of 52481233856 was cancelled because no hosted runner picked it
up. The two runs differ only by the added Linux x64 matrix row.

Both Windows hosts first failed `web-test` with exit 1 and no output
([52476369719](https://github.com/webos21/crt-cli/actions/runs/52476369719)). `web-env` showed that `SystemRoot` was not
forwarded: the harness copies `os.environ`, which upper-cases names on Windows,
and CRT `getenv` is case-sensitive. The harness now passes `SystemRoot` with
that spelling, after which both hosts passed. The CLI itself is unchanged, so a
parent that hands it `SYSTEMROOT` still gets the same failure (P2-04).

Not covered: these are hosted runners without a desktop session, so Web launch
is the `--smoke` path; interrupted install/build recovery was not repeated
(P2-02 covers it); no new CLI was packaged or published.

## Packaged executable Full SDK gate (P2-04)

A production release is staged and finalized only with evidence that the
executable extracted from its archive passed the Full SDK replay above.
`ci_release.py verify`, used before the draft and again on the public download,
runs it from an empty store against
[`full-sdk-pins.json`](../../.github/ci/full-sdk-pins.json) and records
`full_sdk` in `verify.json`. Staging refuses a receipt whose replay is missing,
failed, names another executable or pin set, or lacks the Dev, UI or Web
application. On Windows this path does not respell `SystemRoot`, so it also
exercises the CLI's own forwarding.

On 2026-12-30 commit `7f00a3febe7b3c0617c0cd9f63dfba8c38fca137` passed the
production `verify_only` rehearsal of `release.yml` on all five native hosts.
Each `verify` job passed the zlib 1.4 port replay and this gate with the
extracted 0.7.0 executable; no draft was created.

| Host | Run | Rehearsal archive SHA-256 |
| --- | --- | --- |
| Linux x64 | [52743254092](https://github.com/webos21/crt-cli/actions/runs/52743254092) | `1eca8a5859b4f0839a27618d8ede07bb40db41fbeaa3e9bebeb0d27afeae736f` |
| Linux arm64 | [52743258114](https://github.com/webos21/crt-cli/actions/runs/52743258114) | `d53f2c341ed52813a498143c0addab403685a61ab1139172aef8048ac534449a` |
| macOS arm64 | [52743262154](https://github.com/webos21/crt-cli/actions/runs/52743262154) | `828842dd6ce0fe2de123777de8e037fa0217a8f58cddfdb2f734a19a66cb2a24` |
| Windows x64 | [52743266316](https://github.com/webos21/crt-cli/actions/runs/52743266316) | `daa21b8a52fdebe296d0168bba0a5f2226ecd76c24b56964588b1a541335ff48` |
| Windows arm64 | [52743270560](https://github.com/webos21/crt-cli/actions/runs/52743270560) | `277b38244c7216d73c13183ce8c475ac4f371dc9c2463e6e6769e770f3e7cb9b` |

These are rehearsal archives. Staging builds its own, and its receipt is the
identity that gets signed.

Signed publication followed from staging runs of the same commit. All five
public downloads passed this gate in their finalize runs, on 2026-12-30.
[Public identities](../compatibility.md#cli-070-public-release-with-dev-and-full-sdk-060-p2-04-2026-12-30).
