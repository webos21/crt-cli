# Project Status

Reviewed on **2026-12-14** against CLI `addba79`, CRT `638eacb7` and
`crt-vscode` `8ccdf36`. CLI 0.7.0, Full SDK support and the installed editor
replays were reviewed on **2026-12-31** against CLI `9bac4ad`, CRT `526acbf4`
and `crt-vscode` `9620198`. The Windows application environment follow-up was
reviewed on **2027-01-02** at CLI `1faadd9` and CRT `317d49bc`. This snapshot
summarizes recorded evidence for the listed artifacts and hosts.
[TODO](TODO.md) · [HISTORY](HISTORY.md) · [Acceptance](docs/acceptance/sdk_install_acceptance.md).

## Released: CLI 0.7.0 with Dev and Full SDK 0.6.0

- **CLI `0.7.0`.** Five signed archives were published on 2026-12-30 from
  `7f00a3fe`. Each public download passed signature verification, the Dev C/C++
  workflows, the zlib 1.4 port replay and Dev, UI and Web applications with the
  signed Full SDK 0.6.0 serial 2.
  [Downloads](README.md#download-crt-cli-070) ·
  [Release record](docs/compatibility.md#cli-070-public-release-with-dev-and-full-sdk-060-p2-04-2026-12-30).
- **VS Code extension `0.5.0` with Full.** The same signed VSIX passed UI/Web
  and Run cancellation with CLI 0.7.0 on Linux/x86_64 (Wayland), macOS/arm64
  and Windows/x64. No new VSIX was needed.
  [Editor record](docs/compatibility.md#installed-vsix-050-with-cli-070-and-full-sdk-060-linux-x64-2026-12-31).
- **Release limits.** New projects stay `dev`; Full is opt-in. External LLVM and
  any vendor OS SDK are required, and on Linux the Full applications use the
  host's Wayland, Vulkan, VA-API and DRM libraries. Release verification runs on
  hosted machines without a desktop session, so Web launch is the `--smoke`
  path. The Windows/x64 installed editor Web replay used a short temporary
  path; the published CLI 0.7.0 does not inherit `TEMP`/`TMP` for application
  processes.
  With `.crt/local.json` present and `crt.lock` returned to `unresolved`,
  Build reports only `unsupported/unresolved project lock` and gives no recovery
  step. Trust scope is the same as for 0.6.0.
- **Post-release fix (D5-04).** `app-run` now forwards `TEMP` and `TMP` on
  Windows for Run and Test. A Windows x64 source replay passed with a short
  configured temp directory and long user profile. This is not a new CLI
  release or an ARM64 public replay.
  [Evidence](docs/history/HISTORY-2026-12.md#windows-application-temporary-directory).

## Released: Dev SDK and CLI 0.6.0, VS Code extension 0.5.0

- **Dev SDK `0.6.0`.** CRT published signed archives for five hosts from
  `18efe628`. The verified Windows replacement releases `+windows.x64.2` and
  `+windows.arm64.2` come from `3d051f66` and supply the console Ctrl-C fix.
  [SDK downloads](README.md#download-crt-cli-060) ·
  [CRT release records](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#dev-sdk-060-public-releases-r06-03-r06-04-2026-12-10).
- **CLI `0.6.0`.** All five signed archives were published on 2026-12-13 from
  `09dc4bc0`. The public replays checked the downloaded signatures and built,
  tested and ran native C/C++ projects, verified warm reuse and exercised zlib
  1.4 with the selected SDK and signed Host Tools. Windows/arm64 first failed
  on the zlib rebuild after cancellation and passed 42/42 on a second replay of
  the same public bytes. [Release and replay evidence](docs/acceptance/ci_acceptance.md#cli-060-signed-publication-and-public-replay-cli06-05-2026-12-13).
- **VS Code extension `0.5.0`.** The signed public VSIX passed installed C/C++
  workflows and application Run cancellation with CLI and Dev SDK 0.6.0 on
  Linux/x86_64, macOS/arm64 and Windows/x64. The published VSIX is available
  from GitHub Releases. [VSIX release](https://github.com/webos21/crt-vscode/releases/tag/v0.5.0) ·
  [Verified editor hosts](https://github.com/webos21/crt-vscode/blob/main/STATUS.md#verified-editor-hosts-dev-sdk).
- **Release limits.** The SDK covers native `dev` at `02-cxx` and requires
  external LLVM and any vendor OS SDK. macOS requires 15.0 or later. Published
  Linux/aarch64 qualification covers Ubuntu 26.04 with glibc 2.43. Verification
  uses per-file publisher signatures and caller-pinned trust. Platform code
  signing, notarization and built-in default trust remain outside this scope.
  [Release notes](https://github.com/webos21/crt-cli/blob/1da44fd3c902779d9c728f3dd70c01d4f34d1632/.github/release/production-notes.md#verified-scope-and-limits).

The earlier CLI 0.5.0 public-archive isolation and diagnostics replays retain
their original inputs and limits. [0.5.0 artifact ledger](docs/compatibility.md#cli-050-release-artifacts-with-the-public-dev-sdk-050-on-five-hosts-2026-12-02) ·
[Lifecycle evidence](docs/acceptance/lifecycle_acceptance.md).

## Implemented and exercised scope

| Surface | Evidence boundary |
| --- | --- |
| Native CLI/project builder | CRT-native C++17, crt.json -> direct LLVM argv; C/C++ source-only new, first build/configure/build/test/run; external LLVM/OS SDKs required |
| Command JSON | Global `--json` emits one final `crt-cli.bootstrap-result` envelope, format 1. It covers `build`, `sdk list`, `port list` and the Editor API 1 commands `capabilities`, `project info` and `export compile-commands`. [Implemented contract](docs/reference/bootstrap_contract.md#commands-and-results) · [Editor API hosted acceptance](docs/acceptance/editor_api_acceptance.md#hosted-p0-acceptance-2026-11-25). |
| SDK install/receipts/selection | Immutable native Dev and Full store, exact contracts, explicit repair/recovery and format-1 project pins; five-pair records retain their original baselines |
| First-build/HTTPS acquisition | Explicit pinned SDK source, CA/size/digest checks, installed-identity reuse and lock-preserving failure; Linux/macOS/Windows records are [per-host](docs/acceptance/sdk_install_acceptance.md) |
| Independent host tools | Pinned CRT shell/make/applets for port workflows; control/app paths need no host Python, shell or CMake; [host environment](docs/acceptance/host_environment_acceptance.md) owns loader/OS limits |
| D3 zlib source port | Published CLI 0.6.0 passed zlib 1.4 static/shared builds and independent consumers with signed Dev SDK and Host Tools on all five hosts. Windows/arm64 has an intermittent rerun hang after cancellation. [Public replay](docs/compatibility.md#cli-060-release-artifacts-with-the-public-dev-sdk-060-on-five-hosts-2026-12-13). |
| Windows CLI cancellation | CLI 0.6.0 with the `.2` SDKs cancels running owned jobs on console Ctrl-C on x64 and arm64. Public replay verified process cleanup, and signal delivery between child jobs is fixed, and the intermittent Windows/arm64 zlib rerun hang is a Planned watch item. [SDK-04 closeout](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L138-L148) · [Watch item](TODO.md#windowsarm64-zlib-rerun-hang-watch). |
| Restricted HTTPS redirects | `fetch` and `sdk acquire` require `github-release` or an explicit authority policy to follow redirects. All five frozen 0.6.0 integration rows passed 54/54 against pinned public SDK inputs. [Hosted integration](docs/acceptance/ci_acceptance.md#cli-060-frozen-candidate-and-production-rehearsals-cli06-04-2026-12-13). |
| Publisher signatures | The owner signs offline and attaches `<asset>.sig`; `sdk acquire`, `sdk install`, `sdk repair` and `fetch` verify it with the pinned key and report `signature_verified`, otherwise `not_verified`. CLI release drafts are staged by `release.yml` and published by `finalize-release.yml` only when both pinned-key signatures verify. Native refusal and acceptance replays (37 test-key and 10 real-key cases) are recorded on macOS/arm64, Windows/x64, Windows/arm64, Linux/x86_64 and, on 2026-11-19, Linux/arm64 ([record](docs/acceptance/ci_acceptance.md#linuxarm64-sdk-publisher-signature-replay-2026-11-19)). |

### Pinned CI inputs

[`pins.json`](.github/ci/pins.json) pins the public CLI and SDK archive signatures
and enables `sdk_source_publisher` on all five hosts.

| Host | Bootstrap CLI | Pinned Dev SDK |
| --- | --- | --- |
| Linux/x86_64 | `v0.6.0+linux.x64` | `v0.6.0+linux.x64` |
| Linux/arm64 | `v0.6.0+linux.arm64` | `v0.6.0+linux.arm64` |
| macOS/arm64 | `v0.6.0+macos.arm64` | `v0.6.0+macos.arm64` |
| Windows/x64 | `v0.6.0+windows.x64` | `v0.6.0+windows.x64.2` |
| Windows/arm64 | `v0.6.0+windows.arm64` | `v0.6.0+windows.arm64.2` |

[CLI bootstrap pin promotion](https://github.com/webos21/crt-cli/pull/94) ·
[Dev SDK 0.6.0 pin promotion](docs/acceptance/ci_acceptance.md#dev-sdk-060-pin-promotion-2026-12-10) ·
[Windows SDK replacements](docs/acceptance/ci_acceptance.md#signed-windows-dev-sdk-replacements-for-console-ctrl-c-cli06-02-2026-12-12).

The required `CI gate` covers six native jobs across five host pairs, with Ubuntu 24.04 and 26.04 on Linux/x86_64. Signed public
Host Tools `v0.6.0-hosttools.20261211` supply the five port suites in the
15-job daily/manual Integration workflow. A scheduled run passed after the
0.6.0 pin promotion. Earlier runner availability and start delays remain in
the [scheduled-run record](docs/acceptance/ci_acceptance.md#scheduled-integration-history-and-the-macos-runner-failure-2026-11-24).
[Scheduled Integration](https://github.com/webos21/crt-cli/actions/runs/49143917878) ·
[Host Tools pin adoption](docs/acceptance/ci_acceptance.md#host-tools-060-pin-adoption-2026-12-11).

The signed Windows/arm64 workflow Preview `v0.1.0-preview.20261120.windows-arm64.1` passes the native C/C++ public package replay
and D1 32/32 with the original deadlines. CI-01 selected it as the bootstrap
before the move to CLI 0.6.0.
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
- **0.6.0 release queue, closed.** Publication, consumer pin promotion, SDK-04
  and installed VSIX replays are complete for their recorded scope. The Windows/arm64
  zlib rerun hang is a Planned watch item; signal handling between Windows child jobs is fixed.
  [Closeout](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L123-L137) ·
  [Watch item](TODO.md#windowsarm64-zlib-rerun-hang-watch).
- **Full SDK adoption and CLI 0.7.0 (P2), closed.** The signed release and its
  installed editor handoff are complete for the recorded hosts. This did not
  change the CLI bootstrap pins or expand general packaging or editor scope.
  [Closeout](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L33-L39).
- **Planned expansion.** SDK installation and selection cover the native `dev`
  (`02-cxx`) and `full` (`06-web`) profiles. Broader profiles, SQLite/libpng
  dependency resolution, SDK updates, garbage collection and self-upgrade
  remain planned. Each project keeps its own exact `crt.lock` pins. The
  repository lock is `unresolved` so its source builds on multiple hosts.
  [Planned work](TODO.md#planned).

[Compatibility](docs/compatibility.md) and the owning acceptance records
preserve exact inputs and native evidence.
