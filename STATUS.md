# Project Status

Reviewed on **2026-12-11** against CLI `354dfe0` and CRT `b3580719`, using
the recorded Dev SDK 0.6.0 adoption and Windows cancellation evidence. This
is not a new native run. Earlier results retain their original artifact and host scope.
[TODO](TODO.md) · [HISTORY](HISTORY.md) · [Acceptance](docs/acceptance/sdk_install_acceptance.md).

## Released: Dev SDK 0.6.0, CLI and VS Code extension 0.5.0

- **Dev SDK `v0.6.0`** (CRT, producer `18efe628`) is public for all five host pairs since 2026-12-10 (host tags
  `v0.6.0+linux.x64`, `+linux.arm64`, `+macos.arm64`, `+windows.x64`, `+windows.arm64`): 30 verified payloads and
  30 publisher signatures.
  [CRT release record](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#dev-sdk-060-public-releases-r06-03-r06-04-2026-12-10).
- **CLI `0.5.0`** is a [regular GitHub release on five hosts](README.md#download-crt-cli-050), using tags `v0.5.0+<host>`.
  The archives were staged from `1c94fe3`,
  signed offline by the owner and published on 2026-12-02 by `finalize-release.yml`; the downloaded public files and
  their ten signatures verify. Every archive holds 30 files and one executable, reports `crt-cli 0.5.0`, and builds,
  tests, runs and warm-rebuilds the C and C++ projects with the pinned public SDK. The same published CLI passed
  those workflows with Dev SDK 0.6.0 on all five hosts. The Windows executables import only
  `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`.
  [Artifact ledger](docs/compatibility.md#cli-050-release-artifacts-with-the-public-dev-sdk-050-on-five-hosts-2026-12-02) ·
  [0.6.0 adoption](docs/compatibility.md#dev-sdk-060-adoption-exercised-combinations-d7-02-2026-12-10).
- **Public-archive replay is complete on all five hosts.** SDK-free
  execution used Bubblewrap on Linux, Seatbelt on macOS and a restricted
  token on Windows. The [Windows/arm64 replay](docs/acceptance/lifecycle_acceptance.md#windowsarm64-public-050-archive-replay-2026-12-02)
  passed 16/16 SDK-free checks and 40/42 missing-input diagnostics on the
  published binary, versus 42/42 diagnostics with current source.
  The published Linux and Windows binaries refuse relative paths such as
  `cc` or `os_sdk` in `.sdk.json` but do not say how to correct them. The
  source fix is not in 0.5.0.
  [Lifecycle evidence](docs/acceptance/lifecycle_acceptance.md).
- **VS Code extension `0.5.0`** (`crt-vscode-0.5.0.vsix`, 18,037 bytes, SHA-256 `5eeaeab4...1fea`) is published as the
  [regular GitHub release `v0.5.0`](https://github.com/webos21/crt-vscode/releases/tag/v0.5.0) with detached signatures for the file and for `SHA256SUMS`. The file is
  architecture-independent. It was installed and exercised with CLI and SDK 0.5.0 on macOS/arm64 (43 checks),
  Linux/x86_64 (40) and Windows/x64 (52); Linux/aarch64 and Windows/arm64 were not editor hosts of that replay. There is no Marketplace or Open VSX listing.
  [Identity and host rows](docs/compatibility.md#vsix-050-identity-and-the-verified-editor-hosts-2026-12-02).
- **Verified scope and limits** are in the [production release notes](.github/release/production-notes.md#verified-scope-and-limits):
  SDK setup covers the native `dev` profile at stage `02-cxx`; on Linux and macOS SIGINT, SIGTERM, SIGHUP and SIGQUIT are forwarded to the owned process group
  (the native tests exercise SIGINT, SIGTERM and SIGHUP). Windows cancellation is not verified for the published CLI;
  the source-built CLI has separate evidence below. Linux/aarch64 evidence is from Ubuntu 26.04
  (glibc 2.43), and Raspberry Pi and older glibc versions are not qualified; there is no platform code signing or notarization and no built-in default trust or download URL.

## Implemented and exercised scope

| Surface | Evidence boundary |
| --- | --- |
| Native CLI/project builder | CRT-native C++17, crt.json -> direct LLVM argv; C/C++ source-only new, first build/configure/build/test/run; external LLVM/OS SDKs required |
| Command JSON | Global `--json` emits one final `crt-cli.bootstrap-result` envelope, format 1. It covers `build`, `sdk list`, `port list` and the Editor API 1 commands `capabilities`, `project info` and `export compile-commands`. [Implemented contract](docs/reference/bootstrap_contract.md#commands-and-results) · [Editor API hosted acceptance](docs/acceptance/editor_api_acceptance.md#hosted-p0-acceptance-2026-11-25). |
| SDK install/receipts/selection | Immutable native Dev store, exact contracts, explicit repair/recovery and format-1 project pins; five-pair records retain their original baselines |
| First-build/HTTPS acquisition | Explicit pinned SDK source, CA/size/digest checks, installed-identity reuse and lock-preserving failure; Linux/macOS/Windows records are [per-host](docs/acceptance/sdk_install_acceptance.md) |
| Independent host tools | Pinned CRT shell/make/applets for port workflows; control/app paths need no host Python, shell or CMake; [host environment](docs/acceptance/host_environment_acceptance.md) owns loader/OS limits |
| D3 zlib source port | Hosted integration passes on all five hosts with a source-built CLI, signed Host Tools and Dev SDK 0.6.0. The published CLI 0.5.0 rejects the SDK's zlib 1.4 recipe before building; its zlib 1.3.1 workflow uses SDK 0.5.0. See the [adapter record](docs/compatibility.md#port-adapter-entry-for-zlib-14-dev-sdk-060-2026-12-10). |
| Windows CLI cancellation | A source-built CLI with the signed 0.6.0 SDK passed 36/36 checks per Windows architecture when a CRT parent sent `SIGTERM`, with no surviving job processes. Console Ctrl-C still terminates only the CLI and leaves its job running. No CLI release claims this support. See the [replay evidence](docs/compatibility.md#dev-sdk-060-adoption-exercised-combinations-d7-02-2026-12-10) and [SDK-04 follow-up](TODO.md#dev-sdk-060-adoption). |
| Restricted HTTPS redirects | `fetch` and `sdk acquire` require `github-release` or an explicit authority policy to follow redirects. All five integration rows pass 54/54 against pinned public SDK inputs. The published Windows/arm64 package also acquires its SDK over GitHub HTTPS. [Hosted integration](docs/acceptance/ci_acceptance.md#windowsarm64-hosted-integration-expansion-2026-11-20) · [Public package](docs/acceptance/preview_acceptance.md#windowsarm64-workflow-preview-release-2026-11-20). |
| CLI releases | Five signed `0.5.0` archives are public. Prior Previews are separate and still supply the CI bootstrap pins below. [Production evidence](docs/acceptance/ci_acceptance.md#publication-2026-12-02) · [Preview history](docs/acceptance/preview_acceptance.md). |
| Publisher signatures | The owner signs offline and attaches `<asset>.sig`; `sdk acquire`, `sdk install`, `sdk repair` and `fetch` verify it with the pinned key and report `signature_verified`, otherwise `not_verified`. CLI release drafts are staged by `release.yml` and published by `finalize-release.yml` only when both pinned-key signatures verify. Native refusal and acceptance replays (37 test-key and 10 real-key cases) are recorded on macOS/arm64, Windows/x64, Windows/arm64, Linux/x86_64 and, on 2026-11-19, Linux/arm64 ([record](docs/acceptance/ci_acceptance.md#linuxarm64-sdk-publisher-signature-replay-2026-11-19)). |

**Pinned CI inputs** from `.github/ci/pins.json`. Every row pins the CLI and SDK signatures and enables `sdk_source_publisher`.
All five SDK pins moved to the signed public Dev SDK `v0.6.0` on 2026-12-10.
The bootstrap CLI Preview and Host Tools pins are unchanged.

| Host | Bootstrap CLI Preview | Pinned Dev SDK |
| --- | --- | --- |
| Linux/x86_64 | `v0.1.0-preview.20261125.linux-x86_64.1` | `v0.6.0+linux.x64` |
| Linux/arm64 | `v0.1.0-preview.20261116.linux-arm64.1` | `v0.6.0+linux.arm64` |
| macOS/arm64 | `v0.1.0-preview.20261117.macos-arm64.1` | `v0.6.0+macos.arm64` |
| Windows/x64 | `v0.1.0-preview.20261117.windows-x86_64.1` | `v0.6.0+windows.x64` |
| Windows/arm64 | `v0.1.0-preview.20261120.windows-arm64.1` | `v0.6.0+windows.arm64` |

[Pin adoption (CI-01)](docs/acceptance/ci_acceptance.md#qualified-ci-pin-adoption-ci-01-2026-11-25) ·
[Dev SDK 0.6.0 pin promotion](docs/acceptance/ci_acceptance.md#dev-sdk-060-pin-promotion-2026-12-10).

The required `CI gate` covers six native jobs across five host pairs, with Ubuntu 24.04 and 26.04 on Linux/x86_64. Signed public
host-tools bundles feed pins, redirects and five port suites in the 15-job daily/manual integration workflow. The scheduled trigger is
confirmed; its late starts and macOS runner shortage are GitHub-side limits, recorded through 2026-11-24 (seven runs) in the
[scheduled-run record](docs/acceptance/ci_acceptance.md#scheduled-integration-history-and-the-macos-runner-failure-2026-11-24).
[Integration and CI evidence](docs/acceptance/ci_acceptance.md#windowsarm64-hosted-integration-expansion-2026-11-20).

The signed Windows/arm64 workflow Preview `v0.1.0-preview.20261120.windows-arm64.1` passes the native C/C++ public package replay
and D1 32/32 with the original deadlines; it is the Windows/arm64 CI bootstrap pin since CI-01.
[Publication and public replay](docs/acceptance/preview_acceptance.md#windowsarm64-workflow-preview-release-2026-11-20).

The [November 25 Linux/x86_64 CLI](docs/acceptance/preview_acceptance.md#linuxx86_64-sign-before-publishing-preview-2026-11-25)
was published only after both payload signatures verified. The
[hosted signing gate](docs/acceptance/ci_acceptance.md#hosted-sign-before-publishing-gate-2026-11-25)
also rejected a rehearsal and the unsigned real draft. A fresh public
download matched the receipt and verified both signatures. CI-01 then promoted that CLI and its SDK tuple, and the
production `0.5.0` SDK pins followed before the later 0.6.0 promotion.

The Windows/x64 private-DLL protocol passed a local 27-case replay with actual shared AWK, app-local DLLs, cwd/PATH collisions,
payload refusal and same-pin recovery. The public CI bundles use static host tools.
[Windows/x64 local qualification](docs/acceptance/host_environment_acceptance.md#windowsx64-private-dll-host-tools-replay-2026-11-20).

Windows/x64's earlier concurrent-install crash was fixed in the producer libunwind recipe and replayed with the fixed SDK.
A separate in-process descriptor-concurrency failure was fixed in CRT (the fix commit is an ancestor of the `v0.5.0` producer
`9164d0f`). The CLI's store directory lock was then replaced by an OS file lock with a multi-process regression and its legacy-directory takeover race closed; the Windows
port-store publication test uses independent CLI processes, and the hosted Windows/arm64 port integration and the first scheduled run after those fixes passed.
[Historical reproducer](docs/acceptance/ci_acceptance.md#windowsarm64-hosted-integration-expansion-2026-11-20) ·
[Producer fix and replay](https://github.com/webos21/crt/blob/88b172cf153a8b786fc98a8e17872ebce8b0efa2/docs/acceptance/release_qualification.md#windows-descriptor-ownership-and-stdio-block-transfers-2026-11-23) ·
[OS file lock](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L425-L443) ·
[Takeover race](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L421-L424) ·
[Integration at the lock fixes](docs/acceptance/sdk_install_acceptance.md#windowsarm64-pure-c-shared-sdk-replay-and-integration-at-44fbf24-2026-11-22).

## Limits and ordered follow-up

- **Editor API (P0), closed.** Compilation database export, `project info --json` and
  versioned capability discovery are implemented and were matched against the actual compiler argv on every host in the
  hosted acceptance. Streaming job events remain a separate opt-in D6 protocol under Planned.
  `crt-vscode` is the first editor consumer; its published `0.5.0` is exercised on three editor hosts (above).
  [Closing record](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L199-L212) ·
  [Adoption evidence](docs/compatibility.md#adoption-and-exercised-combinations).
- **First-user setup and producer handoff (P1), closed.** The pure C shared provider
  and Windows C++ compile-policy replays are closed on the recorded corrected
  candidates. Later native PAL replays cover direct path-taking streams and
  supplementary-plane Windows filenames. Earlier failing controls retain
  their SDK identities. Project Doctor and first-build diagnostics give clearer SDK, LLVM and OS SDK guidance.
  [Completed replays](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L375-L382) ·
  [Windows PAL combination](docs/compatibility.md#native-windowsx64-pal-consumer-combination-2026-11-23) ·
  [First-user workflow](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L185-L198).
- **Trust scope.** Publisher signatures cover individual files. Official
  default trust and URLs, key lifecycle and platform code signing are outside
  the completed [publication gate](docs/acceptance/ci_acceptance.md#hosted-sign-before-publishing-gate-2026-11-25).
  The owner's offline signing is the [recorded design](docs/design/crt_cli.md#release-signing-decision-2026-11-18).
- **CI Operations, closed.** CI pins move under the reviewed promotion policy
  ([CI-01](docs/acceptance/ci_acceptance.md#qualified-ci-pin-adoption-ci-01-2026-11-25)).
  Linux/arm64 CI and native signature replay cover Ubuntu 26.04 with glibc 2.43. A physical Raspberry Pi 3 B+
  (Debian 13.7, glibc 2.41) has native compatibility evidence
  ([CI-02](docs/acceptance/ci_acceptance.md#raspberry-pi-arm64-native-compatibility-ci-02-2026-11-25)) but is not a qualified release host, and older loader versions
  remain unqualified. A direct update of `main` with no required check by a principal outside the ruleset's bypass (the Actions app) was refused with
  HTTP 422 ([CI-04](docs/acceptance/ci_acceptance.md#non-bypass-required-check-rejection-ci-04-2026-11-25)); the repository administrator role keeps its bypass.
  [CI monitoring record](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L266-L287).
- **0.5.0 release queue, closed.** D6-03 and D7-02 are complete for the
  recorded release scope. The release does not add Windows cancellation or
  platform code signing; the published diagnostic wording limit is retained.
  [Closeout](HISTORY.md#close-the-standalone-cli-050-release-queue).
- **Planned expansion.** SDK installation and selection currently cover native
  `dev` at `02-cxx`. Broader profiles, Full SDK installation, SQLite/libpng
  dependency resolution, SDK updates, garbage collection and self-upgrade
  remain planned. Each project keeps its own exact `crt.lock` pins. The
  repository lock is `unresolved` so its source builds on multiple hosts.
  [Planned work](TODO.md#planned).

[Compatibility](docs/compatibility.md) and the owning acceptance records
preserve exact inputs and native evidence.
