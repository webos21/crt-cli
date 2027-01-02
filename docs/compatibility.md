# Contract Compatibility and Adoption

This document owns the cross-repository contract adoption record, not SDK ABI
policy or a duplicate test log. Producer evidence belongs to CRT acceptance;
CLI behavior to [bootstrap acceptance](acceptance/bootstrap_acceptance.md);
Studio GUI/editor/integration evidence to Studio acceptance. Architecture and
work order remain in [the CLI design](design/crt_cli.md) and [TODO](../TODO.md).

The producer publication request [crt#9 is completed](https://github.com/webos21/crt/issues/9#issuecomment-6998966548);
the [request/handoff record](crt_host_tools_publication_request.md#macoswindows-follow-up-answered-2026-11-19) separates this available
prerequisite from consumer adoption. The per-host records below retain their exact scope: closing the request neither promotes integration
pins nor closes hosted jobs, Windows/arm64 D1 (31/32), or private-DLL qualification. No format or runtime contract changes here.

## Full SDK candidate installation on macOS (P2-01)

A local CLI candidate based on `77fa13bc` installs and selects the unpublished
CRT SDK-02.4c Full candidate while retaining the public Dev 0.6.0 path.
[Exact artifacts and macOS replay](acceptance/sdk_install_acceptance.md#full-sdk-installation-and-selection-macosarm64-p2-01).
The P2-02 CLI passed [macOS upper-runtime application and WebView replay](acceptance/sdk_install_acceptance.md#component-and-web-runtime-replay)
on the same SDK bytes, with the Dev 0.6.0 control unchanged.
[Linux and Windows x64/arm64 candidate replay](acceptance/sdk_install_acceptance.md#full-sdk-native-application-and-recovery-replay-p2-02-closeout)
also passed native application and forced recovery checks. These are
unpublished candidate combinations. P2-03 will pin and qualify exact signed
release assets separately.

## Public Full SDK serial 2 with the Linux x64 CLI candidate (P2-03)

The [Linux x64 replay](acceptance/sdk_install_acceptance.md#public-full-sdk-060-serial-2-on-linux-x64-p2-03)
qualified signed HTTPS installation, same-version Dev/Full selection and
project lock reuse for the reviewed CLI candidate and the serial-2 SDK.
The [Wayland follow-up](acceptance/sdk_install_acceptance.md#linux-wayland-app-run-follow-up)
qualified visible UI and Web launch through Editor API 1 on the source-built
CLI with the same SDK and signed VSIX 0.5.0. P2-04 owns Full-capable CLI
publication.

## CLI 0.6.0 release artifacts with the public Dev SDK 0.6.0 on five hosts (2026-12-13)

CLI source `09dc4bc0ac8b0c635758aad5505108cfefc95473`; SDK producer CRT `18efe628a15da038da3ed28c91944693001b223f` for the
Linux and macOS releases, and the signed replacement releases `+windows.x64.2` / `+windows.arm64.2` for Windows. All
archives are public and signed (publisher SPKI `59218576956e493476bc36f7385d8e01a03ff9b92946a531b013ad3937d43fa2`).
The digests below are of the **re-downloaded public files** run by the public replay. The source and staged-package
records are [frozen candidate and rehearsals](acceptance/ci_acceptance.md#cli-060-frozen-candidate-and-production-rehearsals-cli06-04-2026-12-13)
and [publication and public replay](acceptance/ci_acceptance.md#cli-060-signed-publication-and-public-replay-cli06-05-2026-12-13).

| Host | Tag | Archive SHA-256 (bytes) | Executable SHA-256 | SDK release | SDK manifest / content SHA-256 | Public replay |
| --- | --- | --- | --- | --- | --- | --- |
| Linux/x86_64 | `v0.6.0+linux.x64` | `3a68f8580a727d45ce3e51dcf24aa4f90b0935ac5e69be2df9de9a1f3eec4002` (5,556,276) | `1125a89f27830582bf24f6e7c66112eee7b6686cf97e295223aca7f721e8c164` | [`v0.6.0+linux.x64`](https://github.com/webos21/crt/releases/tag/v0.6.0%2Blinux.x64) | `f3f314fbbccacb8cc0d43d163c776bbe07ed7bb8e56bd98bad747d852c97cab0` / `7c6ee50d6d2ea9005830d4a45a1311ed6230ee2e46b93f893479e40088ab3ad3` | [49097087572](https://github.com/webos21/crt-cli/actions/runs/49097087572) pass |
| Linux/aarch64 | `v0.6.0+linux.arm64` | `a7a75effff23690c91b772ee41e508a68aeac279777332006578300a18560225` (5,350,280) | `c291224b5dae531b21a7682ed24e5143fe544e580f8e791d7778d722ce282477` | [`v0.6.0+linux.arm64`](https://github.com/webos21/crt/releases/tag/v0.6.0%2Blinux.arm64) | `c95766dafa4ecb45b71a45c449c22fb28bf3a7f3dc0d934aaebfc855cabf483d` / `eaa0f9a61d8fe542aac80f8b42cf660d47631c74b930b067b5e5b422272498a0` | [49097366850](https://github.com/webos21/crt-cli/actions/runs/49097366850) pass |
| macOS/arm64 | `v0.6.0+macos.arm64` | `9988130aa7dd3c00bd23b88b377c74cefa0d9894dc7822193b740de566bb40b6` (1,306,900) | `1ab879a5a180bf82be3e3128d6f5d46a0a2dd56b62934cafd7d92ce36fdc4f33` | [`v0.6.0+macos.arm64`](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bmacos.arm64) | `ceee657d83e2fe8ea1ce1dea0b0aa5c80d3ce69d7a45c04f92b8e6be0720268a` / `0a60afc9e65b0ab7e1d953ebfb247b7e4eccf435ea23b6f1b5eeaea89dd7ff32` | [49097579879](https://github.com/webos21/crt-cli/actions/runs/49097579879) pass |
| Windows/x64 | `v0.6.0+windows.x64` | `92ba4502c88d0968b818d1214fa108df4ec1056919259c1428d17b9ff336cfcd` (5,766,560) | `9545ea4350bbca7a026aaf6b378f506a243dac88d57c2ff64f76aa318680c2a8` | [`v0.6.0+windows.x64.2`](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bwindows.x64.2) | `4b5d33b217795f0a4f9aa8e806680d3247242dabb4b2b82b1677e0b4549c8988` / `0f6e1a9c8fc4ebd256aaa2db30fe3840b4acb32e404bc265dbb2a80215035bf0` | [49098030323](https://github.com/webos21/crt-cli/actions/runs/49098030323) pass, 42/42 |
| Windows/arm64 | `v0.6.0+windows.arm64` | `6e8162b5c0be40c5b2f12ff10023658bb1db6b0c0b9e471c704568ebe2778976` (5,531,924) | `cff48439d282bf23f8e4ab148a57c8eaecf71ed98ea35399e6a4bcaf3c143221` | [`v0.6.0+windows.arm64.2`](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bwindows.arm64.2) | `2830e2caef8741519324e9ebd6e4200cb749797c77ee23c0f0713efe09a6c854` / `777b0f1cbfb8f8a7fff2ae028c3b8d89b9669ddbbf7722c7a9ee51f3161aa352` | [49098938774](https://github.com/webos21/crt-cli/actions/runs/49098938774) **fail 38/41**; [49101385855](https://github.com/webos21/crt-cli/actions/runs/49101385855) pass 42/42 |

The port cases build zlib 1.4 (source `02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584`, recipe
`0de5e398c7f23f66126c382ea5a9db65416437a58260c10dc40b785977983e44`) with the Host Tools `v0.6.0-hosttools.20261211`
pinned in [`integration-pins.json`](../.github/ci/integration-pins.json). Linux used LLVM 21 and Windows LLVM 22.1.8;
the run logs record the exact tool versions.

**Known limitation, Windows/arm64.** The `port build zlib` rerun after a canceled build once hung for 900 s with only
`mksh.exe` processes left under the CLI, first on a candidate and again on the public executable. A second replay of the
same bytes passed. The cause is unknown. The owner chose on 2026-12-13 to promote this host with the limitation stated.

### macOS arm64 installed VSIX 0.5.0 with CLI 0.6.0 (2026-12-13)

| Boundary | Exercised identity |
| --- | --- |
| VSIX | The published `webos21.crt-vscode` 0.5.0 file, SHA-256 `5eeaeab448fd305e1d4279a392726635dd4bafaac14055c6737017e91c971fea` |
| CLI | Public `v0.6.0+macos.arm64`, executable SHA-256 `1ab879a5a180bf82be3e3128d6f5d46a0a2dd56b62934cafd7d92ce36fdc4f33`, Editor API 1 |
| SDK | Public `v0.6.0+macos.arm64`, content SHA-256 `0a60afc9e65b0ab7e1d953ebfb247b7e4eccf435ea23b6f1b5eeaea89dd7ff32` |
| Editor and tools | macOS 27.2.1 arm64, VS Code 1.150.0, LLVM clangd extension 0.6.0, Apple clangd 21.0.0 with Xcode 27.2 |

43 of 43 checks passed in an isolated profile: Restricted Mode, explicit CLI path, no acquisition on open, build
consent, C and C++ Build/Test/Run/Doctor, warm reuse with preserved locks, the compilation database and clangd
completion, definitions and diagnostics. The driver installed the signed SDK explicitly; the editor did not acquire it.
A first attempt stopped on two harness preparation errors (a mistyped SDK content prefix and a missing C++ replay
source) and was rerun from a fresh profile; its logs are kept in `out/acceptance-060-vsix-macos-20261213/`.

**macOS Run cancellation follow-up (2026-12-14).** Reinstalled the same signed VSIX and pointed it directly at the public
CLI executable, with the same signed SDK in a fresh private store. All six cases passed: two rounds of integrated Bash
terminal Ctrl-C (130), CRT Run task terminal Ctrl-C (130), and Stop Task (ended task, no numeric exit code). The CLI, app
and forked child were alive before each action and gone afterward; an unrelated control survived, the lock was unchanged,
and the next Run exited 0. [Editor evidence](https://github.com/webos21/crt-vscode/blob/1c5ddaa163d90dff8388cce0d04e255e070b5929/HISTORY.md#L273-L305).
This does not qualify cancellation of build, test or port commands in the editor.

Linux/x86_64 also passed the [installed workflow and Run cancellation](https://github.com/webos21/crt-vscode/blob/1c5ddaa163d90dff8388cce0d04e255e070b5929/HISTORY.md#L308-L352).

### Windows/x64 installed VSIX 0.5.0 with CLI 0.6.0 (2026-12-14)

| Boundary | Exercised identity |
| --- | --- |
| VSIX | Signed public `webos21.crt-vscode` 0.5.0, tag commit `6531d298744cdebb67cffcf7a593b23e4b89bb6a`, SHA-256 `5eeaeab448fd305e1d4279a392726635dd4bafaac14055c6737017e91c971fea` |
| CLI | Signed public `v0.6.0+windows.x64`, producer `09dc4bc0ac8b0c635758aad5505108cfefc95473`, executable SHA-256 `9545ea4350bbca7a026aaf6b378f506a243dac88d57c2ff64f76aa318680c2a8`, Editor API 1 |
| SDK | Signed public `v0.6.0+windows.x64.2`, producer `3d051f66e499b5d87d2c493d10a5165353a767c0`, content SHA-256 `0f6e1a9c8fc4ebd256aaa2db30fe3840b4acb32e404bc265dbb2a80215035bf0`, contract SHA-256 `ea6d978c6f9496d17fcda746a1729caf372879399c5befa3b88fb794ae6565ac` |
| Editor and tools | Windows 11 24H2 x64 build `26100.9711`, VS Code 1.149.0 for Restricted Mode and the C workflow, 1.150.0 (`c1c08d4bc39acf595a956a93846b9cd257d466af`) for C++ and cancellation, LLVM and clangd 22.1.8, LLVM clangd extension 0.6.0, Windows SDK `10.0.28000.0/um/x64` |

The installed VSIX payload matched the signed archive and used the exact public executable as `crt.cliPath`.
Restricted Mode, trust and canceled Build left the SDK store empty. After explicit signed SDK installation,
both C and C++ passed Build, Doctor, Test and Run. An unchanged C Test and a second C++ Build reused their
build steps without changing the locks. Project Info reported the selected SDK, four exported compiler
argument arrays per language matched the executed task arguments, and clangd resolved the SDK's `<stdio.h>`.

In VS Code 1.150.0, the driver sent `U+0003` through `workbench.action.terminal.sendSequence` in the
ordinary integrated terminal and the extension's CRT Run task terminal. Both rounds per terminal ended with
CLI and editor exit `130`. Both Stop Task rounds removed the active task, with Windows process exit `1`
and no numeric code in the editor event. In all six cases, the CLI and three nested application processes
were alive before cancellation and gone after it, an unrelated process survived, and a new CRT Run exited
`0` with the same lock. This exercises application Run and the terminal's control-character path. Physical
keyboard input and shortcut mapping are outside the Windows editor evidence.
[Editor evidence and receipt index](https://github.com/webos21/crt-vscode/blob/90189a41aba76ccda17f18130511c72ca635e68f/HISTORY.md#replay-the-installed-vsix-050-with-cli-and-dev-sdk-060-on-windows-x64).

The installed editor combination with CLI and Dev SDK 0.6.0 is verified on
[Linux/x86_64](https://github.com/webos21/crt-vscode/blob/748e4e2/HISTORY.md#replay-the-public-vsix-050-with-cli-and-dev-sdk-060-on-linux-x64),
[macOS/arm64](#macos-arm64-installed-vsix-050-with-cli-060-2026-12-13), and Windows/x64. The CLI bootstrap
and CRT SDK smoke pins were promoted separately. [CLI pin promotion](https://github.com/webos21/crt-cli/pull/94) ·
[CRT pin promotion](https://github.com/webos21/crt/pull/74).

## Dev SDK 0.6.0 adoption: exercised combinations (D7-02, 2026-12-10)

The five host pins moved to the signed public Dev SDK `v0.6.0+<os>.<architecture>` releases (producer CRT
`18efe628a15da038da3ed28c91944693001b223f`) and the integration zlib source to 1.4
([crt-cli#72](https://github.com/webos21/crt-cli/pull/72)). Bootstrap Preview, Host Tools and publisher pins are unchanged.
[CI acceptance](acceptance/ci_acceptance.md#dev-sdk-060-pin-promotion-2026-12-10) owns the runs and counts.

Two CLI inputs are recorded separately. **Source CLI**: the repository's sources built natively by hosted CI and Integration.
**Published 0.5.0**: the signed release archives of the [five-host 0.5.0 table](#cli-050-release-artifacts-with-the-public-dev-sdk-050-on-five-hosts-2026-12-02),
unchanged. Host Tools take part only in the port suites.

| Host | SDK content SHA-256 | Host Tools, manifest SHA-256 | Source CLI C/C++ | Source CLI port cases | Published 0.5.0 C/C++ |
| --- | --- | --- | --- | --- | --- |
| Linux/x86_64 | `7c6ee50d6d2ea9005830d4a45a1311ed6230ee2e46b93f893479e40088ab3ad3` | `20261116.linux-x86_64.1`, `9bd3ddf1…192a` | Pass | 25/25 | Pass (local) |
| Linux/aarch64 | `eaa0f9a61d8fe542aac80f8b42cf660d47631c74b930b067b5e5b422272498a0` | `20261116.linux-aarch64.1`, `2ea7bff5…b3c2` | Pass | 25/25 | Pass (local, [replay](acceptance/lifecycle_acceptance.md#linuxaarch64-dev-sdk-060-replay-2026-12-10)) |
| macOS/arm64 | `0a60afc9e65b0ab7e1d953ebfb247b7e4eccf435ea23b6f1b5eeaea89dd7ff32` | `20261119.macos-aarch64.1`, `27fac5ef…07b8` | Pass | 26/26 | Pass (local, [replay](acceptance/lifecycle_acceptance.md#macosarm64-dev-sdk-060-replay-2026-12-10)) |
| Windows/x64 | `51dcee3de97b73ecb314d3ff0b15baee7599de7dc005ce84adce60fc27da4461` | `20261119.windows-x86_64.1`, `cd6cb75e…7e00` | Pass | 30/30 | Pass (local, [replay](acceptance/lifecycle_acceptance.md#windowsx64-dev-sdk-060-replay-2026-12-10)) |
| Windows/arm64 | `6edf33f78239f4333a4a3c93a9737e8898421a936cb2eb142d2ad68addb5becf` | `20261119.windows-aarch64.1`, `6f7225ac…b6f1` | Pass | 30/30 | Pass (local, [replay](acceptance/lifecycle_acceptance.md#windowsarm64-dev-sdk-060-replay-2026-12-11)) |

The Linux/x86_64 published-binary replay ran `ci_release.py verify` with the pins of #72 on Ubuntu 26.04 and LLVM 21.1.8:
archive `ebcc180b9eee9bcbf48734574df1995d2a4fdcc27754a37187c63d5ba4ccbf9f`, SDK acquired with
`publisher_authentication: signature_verified`, C and C++ projects build cold with 3 executed commands, test, run and rebuild
warm with 0 executed and 3 reused. The archive is the previously signature-verified public download; this command checks it
against its `SHA256SUMS` file.

**Windows cancellation (Windows/x64, local, 2026-12-10).** A CLI built from `c9f0db4` against SDK 0.6.0 passes 36/36 cancellation cases when a CRT
parent sends `SIGTERM` ([record](acceptance/lifecycle_acceptance.md#windowsx64-dev-sdk-060-replay-2026-12-10)). **Console Ctrl-C is not supported:** it ends the CLI and leaves the job's
processes running. Host Tools `20261119` shells take no signal and end only by the group `SIGKILL`. Windows/arm64 (a CLI built from `4be50c0`, 2026-12-11) passes the same 36/36 with the same console Ctrl-C
limit ([record](acceptance/lifecycle_acceptance.md#windowsarm64-dev-sdk-060-replay-2026-12-11)). No release advertises Windows cancellation.

**Unsupported:** published CLI 0.5.0 with SDK 0.6.0 refuses `port build zlib` (observed on Linux/x86_64, Windows/x64 and Windows/arm64; the refusal comes
from the CLI's reviewed adapter table, see below). Port builds with SDK 0.6.0 need a CLI built from `main`.

## Host Tools 0.6.0 adoption (2026-12-11)

The integration pins moved to the signed Host Tools `v0.6.0-hosttools.20261211` releases
([crt-cli#76](https://github.com/webos21/crt-cli/pull/76)); the table above records the Dev SDK adoption with the earlier
`20261116` and `20261119` bundles and stays as that record. Source `b7953f4` with Dev SDK 0.6.0 and these manifests passes
all five native port suites on each host:

| Host | Host Tools, manifest SHA-256 |
| --- | --- |
| Linux/x86_64 | `20261211.linux-x86_64.1`, `4c12ac05…ac2d` |
| Linux/aarch64 | `20261211.linux-aarch64.1`, `9abf6541…71c2` |
| macOS/arm64 | `20261211.macos-aarch64.1`, `58227bce…b8fa` |
| Windows/x64 | `20261211.windows-x86_64.1`, `b67e874f…f67a` |
| Windows/arm64 | `20261211.windows-aarch64.1`, `3ea657ef…edd3` |

On Windows x64 and arm64 these shells take `SIGTERM` from a CRT parent and run their `trap` handlers, unlike `20261119`.
Console Ctrl-C is still not supported. [Runs and timings](acceptance/ci_acceptance.md#host-tools-060-pin-adoption-2026-12-11).
Published CLI 0.5.0 is not replayed with these bundles.

## Port adapter entry for zlib 1.4 (Dev SDK 0.6.0, 2026-12-10)

Dev SDK `v0.6.0` (CRT `18efe628`) moved its `porting/recipes/zlib.json` to zlib 1.4 (SHA-256
`0de5e398c7f23f66126c382ea5a9db65416437a58260c10dc40b785977983e44`, source `zlib-1.4.tar.gz`
`02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584`). The build rules, tests and layouts equal the accepted
1.3.1 recipe apart from the version. The recipe owner approved a third entry in the CLI's reviewed adapter table on
2026-12-10; the two 1.3.1 entries are unchanged. **CLI 0.5.0 and earlier refuse `port build zlib` with SDK 0.6.0**
(`recipe digest ... is not in the reviewed adapter table`): the support is on `main` and needs a CLI built from it.

Local Linux/x86_64 check with LLVM 21.1.8 on Ubuntu 26.04, the same changed source twice through
`ci_integration.py ports` with local inputs: all five port suites passed 25/25 with SDK `v0.5.0` and zlib 1.3.1, and
25/25 with SDK `v0.6.0` and zlib 1.4 (35, 90, 23, 33 and 82 checks in both). The 0.6.0 run used the pin values that the
following pin change records. Other hosts are not covered by this local check.

## CLI 0.5.0 release artifacts with the public Dev SDK 0.5.0 on five hosts (2026-12-02)

Rows for the exact staged production artifacts. CLI source is `1c94fe350906eb0cf8ed161c10250d3aca0c5a8a`
(only the release notes differ from the hosted-CI commit `d2ee191`). Each archive was built, verified on a fresh runner of
its own host and staged as a draft through [`release.yml`](../.github/workflows/release.yml) (serial 1); the owner then signed
the archive and its `SHA256SUMS-*` file offline. Local verification against the pinned publisher key (SPKI
`59218576956e493476bc36f7385d8e01a03ff9b92946a531b013ad3937d43fa2`) passed for all ten signatures. The SDK inputs are the
public `v0.5.0` Dev SDK releases pinned in [`pins.json`](../.github/ci/pins.json); each was acquired by the packaged CLI with
`publisher_authentication: signature_verified`. Staging run, archive and executable digests are below; the evidence is in
[CI acceptance](acceptance/ci_acceptance.md#cli-050-production-staging-and-linuxx86_64-cancellation-replay-2026-12-02).

| Host | Tag, staging run | Archive SHA-256 (bytes) | Executable SHA-256 | SDK manifest / content SHA-256 | Bootstrap Preview |
| --- | --- | --- | --- | --- | --- |
| Linux/x86_64 | `v0.5.0+linux.x64`, [46615715975](https://github.com/webos21/crt-cli/actions/runs/46615715975) | `ebcc180b9eee9bcbf48734574df1995d2a4fdcc27754a37187c63d5ba4ccbf9f` (5,537,768) | `93493e892c70262810f6d6e5ddb3c3e99f9fadff49a96273f38d9610e3b05179` | `1ba37299…e630` / `5598a6a5cf6e90e679756a822dd45cc747d3c4c10cced2132a3bda9f4d17dbba` | `v0.1.0-preview.20261125.linux-x86_64.1` |
| Linux/aarch64 | `v0.5.0+linux.arm64`, [46615721323](https://github.com/webos21/crt-cli/actions/runs/46615721323) | `789a20e1aa46a50ea3ce0e7037a1eb613f4f45b04d89cf412361d224266956dc` (5,329,284) | `35491c3c8fa3896ed722546dc18841f2942572564e01b40738971f7175df8362` | `91b6b84e…c517` / `4d8ec73145428ba04cc295b4985129ef3141cd9f0bff7bfed287c1c85e760c15` | `v0.1.0-preview.20261116.linux-arm64.1` |
| macOS/arm64 | `v0.5.0+macos.arm64`, [46615726563](https://github.com/webos21/crt-cli/actions/runs/46615726563) | `ff3cceb962f85285b051c342b4ca0ba93769589722f0bd48151b63e19e48242b` (1,289,244) | `4d1164143b146656fdf74061fbeef3298ec78aba31b158a478ad850b902e1f2c` | `1222ae97…0304` / `5c46d25618332ebba83af9db462148d28586320c76552330a3d7e990f7e614ef` | `v0.1.0-preview.20261117.macos-arm64.1` |
| Windows/x64 | `v0.5.0+windows.x64`, [46615731652](https://github.com/webos21/crt-cli/actions/runs/46615731652) | `d22167288592d3420e48782d4a9b1ac65272b74e8e15d0e296d1d48b428bfc0e` (5,741,088) | `319c50d9ed16f82b62774b6c6cc69eb1cfb93f1d6c646219a83a9050a0109414` | `d9c038ce…36ca7` / `e7c941e95d20e32ac57e74db170b164c717361446bfc17446b42a9eeb97ac774` | `v0.1.0-preview.20261117.windows-x86_64.1` |
| Windows/arm64 | `v0.5.0+windows.arm64`, [46615737402](https://github.com/webos21/crt-cli/actions/runs/46615737402) | `f35b4f625860ac6a203cf49b1990cd24cdb8da8a80a953218aa21f60e408f749` (5,510,024) | `d92c0c55854a1fb2228942cf8869e996314976cb690f13f218626168a03f280f` | `9c7a6b57…0535` / `cf220f9b80cfc03a5eb59d9504d977bf61c92acdb008655c3869b3b423eab558` | `v0.1.0-preview.20261120.windows-arm64.1` |

Exercised on every row: `--version` is `crt-cli 0.5.0`; the archive holds 30 files; the C and C++ projects build cold with 3
executed commands, run, test, and rebuild warm with 0 executed and 3 reused. Windows executables are PE `0x8664` and
`0xAA64` importing only `kernel32.dll` and `api-ms-win-core-synch-l1-2-0.dll`. The external LLVM and OS SDK identities are the
paths the verify record stores (`/usr/lib/llvm-21/bin` on Linux, the Xcode 16.4 toolchain on macOS, `C:\Program Files\LLVM\bin` and
Windows SDK `10.0.26100.0` on Windows). The hosted versions recovered from
job logs and CI receipts are recorded below. Linux/x86_64 additionally passed the cancellation, failure and interrupted-install replay
(31/31) and the `port build zlib` cancellation replay (12/12) with these exact bytes, LLVM 21.1.8 on Ubuntu 26.04.

The [published VSIX record](#vsix-050-identity-and-the-verified-editor-hosts-2026-12-02)
links the installed Linux/x86_64, macOS/arm64 and Windows/x64 replays with the
CLI and SDK artifacts above. The earlier source-checkout editor replays used
RC1 candidates. Host and mode
limits are the ones in the [production release notes](../.github/release/production-notes.md#verified-scope-and-limits):
no Windows cancellation, Linux/aarch64 evidence only on Ubuntu 26.04 (glibc 2.43), no platform code signing or notarization.
All five were published on 2026-12-02 (UTC 00:26 to 00:33) by `finalize-release.yml`; the downloaded public files equal these digests and their
signatures verify. The [publication record](acceptance/ci_acceptance.md#publication-2026-12-02) has the runs.

The [production SDK runtime and Host Tools review](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#dev-sdk-050-production-runtime-and-compatibility-closeout-2026-12-02)
links the five signed Host Tools and zlib 1.3.1 replays. The CLI's
[manual Integration run](https://github.com/webos21/crt-cli/actions/runs/46605445331)
passed the port suites with the production SDK and selected Host Tools pins.
These are distinct from the hosted standalone-archive smoke and the
three-host editor replay.

### Hosted compiler and linker evidence (2026-12-02)

The production `package` and `verify` job logs record the selected tools.
The six pre-staging native `ci-summary.json` receipts at `d2ee191` also record
the output of the compiler and linker probes using the same public SDK pins.
These CI receipts precede the release jobs. The release commit's source delta
was the production notes. [Hosted CI run](https://github.com/webos21/crt-cli/actions/runs/46605425795).

| Host | Release job evidence | Pre-staging native receipt |
| --- | --- | --- |
| Linux/x86_64 and Linux/aarch64 (Ubuntu 26.04) | `clang-21` and `lld-21` packages `1:21.1.8-6ubuntu1` in both jobs on both hosts. [x64](https://github.com/webos21/crt-cli/actions/runs/46615715975) · [arm64](https://github.com/webos21/crt-cli/actions/runs/46615721323) | Ubuntu clang 21.1.8 (`6ubuntu1`), Ubuntu LLD 21.1.8 and glibc 2.43 |
| Linux/x86_64 (Ubuntu 24.04 CI leg) | Separate required CI leg | Ubuntu clang 21.1.8 (`2078da43e25a` package build), Ubuntu LLD 21.1.8 and glibc 2.39 |
| macOS/arm64 | Xcode 16.4 Clang/Clang++ and Apple `ld`; the exact packaged Mach-O records linker `955.13`, SDK 15.5 and deployment target 15.0. [Release run](https://github.com/webos21/crt-cli/actions/runs/46615726563) | Apple clang 17.0.0 (`clang-1700.0.13.5`) from the Xcode 16.4 path; `ld --version` is unsupported |
| Windows/x64 and Windows/arm64 | Both jobs print clang 22.1.8 (`ca7933e47d3a3451d81e72ac174dcb5aa28b59d1`). [x64](https://github.com/webos21/crt-cli/actions/runs/46615731652) · [arm64](https://github.com/webos21/crt-cli/actions/runs/46615737402) | Clang and LLD 22.1.8 at the same LLVM revision |

### VSIX 0.5.0 identity and the verified editor hosts (2026-12-02)

This is the identity the extension's release record (R05-06) publishes and the editor combinations that were exercised with it. Each host row below holds its own evidence; this section only gathers them.

| VSIX | Identity |
| --- | --- |
| Extension | `webos21.crt-vscode` 0.5.0, license Apache-2.0, `engines.vscode` `^1.90.0`, Editor API 1 |
| File | `crt-vscode-0.5.0.vsix`, 18,037 bytes, SHA-256 `5eeaeab448fd305e1d4279a392726635dd4bafaac14055c6737017e91c971fea`, 11 entries (the VSIX manifests, `package.json`, `readme.md`, `LICENSE.txt` and six compiled scripts) |
| Architecture | Independent: the 11 entries are manifests, the license, the readme and compiled JavaScript. There is no native file, no `TargetPlatform`, no `os`, `cpu` or `extensionKind` restriction and no runtime dependency, so one file serves every host; the host rows below are replays, not install requirements |
| Source and tools | crt-vscode `6531d29`, `@vscode/vsce` 4.1.1 (pinned), built on macOS/arm64 with Node 26.14.0 and npm 11.21.3 and kept as the one artifact to publish |
| Not reproducible by bytes | Two packagings of one commit have equal entries and different archive bytes. The hosted CI archives (Node 24.22.3 on Linux, macOS and Windows, 17,967 bytes each) have the same 11 payload hashes as the file above, with a different archive digest per host, so a rebuild is never a substitute for it |

| Editor host | VS Code | CLI and SDK (published `0.5.0`) | clangd | Checks | Evidence |
| --- | --- | --- | --- | --- | --- |
| macOS/arm64 | 1.148.0 (macOS 27.2.1) | CLI `4d116414...1f2c`, SDK content `5c46d256...14ef` | Apple 21.0.0 | 43 | [row](#macos-arm64-installed-vsix-050-candidate-2026-12-02) |
| Linux/x86_64 | 1.148.0 (Ubuntu 26.04.1) | CLI `93493e89...5179`, SDK content `5598a6a5...dbba` | 21.1.8 | 40 (5, 20, 15) | [row](#linuxx86_64-installed-vsix-050-candidate-2026-12-02) |
| Windows/x64 | 1.147.0 (Windows 11 build 26100) | CLI `319c50d9...9414`, SDK content `e7c941e9...c774` | 22.1.8 | 52 | [row](#windowsx64-installed-vsix-050-candidate-2026-12-02) |

**Advertise only these three hosts as replayed.** The file itself is architecture-independent, so this limits what was *tested*, not where it installs: Linux/aarch64 and Windows/arm64 were not editor hosts of this replay (Linux/aarch64 ran typecheck and the protocol tests only), and nothing there was installed or exercised. Cursor, VSCodium, remote and web editors, Windows debugging and the first-build SDK download inside the editor were not exercised. The hosted CI gate (typecheck, three protocol tests, packaging on the three hosts) is not part of any row; it is the extension's own
[V4-02 record](https://github.com/webos21/crt-vscode/blob/1c5ddaa163d90dff8388cce0d04e255e070b5929/HISTORY.md#L390-L402). The published CLI and SDK on which the rows rest are in [CLI 0.5.0 release artifacts](#cli-050-release-artifacts-with-the-public-dev-sdk-050-on-five-hosts-2026-12-02); both are public and signed.
**Published:** GitHub release [`v0.5.0` of crt-vscode](https://github.com/webos21/crt-vscode/releases/tag/v0.5.0) (tag at `6531d29`) carries this exact file with detached signatures for it and for `SHA256SUMS`, both verified against the pinned publisher key before and after publication.
This section does not approve a Marketplace or Open VSX listing.

### macOS arm64 installed VSIX 0.5.0 candidate (2026-12-02)

| Boundary | Exercised identity |
| --- | --- |
| VSIX candidate | `webos21.crt-vscode` 0.5.0 from `6531d29`, `@vscode/vsce` 4.1.1, 18,037 bytes, SHA-256 `5eeaeab448fd305e1d4279a392726635dd4bafaac14055c6737017e91c971fea` |
| CLI | Published `v0.5.0+macos.arm64`, executable SHA-256 `4d1164143b146656fdf74061fbeef3298ec78aba31b158a478ad850b902e1f2c`, Editor API 1 |
| SDK | Published `v0.5.0+macos.arm64`, content SHA-256 `5c46d25618332ebba83af9db462148d28586320c76552330a3d7e990f7e614ef` |
| Editor and tools | macOS 27.2.1 arm64, VS Code 1.148.0, LLVM clangd extension 0.6.0, Apple clangd and clang 21.0.0 with Xcode 27.2 |

The isolated profile loads `webos21.crt-vscode@0.5.0` from the installed
extension directory. The replay checks 43 cases, including Restricted Mode,
explicit CLI path, no acquisition on open, build consent, C/C++ Build/Test/
Run/Doctor, warm reuse with preserved locks, compilation database and clangd
completion, definitions and diagnostics. The driver installs the signed SDK
explicitly in the private home. The editor does not acquire it. The VSIX
was retained and reused for the other two host replays and publication.
[V4-02 closeout](https://github.com/webos21/crt-vscode/blob/1c5ddaa163d90dff8388cce0d04e255e070b5929/HISTORY.md#L390-L402) ·
[Public CLI/SDK replay](acceptance/lifecycle_acceptance.md#macos-arm64-public-050-archive-replay-2026-12-02).

### Linux/x86_64 installed VSIX 0.5.0 candidate (2026-12-02)

| Boundary | Exercised identity |
| --- | --- |
| VSIX candidate | The same file as the macOS row: `webos21.crt-vscode` 0.5.0, 18,037 bytes, SHA-256 `5eeaeab448fd305e1d4279a392726635dd4bafaac14055c6737017e91c971fea` (supplied by the owner from the macOS run; digest checked before every run) |
| CLI | Published `v0.5.0+linux.x64`, executable SHA-256 `93493e892c70262810f6d6e5ddb3c3e99f9fadff49a96273f38d9610e3b05179`, Editor API 1; reached through a recording shim that runs the unmodified executable |
| SDK | Published `v0.5.0+linux.x64`, content SHA-256 `5598a6a5cf6e90e679756a822dd45cc747d3c4c10cced2132a3bda9f4d17dbba`, installed by the driver with `sdk install --publisher-key --signature` (`signature_verified`) |
| Editor and tools | Ubuntu 26.04.1 x86_64, VS Code 1.148.0 (`661626d0e72f97806550790a98fb87116c9db825`), LLVM clangd extension 0.6.0 (VSIX SHA-256 `7137240a84b7948b07f58cd99b3d1961f5e6223e92641521ce422588f422c42a`), Ubuntu clangd and clang 21.1.8 (`6ubuntu1`) |

A private HOME, user-data directory and extensions directory were created empty. `code --install-extension` installed the VSIX file and the clangd
VSIX; the nine payload files equal the archive (`package.json` after removing the installer's `__metadata` object; the installer adds `.vsixmanifest`), and the extension
host reports the active extension at the installed directory, not in development mode. Three editor stages passed with 5, 20 and 15 recorded entries, in
workspaces whose path has a space and Hangul:

- **Restricted Mode, empty SDK store** (C++ project): the workspace `crt.cliPath` is not applied, no tasks are listed, all seven commands and the internal build approval start no CLI
  (0 invocations); granting trust through the editor applies the setting and still starts no CLI; canceling the Build dialog runs only the read-only version probe and no build; CLI Info and Project Info on the unresolved project run
  only version, capabilities, project info and project doctor, and no `sdk`, `build` or `fetch` command is dispatched.
- **C++ and C projects** (SDK installed by the driver, outside the editor): Doctor passes before the first Build; the first Build, after the approval dialog, binds the exact SDK and contract with 3 executed commands;
  Test and Run pass and Run prints the program greeting; the provider Doctor task passes; the warm Build executes 0, reuses 3 and leaves `crt.lock` byte-identical; the exported compilation database
  (4 entries) equals the executed compiler argv after removing dependency-file options.
- **clangd** (`--log=verbose`, `--query-driver` unset, the root database): the C++ project parses with `-nostdinc`, `-nostdinc++`, the SDK libc++ and C headers and the LLVM resource headers;
  Go to Definition resolves `greeting()`, completion offers `std::vector::size`, and an undeclared identifier is reported by clangd and by the compiler at the same line and column (8:12) while the failed build preserves the lock; restoring the source clears both.
  clangd accepts the C project's three sources: each has one AST build, and the log has no severity 1 or 2 diagnostic. Across both projects the CLI log holds no `sdk` command.

**Limits.** Packaging, typecheck and protocol tests in hosted CI (V4-02) are not part of this row. The driver and helper are test-host tools under
`/home/syszone/GitLocal/crt-cli-050-linux-x64-vsix-20261202/` (outside the checkouts, with the result files and logs); they drive the editor through the extension API and a
Chromium debugging connection for dialog clicks, and call commands through the API rather than the Command Palette. The editor never downloaded or installed an SDK: the first-build download inside the editor was not exercised. The clangd extension VSIX is a retained local file whose digest is recorded, not a fresh Marketplace download. Windows/x64, Cursor and VSCodium
are not covered. This native replay is separate from the
[VSIX publication record](#vsix-050-identity-and-the-verified-editor-hosts-2026-12-02).

### Windows/x64 installed VSIX 0.5.0 candidate (2026-12-02)

| Boundary | Exercised identity |
| --- | --- |
| VSIX candidate | The same file as the macOS and Linux rows: `webos21.crt-vscode` 0.5.0, 18,037 bytes, SHA-256 `5eeaeab448fd305e1d4279a392726635dd4bafaac14055c6737017e91c971fea` (supplied by the owner; digest checked before the profile was built) |
| CLI | Published `v0.5.0+windows.x64`, executable SHA-256 `319c50d9ed16f82b62774b6c6cc69eb1cfb93f1d6c646219a83a9050a0109414` (archive `d2216728...fc0e`), Editor API 1; reached through a recording wrapper that runs the unmodified executable |
| SDK | Published `v0.5.0` Windows/x64 Dev SDK, content SHA-256 `e7c941e95d20e32ac57e74db170b164c717361446bfc17446b42a9eeb97ac774`, installed by the driver with `sdk install --publisher-key --signature` (`signature_verified`) after the Restricted Mode stage |
| Editor and tools | Windows 11 Pro 10.0.26100 x64, VS Code 1.147.0 (`8a14f0cc1b08d531eb83255ea3764ae22aa932b5`), LLVM clangd extension 0.6.0 (VSIX SHA-256 `32030694fa6c0ef438f4e4219f84677cd32f603c7faa4c71a283efc1f5b51751`), clangd and clang 22.1.8, Windows SDK `10.0.28000.0/um/x64` (`CRT_WINDOWS_SDK_LIBPATH` in the editor's environment) |

A private HOME, user-data directory and extensions directory were created empty (paths with a space and Hangul). `code --install-extension` installed the VSIX file and the clangd VSIX. The extension host reports `webos21.crt-vscode` 0.5.0 loading from the installed directory, no
extension of the window comes from a checkout (only the harness observer is a development extension), and every `extension/*` file of the archive is in the installed directory with equal bytes (`package.json` after removing the installer's `__metadata` object). **52 recorded checks pass** in the stages below.

- **Restricted Mode, empty SDK store (C++ project).** The window opens untrusted, the workspace override of `crt.cliPath` is ignored, all seven commands are blocked and neither the wrapper nor a second recording decoy starts; canceling VS Code's task-listing trust prompt keeps the workspace untrusted and lists no CRT task. Trust is granted, revoked (the extension host
  restarts untrusted and the commands are blocked again) and re-granted with the editor's own buttons, and granting runs nothing. `CRT: Build`, a `tasks.json` build and a folder-open build each ask first; canceling runs no build, and the only CLI call is the read-only version probe.
- **C++ and C projects (SDK installed by the driver, outside the editor).** CLI Info, unresolved Project Info and the first-build Doctor leave the lock and binding alone. The approved cold builds exit 0 and bind the exact SDK; Test, Run (program output) and the configured Doctor pass; the warm builds execute 0 and reuse 3 with the same lock. An undeclared identifier and a real `#warning` reach CRT Problems with existing paths, the failed
  build keeps the lock and a clean build clears them. The four exported compile argument arrays equal the editor-launched build and test commands (dependency-file options aside). The compilation-database output cases pass (default root path and no `.clangd`, nonstandard filename guidance, a missing output parent refused with the CLI error, Configure clangd writes `.clangd` only after approval, an existing `.clangd` is kept).
- **clangd** (`--log=verbose`, `--query-driver` unset). Only the custom-directory database is loaded; the parse command keeps `-nostdinc`, `-nostdinc++`, the SDK libc++ and C headers and the LLVM 22 resource directory; Go to Definition resolves `greeting()`, `<vector>` and `<stdio.h>` resolve into the installed SDK, completion offers `size` and `push_back`, and an undeclared identifier is reported at the same position as the build (2:9)
  and clears when the source is restored. With the clangd extension disabled the export offers Find clangd and writes no `.clangd`; `clangd --check` accepts the three C sources. Across both projects the CLI log holds no `sdk` or `fetch` command.

**Input integrity.** The window's own input trace holds 18 mouse presses, exactly the driver's 18 clicks, and none other. The owner was asked not to touch the window.

**Findings.** (1) The clangd extension does not support Restricted Mode, so it is installed but not loaded until trust is granted; a first assertion that required it earlier was a harness error and is retained as superseded. (2) A first C-project run with the clangd extension enabled could not show the Find clangd offer; it was repeated with the extension disabled. (3) The same commit packaged on Windows with `core.autocrlf=true` yields a
different VSIX payload (CRLF in `LICENSE`, `package.json`, `README.md`); with LF checkout all 11 entries are byte-identical to the candidate, but the archive bytes still differ from run to run, so publication must use this one verified file (see the extension's [V4-02 record](https://github.com/webos21/crt-vscode/blob/main/HISTORY.md)).

**Limits.** Packaging, typecheck and protocol tests in hosted CI (V4-02) are not part of this row. The driver and helper are test-host tools under `C:\Users\Lee\s16\` (copied to the ignored `out/windows-v4-02-20261202/installed-vsix/`); they drive the editor through the extension API and a DevTools connection for dialog clicks and call commands through the API rather than the Command Palette. The editor never downloaded or installed an
SDK: the first-build download inside the editor was not exercised. The clangd extension VSIX is a retained local file whose digest is recorded. Windows/arm64, Cursor, VSCodium and debugging are not covered. This native replay is separate from the
[VSIX publication record](#vsix-050-identity-and-the-verified-editor-hosts-2026-12-02).

## Linux/x86_64 public Dev SDK 0.5.0 with a local CLI 0.5.0 candidate (2026-12-01)

The Linux/x86_64 CI candidate consumes the published
[`v0.5.0+linux.x64` Dev SDK](https://github.com/webos21/crt/releases/tag/v0.5.0%2Blinux.x64)
from producer `9164d0f`. The SDK manifest SHA-256 is
`1ba372990a668d52f51d87c06c7c01579deb55d37ac043d5f319a1ea5c43e630`
and installed content SHA-256 is
`5598a6a5cf6e90e679756a822dd45cc747d3c4c10cced2132a3bda9f4d17dbba`.
The local packaged CLI 0.5.0 passed signature-checked SDK acquisition and
C/C++ build, test, run and warm reuse with LLVM 21.1.8 on Ubuntu 26.04.
Its [qualification record](acceptance/ci_acceptance.md#linuxx86_64-cli-050-production-candidate-2026-12-01)
gives the exact CLI bytes, isolation evidence and limits. The previous
signed Preview remains the bootstrap and release recovery input.

## Windows/arm64 Dev SDK 0.5.0 RC1 combination (2026-11-26)

Physical Windows build 26300, LLVM 22.1.8 and Windows SDK `10.0.28000.0`.
The local Dev SDK is CRT `e1e379c`, `v0.5.0-rc.1` (manifest
`927109dc1f44bb006e7a428d50cdc78879428274816ccbb554967319a07fa8d8`, content
`7ed3afd11b02de097e524d1bb7ac60dacfca2d160bf30ccb90894707ac208b31`). It built
CLI `4e4c96c` (`0.1.0-dev`, executable SHA-256
`b982f755d2796cd99d1f35c3fea207eb485bee07c72b69159de2f6b63789f629`). The signed
Host Tools `v0.1.0-hosttools.20261119.windows-aarch64.1` use manifest
`6f7225ac4ffafe4c5651bf025b47d7b58df0939c520dbf40b7a029aa2892b6f1`.

The self-build uses 22 cold steps and reuses 22 warm. The restricted-token
contract passes 11 suites and the SDK-hidden help, version and Doctor checks.
C passes 36/36,
C++17 passes 22/22, eight editor-policy compile commands pass, and D1 passes
32/32. The standalone archive (SHA-256
`af7f761c6fb5beabe9d6de0a00e9a13c8d5ae6b667603eb0c714ae65c022b4b1`, manifest
`138f4a950d4492ced4cdd4c2842e4852b570ba327de040682422380b9201a25d`) passes
12/12 under the restricted token without an accessible producer, CLI or SDK
tree. D3 passes all six suites and a fresh `port build zlib` with both static
and shared round trips. The version, archive pin and port key are in the
producer qualification below.

The [native VS Code replay](https://github.com/webos21/crt-vscode/blob/fd9eb308f70f6ef9a01857e0dc3a37279b7194ff/HISTORY.md#L134-L194)
uses source extension `b272297`, native VS Code 1.147.0 and clangd 22.1.8.
It exercises the candidate CLI and SDK in a trusted C++ workspace and
records Restricted Mode separately.
This combination is local and unpromoted. The SDK and CLI package carry no
publisher signatures. [Producer qualification](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#windowsarm64-dev-sdk-050-rc1-2026-11-26).

## Windows/x64 Dev SDK 0.5.0 RC1 combination (2026-11-26)

Exercised, unpromoted combination: local CRT `8689b4c8` `v0.5.0-rc.1` (manifest `cbe5630d858e15d199754e1829ab81ecf0187d1718d0144508da7b0400f03cdd`, content `07e901ab0439d324702b298b51ff2946a3c4557976a3fc2121af367d30332831`), CLI `2644716` built by that SDK (`95b6f99a355709d7d62f65575afdc59f106b4e782b5df235a5cded0008683d18`), signed Host Tools
`v0.1.0-hosttools.20261119.windows-x86_64.1` (manifest `cd6cb75e91b8f9202cda82876de9898e19fb4aeb01be981ebcfde9eabb7b7e00`), LLVM 22.1.8, Windows SDK `10.0.28000.0`, physical Windows 11 x64. C 36/36, C++17 22/22, editor policy 8/8, D3 port suites and zlib port build, packaged CLI 12/12.
[VS Code Development Host replay](https://github.com/webos21/crt-vscode/blob/fd9eb308f70f6ef9a01857e0dc3a37279b7194ff/HISTORY.md#L195-L218) 47/47 from the source checkout; no VSIX. **Not release or pin adoption.** [Producer record](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#windowsx64-dev-sdk-050-rc1-2026-11-26).

## Minimal public editor API 1 (2026-11-25)

CLI source baseline `6cabc72e940bca7e2a50b266888a9c784b0e7d6a` plus the
bounded P0 increment implements capability discovery, read-only project state
and compile-plan export. The [public contract](reference/bootstrap_contract.md#public-editor-api-version-1)
assigns CLI-owned editor API/payload version 1 while preserving the existing
bootstrap final envelope, native provider and project lock at format 1.
No producer or extension format is assigned by inference.

The consumer uses signed Linux/x86_64 Dev SDK
`v0.0.1-preview.20261125.linux.x64.1` from clean producer
`c89ae1ac720b258e7ee0e52829f900636283cb67`, content
`d2edb36c64f8f7c6d67603763e07a83d0cb4c2858c99e7957e00dde2d54dc921`,
native policy
`54bb35e014c59af90c1e2b73c3f544ebc7815edc958e704e15bef097dbedd2d1`.
CRT's reviewed P1-01 at `208b1c213d85a0651986f0c4824de272925e4eed`
qualifies these producer inputs; the CLI owns actual export/readonly/error
fixtures and [native consumer evidence](acceptance/editor_api_acceptance.md).

`crt-vscode` requirements were reviewed at
`5f468d11dcb57db8350b0abf7d04f35a2def95c6`. This is not an exercised editor
combination: V0 must adopt discovery/envelope fixtures and V1 must run its
Linux workflow, clangd and later native-host gates. Other editors can use the
same versioned CLI contract; no help-string, release-version or documented
field agreement substitutes for runtime adoption. No SDK/CLI artifact pin,
publisher key, root/project lock, public release or adjacent source changes.

## Native Windows/x64 PAL consumer combination (2026-11-23)

Exercised on physical Windows/x86_64 build 26100 with native LLVM 22.1.8:
CRT `52881f086c44ae22ea257e3d22839ff3b71e1ce7`, CI Dev SDK
`v0.0.1-ci.45159161995` (content
`408024fb52a6904c53c0082a093e8765cfe3968eca506b481f616c2c2293cab9`),
with public CLI Preview `v0.1.0-preview.20261117.windows-x86_64.1`
(executable `feb9779109892cf73235307617398e8dfe70bdadcc86d3dff22ba04642c84df1`).
Replay driver sources are CLI `6704aa8b82f22590700ca85d73f526c79eea6fd9`.
The independent host-tools Preview stays
`v0.1.0-hosttools.20261119.windows-x86_64.1`, manifest
`cd6cb75e91b8f9202cda82876de9898e19fb4aeb01be981ebcfde9eabb7b7e00`.
[Consumer acceptance](acceptance/sdk_install_acceptance.md#native-windowsx64-unicode-and-provider-replay-2026-11-23)
owns the two Unicode C++ runs, C provider matrix and host-tools/shell evidence;
[producer acceptance](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#native-windowsx64-pal-replay-2026-11-23)
owns the corrected PAL and restricted-token SDK checks.

This closes the physical x64 follow-up of the ARM64/emulation evidence for
PAL-02/PAL-05/PAL-06. It is an unpromoted CI-artifact combination: existing SDK,
native-policy, project/lock and final-JSON formats are unchanged. No new
command, extension capability, pin adoption or publication is implied;
producer promotion still precedes consumer pins. Historical Mac/Linux/ARM64
records retain their original identities and limits.

## macOS/arm64 PAL follow-up SDK combination (2026-11-23)

CLI sources `6704aa8b82f22590700ca85d73f526c79eea6fd9` consume the clean CRT
`52881f086c44ae22ea257e3d22839ff3b71e1ce7` macOS SDK of integration run
`45159161995`, label `v0.0.1-ci.45159161995`. Installed content is
`2ff2debd24be8a08fe6695af3b401e9e3afbd77abd4b2468f660462a4556534a`;
portable contract is
`5f99c145e15c3805df4310178ed80baa74289e42dbd43af72d6714f257675ed1`.
On physical macOS/arm64 with Xcode 27.2, SDK-only self-build is cold 21/0 and
warm 0/21. The fresh SDK-built seed
`111b2a725998336bc89571f12c21bc40af0e7eea2524e11c77e9d6402cac1a52`
installs the same SDK by its exact manifest pin, builds and runs static/shared
path-taking stream and supplementary-plane filesystem consumers under Seatbelt
in Unicode project paths, with no consumer policy override. Actual CRT binding
audits pass. [Consumer acceptance](acceptance/sdk_install_acceptance.md#macosarm64-pal-follow-up-sdk-consumer-replay-2026-11-23)
owns detailed evidence and limitations; the producer owns core/SDK qualification.
The final self-built CLI
`903a4704bd8314ceb015bd6bd945e54403df5a5fbc1df3cbb1a5486b5d99f5df`
passes the five substantive suites and SDK-hidden bare execution; input-gated
port suites remain skips.
This is an exercised, unsigned CI-artifact combination, **not release or pin
adoption**, Windows native qualification or editor/debugger acceptance.

## Windows/arm64 direct path stream open combination (2026-11-23)

Exercised, unpromoted combination for CRT PAL-05 on a physical Windows 11 arm64 host: the CI-built CRT `111c351` Dev SDK `v0.0.1-ci.45131205714` (hosted `sdk-integration` run 45131205714; manifest `6be77df8bd10b72fd18219f94e33aa253a62137416df10d93d9cee2c764d7945`,
content `4a22ccd56e04bb3fccc3860636926468b7cdb5bb55381ef05216f7ef17104b43`) with the CLI executable `02decf655be45388615dcd70e05d58ec3ff4a2f475125fc15a8618e994b3e46c` (built from `6e484cc` by the earlier `v0.0.1-ci.45099082349` SDK; not rebuilt by this one): the C++17 replay, now opening its file with
the path itself, passes 22/22, and the SDK before the fix fails it (8/16) with the same CLI. [Consumer acceptance](acceptance/sdk_install_acceptance.md#windowsarm64-direct-path-stream-open-replay-of-the-pal-05-fix-2026-11-23) owns measurements and limits; Windows/x64 is not run for this item.
**Not release or pin adoption**, no schema, ABI, command or lock change.

## Windows/arm64 C++17 persona consumer combination (2026-11-23)

Exercised, unpromoted combination for CRT Windows C++ P1-01 on a physical Windows 11 arm64 host: the CI-built CRT `770ed07b` Dev SDK `v0.0.1-ci.45099082349` (hosted `sdk-integration` run 45099082349; manifest
`84c90909b5341e7a9eaf150e30a2a745ee4ff15642b9c28822f8de606310675a`, content `b592e3cc13545c0bb3a86f4c5f7222d62b551a5e2a4c634f61a87caa70b4d617`) with the CLI built from `6e484cc` by that SDK
(`02decf655be45388615dcd70e05d58ec3ff4a2f475125fc15a8618e994b3e46c`): the C++17 replay passes 22/22, and the published `20261118` Windows/arm64 SDK fails it (5/16) as the baseline, with the same CLI.
[Consumer acceptance](acceptance/sdk_install_acceptance.md#windowsarm64-external-c17-persona-consumer-replay-2026-11-23) owns measurements and limits. This and the
[Windows/x64 combination](#windowsx64-c17-persona-consumer-combination-2026-11-23) are the two exercised Windows architectures. **Not release or pin adoption**, no schema, ABI, command or lock change; promotion of an SDK that carries the correction precedes any pin change (CI-01).

## Windows/x64 C++17 persona consumer combination (2026-11-23)

Exercised, unpromoted combination for CRT Windows C++ P1-01: the locally built CRT `770ed07b` Dev SDK `v0.0.1-rehearsal.11` (manifest `92f844b3649aae7b59628f33bc59a4f450b50394fa49239b3f417a75e09d57b5`, content `eb41ca930c9e7ed2dd8e972fa48a3c520380b9c95d2560db7d1fc1956162aeec`)
with the CLI built from `c297a65` by that SDK (`2543b1daaa6c471e2a9364d7625cb207e433235cd3b8841085c6297d9150e877`) on a physical Windows 11 x64 host: the new C++17 replay passes 22/22; the published `20261110` SDK fails (5/16) as the baseline.
[Consumer acceptance](acceptance/sdk_install_acceptance.md#windowsx64-external-c17-persona-consumer-replay-on-a-physical-machine-2026-11-23) owns measurements and findings. **Not release or pin adoption**, no schema, ABI, command or lock change, and Windows/arm64 is not yet exercised.

## macOS/arm64 C shared CI SDK qualification (2026-11-23)

Consumer product/test sources at CLI `01d25328137b6382612d1900884453faecefc625` are freshly built against the clean macOS artifact of
CRT `5325cea0dc0428bc79ac8a40c852a514265bf726`, CI label `v0.0.1-ci.45002729132`. Installed SDK content is
`8c5c68594c5845c1f343e8fa452bf0dd4800eb857d3dd20643bb45726ac981b6`, portable contract
`456c37bcdef1de93a07517321a98e80cc982c16f3f44f84a9bb5defacfa389ee`. Producer artifacts and clean byte verification belong to
[CRT acceptance](https://github.com/webos21/crt/blob/main/docs/acceptance/sdk_split_acceptance.md#macosarm64-pure-c-shared-provider-replay-2026-11-23).

The rebuilt CLI SHA-256 is `c712e5e2c1e61558bc5624e559301b8952c1336d3fe327a3907e09f2f0cd0a06`. macOS/arm64 with Xcode 27.2 passes
the native and C-provider gates, exact SDK libc/libz mapping, same-install-name search precedence, early shared/static closure refusals
and actual static/shared source-port consumers. The existing public Mac SDK passes the same C-provider matrix; this does not retroactively
qualify the failing Linux/Windows public baselines. [Consumer acceptance](acceptance/sdk_install_acceptance.md#macosarm64-pure-c-shared-sdk-replay-2026-11-23)
owns measurements and retained failures. The independent signed Mac host-tools bundle stays `20261119.macos-aarch64.1`.

This is an exercised CI-artifact combination, **not release/pin adoption**: no schema, ABI, product command, compiler-policy override or
default/project/root lock changes. The new replay-only tooling and identified producer C fixture are working-tree additions; they are not
SDK runtime or CLI product patches. The SDK does not contain the later Windows persona fix at CRT `3c8c712`; Windows C++ and editor
acceptance remain separate. Producer promotion must precede a consumer pin change.

## Clean Linux/x86_64 C shared SDK candidate (2026-11-21)

CRT `19bdf3670549b2ac222ba43d632056e364fbec5c` produced the clean Dev SDK
`v0.0.1-cshared.20261121.1`. Content SHA-256 is
`2c6739386f477a662ee5493fc0c3e5c0533e29a3b04f2939eac01aeb01f5ec18` and
portable contract SHA-256 is
`058c5aeab08afc0cecfff5c8787d8ef1de26f663020f230159252d415191ea35`.
The [producer acceptance](https://github.com/webos21/crt/blob/42b8f7a6043a2a03aac710a5c081bc133fb9fdc5/docs/acceptance/sdk_split_acceptance.md#clean-linuxx86_64-c-shared-sdk-candidate-2026-11-21)
owns archive and source-asset identities, clean compile provenance and producer
replay. Selection uses the extracted archive with the exact portable contract
pin and normal clean provenance checks.

A fresh source export of CLI `f1977a2d481cd59acfc3c5d81b45c8a8a8b65f6b`
self-built with 21 steps executed and zero reused using Clang/LLD/LLVM ar 21.1.8.
The seed executable SHA-256 is
`a6b33cbd6a3ffbd4ecfdefb96f5f85b227d057e03c22b74bf9757b3cce456039`.
The rebuilt executable SHA-256 is
`ab573298e10edc7fc5215d5ac48a5e504fdfee64e6c4c5e293ea4ca05a8d778b`.
The native suite passes 949 checks and the isolated C consumer replay passes
22 checks. The actual port command initially refused the new recipe digest.
CLI `d729d29cdedc3cd3cce483af1a4d6f9855fae366` adds the reviewed mirror-only
revision and retains the prior digest. On the same clean SDK, the fresh port
replay rebuilds CLI executable SHA-256
`4d336138c8ad0b164b267ce8d16f725d584797f5f95fd715e3f77c379c1cdd20`.
The replay source SHA-256 is
`7c1ced149ca5a9c8ff01a32b08420efe89e9b37e7b843d28f02ffe6889d901cd`.
Its 147 recipe checks, 82 port-project checks and 19 adapter gates pass with
the existing signed November 16 host tools. This local Linux/x86_64 handoff
keeps exact artifact selection. Producer promotion precedes public or CI pin
adoption. [Execution evidence](acceptance/sdk_install_acceptance.md#clean-linux-c-shared-candidate-replay-2026-11-21).

## Linux C shared local candidate handoff (2026-11-20)

CRT review baseline `6a0f2dea2f62b1819a4a0fcec17d376942d1ca67` and CLI baseline
`1ad5e57b79ecb5916ab1c089c0b40515d549fc41` receive uncommitted changes for
producer TODO P0-01 / Tranche 6.4 and consumer correctness P1-01. No schema, ABI,
command, public release or pin adoption changes. The
[producer record](https://github.com/webos21/crt/blob/main/docs/acceptance/sdk_split_acceptance.md#linux-pure-c-shared-provider-correction-2026-11-20)
owns the old public SDK failure, exact archive/policy pins and corrected Linux
C runtime/search policy. The old Nov18 public SDK remains selected in CI;
it must not be described as C-shared-qualified by these new results.

The consumed Dev SDK is local `v0.0.1-cshared.20261120.1`, content SHA-256
`5a87ccbb9999b0afd5f15f83302d515a32a17f9bf9cd5aaf1b9e2b2e63752bf5`, portable
contract SHA-256 `7450128c825a409d24582c0fe9270239059681091778e10449256024aa5dac78`.
This is a dirty packaging overlay on the signed Nov18 SDK from CRT
`21ef266080760216f525c3725a652b5f1af4741c`; runtime/port binaries and their clean
compile provenance are unchanged. The producer identity is **not** relabeled
as current review HEAD. `--allow-dirty-sdk true` is explicit and required.

The first fresh SDK-only CLI self-build is 21 executed / 0 reused, executable
SHA-256 `9bc17e365ca45309a3808b2fa5275419131ac6984546f045408d1deef81d91ba`,
from CLI baseline `1ad5e57` plus product/native-test diff SHA-256
`0d337842281692802fbcd6b629ffb53c838c4b01b09f1987fd61c6a298c367df`.
Native suite **949** and isolated consumer replay **23** pass. The final fresh
port replay also includes the strengthened SDK-control assertion in
`src/test/port_project_test.cpp`; its driver source digest is
`b599c406bdc9e403c757d955c7c1af28f0bbeb6a2e2922ab883f335653d152de`, rebuilt
CLI SHA-256 `2edd236f7c2df10a62c6d621d4c9e62ba95edfde9b66839a56537c14d28e666b`.
Actual zlib source-port suite **82** and adapter **17/17** pass.
[Consumer acceptance](acceptance/sdk_install_acceptance.md#linux-c-shared-candidate-consumer-replay-2026-11-20)
owns argv, isolation, refusal and loaded-image evidence.

The CLI uses only SDK-declared compiler policy; its generic preflight now refuses
static-runtime executables with shared SDK/port libraries, including transitive
selections. This is an exercised local Linux/x86_64 combination with Clang/LLD
21.1.8 and 2.43/2.39 loader probes on one host. It is not native Ubuntu 24.04,
Linux/aarch64, macOS or Windows qualification. Clean candidate production and
affected native replay precede promotion; producer artifacts must be promoted
before consumer locks change. Windows C++ correctness and signing remain open.

## Windows/x64 private-DLL local host-tools qualification (2026-11-20)

Producer-owned assembly/PE validation at immutable CRT
[`1e489d6c90ad5695ebf8caf3aee63b7d5b8738e1`](https://github.com/webos21/crt/commit/1e489d6c90ad5695ebf8caf3aee63b7d5b8738e1)
fixes adjacent runtime closure for copied aliases. Producer
[acceptance at `e8724b8`](https://github.com/webos21/crt/blob/e8724b85587342ac67ff6361ef08217eaec7ca69/docs/acceptance/host_tools_acceptance.md#windowsx64-private-dll-closure-replay-2026-11-20)
owns SDK/source/policy/build identities and the clean 27-case native replay. CLI baseline `a1db91a91421a1fa738b1be3f47ae7d71ed8621e`
receives documentation only; actual execution uses unchanged published CLI `v0.1.0-preview.20261117.windows-x86_64.1`,
SHA-256 `feb9779109892cf73235307617398e8dfe70bdadcc86d3dff22ba04642c84df1`.
The consumer [native record](acceptance/host_environment_acceptance.md#windowsx64-private-dll-host-tools-replay-2026-11-20)
links both owning TODO gates and the exact local fixture pin. No new ownership, command, schema, ABI, lifetime or lock format is introduced.

Existing host-tools format 1 pins every adjacent DLL copy. The CLI's implemented doctor/shell inventory validation refuses missing/changed
files before job creation, and restoration works with the original pin. Real AWK and its transitive private libc/libm load beside each running
executable, ahead of working hostile cwd/PATH controls. Fresh assembly reproduces the prior public static payload exactly; previous accepted
combinations remain intact. This is a local native gate, not an official all-shared release or a promoted SDK/CI/default/root/project lock.
SDK pure-C shared link policy and Windows/arm64 remain separate. No Studio interface or consumer product source changes.

## Windows/x64 hosted redirect qualification (2026-11-19)

At CLI `c97d2a73ee25c98e9dda6df18e60c7e93b176098`, the existing signed Windows Preview/Dev SDK combination passes the shared restricted
redirect replay natively and on `windows-2022`: 54/54 cases. Hosted Linux/x64, Linux/arm64 and macOS/arm64 also pass the same 54-case result
gate. [Acceptance](acceptance/ci_acceptance.md#windowsx64-hosted-redirect-expansion-2026-11-19) owns exact public input identities, controlled
origins, scope and artifact hashes. Manual `scope=redirect` checks only pins/redirects; default and scheduled port execution stay enabled.
No shared producer/consumer schema, ABI, SDK/publisher/host-tools pin or root/project lock changes; this is CI wiring around already
implemented public CLI commands. Main adoption remains pending at this branch-qualification stage. Producer handoff documentation is
synchronized independently at CRT `dae4d141abe56d1f8fe5b298aff657df60cbdffd`; no producer runtime or SDK baseline is moved.

Subsequent main adoption: consumer `495840f59dd6d58fc06bfbe30e51a405d5961274` contains the qualified code unchanged, with a four-file
documentation-only delta from `c97d2a7`. [Main validation](acceptance/ci_acceptance.md#main-adoption-of-windows-redirect) records its CI.
The first full scheduled execution of the expanded configuration remains a separate observation, not an inferred pass.

## Windows/x64 hosted integration candidate (2026-11-19)

`codex/windows-hosted-integration` extends the existing public-input CI driver with a fresh Windows restricted-token adapter and a
`windows-2022` port job. The two producer test-host helpers are independently pinned at immutable CRT
`bc195a1915b6ee21ff98957af9eb2003cf334e6e`; they are not product/SDK build inputs. No host-tools, SDK, recipe, lock or runtime contract changes.
At consumer `9a417fc52073b977dc8e36d7c8c978cd09dbb6f9`, the signed public bundle below passes all five hosted port suites (270 checks)
and 29 native gates, with actual symlink support, private original inputs, a distinct bare SID and declared process accounting.
The [CI record](acceptance/ci_acceptance.md#windowsx64-hosted-port-integration-2026-11-19) owns identities, the OpenSSL fixture correction,
retained first failure and native evidence. All six required native CI rows and `CI gate` pass at the same commit. Main adoption remains
pending at the branch-qualification stage; this neither qualifies Windows redirect nor closes Windows/arm64 D1 (31/32), private DLLs, Full SDKs or official/default trust.

Subsequent adoption: the owner requested main integration and push, and main fast-forwards to
`f06a036c01c1e71d14df87c1f082b1df816c33c6`. The delta from validated `9a417fc` is documentation only; the adapters, workflow and pins
are unchanged. The [adoption record](acceptance/ci_acceptance.md#main-adoption-of-windows-integration) tracks main CI and distinguishes
the enabled daily job from its not-yet-observed first scheduled execution. The original input-pin and branch records retain their scope.

## Windows/x64 integration input pin (2026-11-19)

The consumer adds the existing signed public `v0.1.0-hosttools.20261119.windows-x86_64.1` bundle to `integration-pins.json` after
producer publication and the [native D1/D3 consumer qualification](acceptance/host_environment_acceptance.md#windowsx64-published-host-tools-consumer-replay-2026-11-19).
At consumer base `b9168c514c3b7244458413467b8fa1c4312643fa` and producer checkout `bc195a1915b6ee21ff98957af9eb2003cf334e6e`,
the public record and annotated tag identify clean packer/assembler `56fc914ff4029a5ef0db8d7050418725a9dafc4b`.
The existing publisher key authenticates the exact archive before extraction. Host-tools format 1, Preview promotion, SDK/bootstrap pins,
publisher key, recipe schema and project locks stay unchanged. This increment qualifies pin checking and input preparation plus a native
tool replay; Windows adapter/workflow wiring and hosted five-suite acceptance remain open. The
[CI acceptance record](acceptance/ci_acceptance.md#windowsx64-public-host-tools-integration-pin-2026-11-19) owns input hashes,
refusal controls, the retained first preparation failure and reproduction commands. No new producer interface or runtime change is adopted.

## macOS integration pin candidate (2026-11-19)

`codex/macos-host-tools-integration` adds the existing published signed `v0.1.0-hosttools.20261119.macos-aarch64.1` bundle to
`integration-pins.json`; it does not change the SDK/bootstrap pins, publisher key, host-tools format, recipe schema or project locks.
Producer publication and native consumer evidence precede this candidate (records below). The common-driver local preflight passes
public download/signature checks, redirect and the five port suites; [CI acceptance](acceptance/ci_acceptance.md#macosarm64-integration-expansion-2026-11-19)
owns the exact tests and input identities. Hosted macOS qualification now **passes on the PR branch**: all nine integration jobs and
the six-row native CI succeed at `25591d8`; macOS executes the same five required suites with static/shared consumers. Reviewed adoption on
main remains **pending in PR #30**; this is not an already adopted main CI combination or a Windows integration claim.

Subsequent adoption: the owner merged [PR #30](https://github.com/webos21/crt-cli/pull/30) at `2026-11-19T07:50:14Z` as
`b9168c514c3b7244458413467b8fa1c4312643fa`; [main CI](https://github.com/webos21/crt-cli/actions/runs/44482683748) succeeds.
This supersedes the candidate's pending-merge status above without claiming a new macOS native replay or Windows qualification.

## Published Windows/arm64 Host-tools Qualification (2026-11-19)

The public signed Windows/aarch64 host-tools Preview `v0.1.0-hosttools.20261119.windows-aarch64.1` is exercised natively with the
published ARM64 CLI Preview and the public ARM64 Dev SDK. Publisher verification and D3's six suites plus `port build zlib` pass;
**D1 remains unqualified (31/32)** because the 10 MiB stdout job times out. The
[acceptance record](acceptance/host_environment_acceptance.md#windowsarm64-published-host-tools-consumer-replay-2026-11-19)
owns exact identities, the failed isolation attempt, identical-input contract reuse and the focused timeout evidence; the
[producer record](https://github.com/webos21/crt/blob/main/docs/acceptance/host_tools_acceptance.md#windowsaarch64-host-tools-public-signature-and-native-replay-2026-11-19)
owns archive authentication/native validation. No format, CI/default pin, project lock or STATUS changes; this is a measured partial qualification,
not acceptance of every D1 behavior or a promoted production combination.

## Signed public macOS host-tools D3 combination (2026-11-19)

Local native replay, not CI pin promotion: CLI product/test source `c79d57c4c049ec651076fd648ad0e7b3630a638f` was self-built using the signed
public bootstrap `v0.1.0-preview.20261117.macos-arm64.1` and signed public SDK `v0.0.1-preview.20261110.macos.1`
(content `e3dc7fb1810a3f78ab8ef33882225ccb562d21f6f5977a2037ab92819326bac8`, portable contract
`d5a100fdd0d38f940fe1c398996f013d57ccc7c4743af2b9ab4988c42b8de464`). It consumes the signed independent host-tools Preview
[`v0.1.0-hosttools.20261119.macos-aarch64.1`](https://github.com/webos21/crt/releases/tag/v0.1.0-hosttools.20261119.macos-aarch64.1)
(manifest `27fac5efbb6f846041b471d8b0be8e8004608ef5839ce4a2ef23c62aae8e07b8`) on macOS 27.2.1/arm64 with Xcode 27.2.
Producer publication and signature verification preceded this consumer test; producer evidence is in
[CRT acceptance](https://github.com/webos21/crt/blob/84eec172a9268f58f1d61016f08d10b9cdb368bc/docs/acceptance/host_tools_acceptance.md#macoswindows-host-tools-publication-signatures-and-macos-replay-2026-11-19).

The six D3 suites and static/shared zlib consumers pass, including actual port publication/reuse, loader mapping, oracle comparison and
lock/store rejection cases. [CLI acceptance](acceptance/sdk_install_acceptance.md#signed-public-host-tools-d3-replay-macosarm64-2026-11-19)
owns exact hashes, 442 checks, 27/27 replay gates, nine-image binding audit and limits. Manifest/native-policy/recipe/lock formats and the
bounded adapter contract are unchanged; no default/project lock, integration pin or published executable is replaced. This qualifies only
this local native combination. Hosted macOS integration, Windows consumer replays and broader ports remain separate.

## Windows/arm64 first Preview and Dev SDK adoption (2026-11-18)

Producer publication and signing precede this CI pin change. Public Windows/arm64 Dev SDK
[`v0.0.1-preview.20261118.windows.arm64.1`](https://github.com/webos21/crt/releases/tag/v0.0.1-preview.20261118.windows.arm64.1), clean CRT
`e7c763094d96ccba1b524077b24b04b876a91d5b`, was built by the producer's `sdk-release.yml` as a first-host bootstrap (its consumer smoke by a published CLI recorded **Not run**, because no ARM64 CLI
existed) and signed by the owner: manifest `354ab45f94540877dda619d7613937a8caff413ad64fc4aa3f1b88c0a3fceecc`, SDK content `3b251637845621ba28d6ba1d9c2f6a5e097f6b328f57054f7e7cb5c5eb52621f`, archive
signature SHA-256 `50ec4f51089a37dc760bdef6e9e58af72a5acb73a90a41f3790cbf5d9cf1c308`. The first ARM64 CLI Preview
[`v0.1.0-preview.20261118.windows-arm64.1`](https://github.com/webos21/crt-cli/releases/tag/v0.1.0-preview.20261118.windows-arm64.1), CLI commit `2a025858fa72bb93bdd155eb82c2c2fe2145e530`, was built **by hand**
(a host's first Preview cannot use `release.yml`, which needs a bootstrap pin) against that signed SDK, archive SHA-256 `c5ff710532c0ff9191ae373b48a8f8fe5ceb04bea70647989f9146e255e46e11`, signature SHA-256
`b72eb649d476673d784a6f4f84c090f73da9df505372cfc9005d19fa2a2da5e6`, and signed by the owner.

| Scope | Outcome | Evidence |
| --- | --- | --- |
| CLI build, native suite, package and replays against that SDK (Windows/arm64) | **Pass** (local) | [first Preview record](acceptance/ci_acceptance.md#first-windowsarm64-preview-pins-and-the-ciyml-row-2026-11-18) |
| CI leg `native (win-arm64)` with both pins on `windows-11-arm` | **Pass** (pull request and `main`) | [hosted record](acceptance/ci_acceptance.md#hosted-windows-11-arm-result-of-the-win-arm64-pins-2026-11-18) |
| Producer's consumer smoke by this Preview installing a CI-built SDK | **Pass** (hosted, crt run 44247639474) | [crt record](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#hosted-windowsarm64-consumer-smoke-by-the-pinned-cli-s7-steps-4-5-2026-11-18) |
| `release.yml` `dry_run` and a workflow-built ARM64 Preview | **Not run** | [TODO](../TODO.md) |
| Authenticode, official/default trust, STATUS | **Not run** | unchanged |

The pinned Preview was not produced by the release workflow and no reviewer approval gate applied to it; that is stated in its release notes. Manifest, native policy, recipe and lock formats are unchanged;
other hosts' pins are unchanged. This is a CI input adoption, not a promoted production combination.

## Linux/x86_64 automated Dev SDK adoption (2026-11-18)

Producer publication and signing precede this CI pin change. Public Linux/x86_64 Dev SDK
[`v0.0.1-preview.20261118.linux.x64.1`](https://github.com/webos21/crt/releases/tag/v0.0.1-preview.20261118.linux.x64.1),
clean CRT `21ef266080760216f525c3725a652b5f1af4741c`, is the first Preview produced by the producer's `sdk-release.yml`
([run 44088028759](https://github.com/webos21/crt/actions/runs/44088028759), reviewer-approved) and replaces `v0.0.1-preview.20261110.4` as the
Linux/x86_64 CI input: manifest `b76aea28cd516628b83f75f2f513cc1d5d1bcddfad380eb485efaeb95a45a641`, SDK content
`3008315d40f5785226ecb26aee9a746ddc7fe8513d1ac895e7f4ce77eb057a79`, portable policy
`602e7a036e8ae2ed064f342121b363dfbe90bf8b0059ad9887297a7f0c8b63d0`, publisher signature (SHA-256 `a15eb945...e50b`) verified by
`tools/check_ci_pins.py` against the pinned key. The producer's
[acceptance record](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#first-automated-dev-sdk-preview-s4-2026-11-18)
states that the release intends no SDK source/ABI/policy change from `.4`; manifest, native policy, recipe and lock formats are unchanged. Other hosts'
SDK pins are unchanged. Hosted suite counts on both Ubuntu legs are recorded after the pull request's `CI gate` and the `main` push run, not inferred here.

## Linux loader-repair SDK adoption (2026-11-10)

Producer promotion precedes this CI pin change. Public Linux/x86_64 Dev SDK
[`v0.0.1-preview.20261110.4`](https://github.com/webos21/crt/releases/tag/v0.0.1-preview.20261110.4),
clean CRT `448fa32349ae697f589f0ad8fc60cfdf7a7e195a`, replaces the `.3` CI input:
manifest `983dbcf143b1fe227bf519f07ec153ce5baf50e190382222995770affe43b2c3`,
SDK content `22107183e5127d44e979f328fa78aaf2a436db802aa9f8821a864a39d492ca81`,
portable policy `369dae4fbe6c220a5f451431b2bbc76de947a7d618184abe0520424c4db84cfb`.
[CRT acceptance](https://github.com/webos21/crt/blob/main/docs/acceptance/sdk_split_acceptance.md#linux-loader-compatibility-repair-2026-11-10)
owns the TLSDESC/loader and CRT-thread destructor fixes; manifest, native policy,
recipe and lock formats are unchanged. Older GD-TLS objects must be rebuilt;
GNU aliases and undefined-import suppression are not adopted. External LLVM 21
is the exercised compiler. No default/project lock is migrated.

Local CLI `65b20c4` self-build and 913/221/114/142 checks pass on the immutable
candidate. The unchanged published Linux CLI consumes the actual public `.4`
bytes: 14/14 isolated install/verify/C/C++ first-build checks, including a
shared-library project's same test executable on glibc 2.43 and pinned 2.39.
No replacement CLI executable is published. Both Ubuntu 24.04 and 26.04 now pass as
required CI configurations with this same SDK pin; their completed hosted
qualification is recorded in [CI acceptance](acceptance/ci_acceptance.md#linux-loader-repair-sdk-adoption-2026-11-10),
not inferred from configuration. macOS/Windows SDK pins and the original `.3`
record remain unchanged; Linux/aarch64 and universal glibc support are not claimed.

## Published Windows/x64 CLI Preview (2026-11-10)

CLI product/test source `a55c0d0`, producer review `8e89ee1`, and the unchanged public
Windows Dev SDK from CRT `b31276a` are exercised by [the release record](acceptance/preview_acceptance.md#windowsx64-cli-preview-release-2026-11-10).
The existing SDK/manifest/policy pins below are preserved. Restricted redirect policy and
real GitHub SDK acquisition now have native Windows/x64 evidence; the published
[`v0.1.0-preview.20261110.windows-x86_64.1`](https://github.com/webos21/crt-cli/releases/tag/v0.1.0-preview.20261110.windows-x86_64.1) package carries executable `8a2e854ec33d9e78c4f8c72ed64e928f036a34af62bf31a66016c6ab982cd39b`.
No SDK/API/ABI, recipe, host-tools, source-format or lock version changes. No default/root
lock migration. Explicit caller CA/digest trust remains unauthenticated at publisher level.
This host record supersedes the earlier missing redirect/package gate for its exact inputs;
Windows/arm64 and wider profile/update workflows remain separate.

## Published Linux/aarch64 Dev SDK Adoption (2026-11-10)

The producer's public prerelease [v0.0.1-preview.20261110.linux.arm64.2](https://github.com/webos21/crt/releases/tag/v0.0.1-preview.20261110.linux.arm64.2) (source
`e6a94ab9e69b05497b3804328971d24d6071a53d`, manifest pin `ba77b26edfa0413df5e8c17309506d7ae6ecf134ae7e9908e3742bc562067be3`, SDK content `cd2ab657615c0fa52a1804f301a57dfa21b1067e3e5ed5a9f9a07d86ae050cc6`)
is consumed by a CLI (`ae5f2b21...c543`, 23,162,944 bytes) that this SDK built from `5d148ba` (cold 21/0, warm 0/21; native 913, archive 221, SDK-store 114, port-recipe 142) in the
[Linux/aarch64 record](acceptance/preview_acceptance.md#linuxaarch64-public-sdk-promotion-and-consumer-adoption-2026-11-10): 30/30 over the actual public bytes. The release includes the Linux loader/TLS repair; glibc 2.43 is the
only exercised loader here. Native policy 1, install metadata 1, project lock 1 and recipe schema 1 are unchanged. That executable is not committed.
The separately published Linux/aarch64 CLI Preview and its 54-case redirect and
27-check sandboxed-package follow-up are recorded below. Other glibc versions,
Full SDKs and production/default-lock adoption remain separate.

## Linux/aarch64 CLI Preview (2026-11-11)

[`v0.1.0-preview.20261111.linux-arm64.1`](https://github.com/webos21/crt-cli/releases/tag/v0.1.0-preview.20261111.linux-arm64.1) (tag target `6a008856d4a92fafbea1221b0f6c88a4559ccc29`, executable `9fbef825...e1db`)
was built by the producer's Linux contract replay with the published SDK `v0.0.1-preview.20261110.linux.arm64.2` alone (manifest pin `ba77b26e...67be3`, content `cd2ab657...0cc6`) and run as the extracted package against the real
GitHub delivery host. The exercised combination is this CLI, that SDK, Ubuntu 26.04 glibc 2.43 and LLVM 21.1.8. Native policy 1, install metadata 1, project lock 1 and recipe schema 1 are unchanged; no default/root lock migration;
publisher authentication stays `not_verified`. The restricted-redirect replay (54/54) and a sandboxed package run (27/27) were added the same day. Record: [Linux/aarch64 CLI Preview](acceptance/preview_acceptance.md#linuxaarch64-cli-preview-release-2026-11-11).

## Published Windows/x64 Host-tools Adoption (2026-11-19)

The public, signed [Windows/x86_64 host-tools Preview](https://github.com/webos21/crt/releases/tag/v0.1.0-hosttools.20261119.windows-x86_64.1) (archive `bd65a2b8d1a5b7865110233bb47a1d13ea56724ad76593333cc349bb0980a210`, manifest pin
`cd6cb75e91b8f9202cda82876de9898e19fb4aeb01be981ebcfde9eabb7b7e00`) is consumed natively: the published `crt-cli` Preview passes the D1 fail-closed controls 32/32 and verifies the archive signature with `fetch --publisher-key --signature`; a CLI built from `c79d57c` by the public Dev SDK
passes the five port suites and a real `port build zlib` with the exact bundle ([record](acceptance/host_environment_acceptance.md#windowsx64-published-host-tools-consumer-replay-2026-11-19)). Host-tools format 1, `promotion: preview`, native policy 1, project lock 1 and recipe schema 1
are unchanged. No private DLL is shipped, so that gate stays open; Windows/arm64, macOS and the CI pin are separate, and no default pin or STATUS changed.

## Published Windows Dev SDK Adoption (2026-11-10)

The producer's public prerelease [v0.0.1-preview.20261110.windows.1](https://github.com/webos21/crt/releases/tag/v0.0.1-preview.20261110.windows.1) (source
`b31276a6acccf0a89731f7bb0aecbdcdc9b45cda`, manifest pin `b0fca4c81d29b8eee28e0d9fb7d6e26950b094a8be4f2c091e43922366a46976`, SDK content `5bb55372ec10e3cfa24c84de981a7130f56aeb57ef0d43d5da22a65036dec7ef`) is
consumed by the committed `bin/win-x64/crt-cli.exe` (`3e8c0491d2e385bbaba5c0e8bd63eeac3896f498fed762ecab4370ecf277bd90`, built from `9a5272d`) in the
[Windows record](acceptance/preview_acceptance.md#windows-public-sdk-promotion-and-consumer-adoption-2026-11-10): 31/31 over the actual public bytes. Native policy 1, install metadata 1,
project lock 1 and recipe schema 1 are unchanged. Automatic GitHub acquisition (redirect policy), a packaged CLI archive, Authenticode signing, Windows/arm64 and production/default-lock
adoption remain separate; the Linux and macOS records keep their own exact tested inputs.

## Published Linux Dev SDK Adoption (2026-11-10)

**Promoted producer; adopted for scoped manual-install consumers.** Public
[SDK `v0.0.1-preview.20261110.3`](https://github.com/webos21/crt/releases/tag/v0.0.1-preview.20261110.3)
retains clean CRT `0ab8f8cfbbde19e14dd5861ba176fb8881e06182`, manifest
`d4211d3298a764ff22f6e262073f834bbb36cb5d07c22e1ecb10f7f83f8fca60`,
SDK content `36623957...5a2b3f` and policy `90b3bb59...5e4e30`. Source/qualification
and notice-assembly checkpoints are public at CRT `1326902` / CLI `3b9a8ed`;
trust review is CRT `64dd3e6`, with publisher authentication `not_verified`.
All SDK/profile/policy/recipe/project-lock formats and ABI remain unchanged.

[Public-byte consumer evidence](acceptance/preview_acceptance.md#public-sdk-promotion-and-consumer-adoption-2026-11-10)
passes 12/12 checks on the same qualified CLI `6ba046e5...1dab2`: native pinned
install/verify and C/C++ installed-SDK first build/test/run/cache with exact
project pins. Producer public downloads match the original six collected files.
Root/default locks and committed binaries remain unchanged. The 2026-11-10 CLI
increment adds an opt-in restricted redirect policy (default remains refusal) and
[reproduces GitHub acquisition](acceptance/preview_acceptance.md#restricted-https-redirects-and-github-acquisition-2026-11-10)
on Linux/x86_64 only; macOS/Windows are untested and the exercised CLI executable
differs from the `6ba046e5...1dab2` candidate. Manual verified download plus
native local install remains qualified. General default trust,
CLI binary release, wider hosts and the unqualified C shared SDK mode remain separate.

## Linux Preview Input Rehearsal (2026-11-10)

**Local technical combination selected; unpromoted.** CRT
`0ab8f8cfbbde19e14dd5861ba176fb8881e06182` produces the clean Release Dev SDK
`v0.0.1-preview.20261110.3` and independent host tools. CLI product source remains
`024de89d2a3e6dfbfe8b01db77262d091e2c13a7` (normalized snapshot `dcc24945...50d4e5`).
[Preview acceptance](acceptance/preview_acceptance.md#linux-local-candidate-2026-11-10)
owns exact SDK/archive/policy/bundle/CLI/resource hashes and final native evidence.
The source-asset fixtures now match the producer fixes; SDK/native-policy/recipe/
project-lock formats and public ABI are unchanged. The CLI resource assembler's
identified working-tree delta includes xz/liblzma notices and its own license in
existing bootstrap-resources 1, with four focused packaging fixtures.

This selects an exercised local combination, without updating root/default or
production locks. The publisher/trust/promotion decision and source publication
remain open. Linux C shared SDK-provider mode stays unqualified under CRT 6.4;
other hosts need their own final-package replay. Earlier D2/D3 combinations keep
their original identities and scope; Full/D4/self-upgrade are not implied.

## D3 Bounded Adapter Adoption (2026-11-09)

**Adopted technical contract, unpromoted artifacts.** Reviewed producer CRT
`dfb83c4` and consumer CLI `8ad11dd95d09c416c62ddf4ea6d393e4f7c5279f` plus the
review-metadata/regression delta (normalized product/test fingerprint
`dcc249452758589253093f21ed48f98fbf65f94bdfb0d9d00e4362e73550d4e5`).
CRT's [explicit producer approval](https://github.com/webos21/crt/blob/90989acc52406bc036789f2f80b06bfb4c184473/docs/acceptance/sdk_split_acceptance.md#d3-adapter-contract-approval-2026-11-09)
(CRT `90989acc52406bc036789f2f80b06bfb4c184473`) accepts the existing digest-keyed zlib roles/fields, native per-host policy,
key/store and provider/lock boundaries. CLI adopts `crt_review: approved` for
new publications. Recipe schema 1, SDK/native compiler policy, host-tools format
1, project lock 1 and experimental item format 0 are unchanged.

The [focused Linux regression](acceptance/sdk_install_acceptance.md#d3-review-metadata-and-existing-item-reuse-2026-11-09)
builds the new CLI against the retained developer SDK/provider/bundle and proves
key equality plus actual reuse of original pending items and project pins.
Old item manifests keep their pending marker and digest. No SDK/provider/runtime,
executor, key/audit policy, repository lock, committed binary or artifact is
replaced. Linux's dirty replay inputs are not promoted to clean release inputs.

The [Linux common-change](acceptance/sdk_install_acceptance.md#linux-d3-common-change-replay-and-macos-handoff-2026-11-09),
[macOS affected-change](acceptance/sdk_install_acceptance.md#macos-d3-common-change-closure-replay-2026-11-09)
and [Windows/x64 implementation](acceptance/sdk_install_acceptance.md#source-port-d3-windowsx64-implementation-and-replay-2026-11-09)
records qualify their exact retained combinations. This closes bounded D3;
unchanged host execution proof is reused, not relabeled as a fresh three-host
run of the metadata-only binary. Windows/arm64 D3, Linux C shared SDK-provider
policy (CRT 6.4), D4, Full installation, production pinning and public delivery
remain separate. Dev SDK + CLI Preview input qualification is the next focus.

## D3 Common-change Replay on macOS/arm64 (2026-11-09)

Reviewed CRT `2fdce21d687936c313a3a5990d7acdc3ab824c54` / CLI `938518c4b3bb2c887e921af602082b46ac9be5b4`.
The product/test snapshot is exactly Linux's `22720f7d...bee16` baseline from `2ae74d4`. The
[native macOS continuation](acceptance/sdk_install_acceptance.md#macos-d3-common-change-closure-replay-2026-11-09) passes
29/29 gates against the unchanged clean rehearsal.7 SDK (`02e67f3e...c999b`) and provider (`912094d0...e189`), not Linux's
dirty developer inputs. Source-hidden self-build, SDK-free checks, six D3 suites, 921 native checks, actual store use,
key/cache/inventory checks and observed port/SDK provider maps qualify the exact new executable `929f7291...114175`.

No product/recipe/SDK or shared-format change is adopted here. The unchanged macOS key and new host-only replay
receipts are technical evidence for the pending review, not final approval, binary publication or consumer-lock migration.
Windows/x64 keeps its exact unchanged baseline; Windows/arm64 D3 and Linux's unendorsed C shared SDK mode remain separate.

## D3 closure review and affected-host handoff (2026-11-09)

At the owner's request, review CRT `21b9d0e` / CLI `2ae74d4` without
relabeling the earlier three-host technical records. The zlib recipe/test
pins match the producer and the compiled adapter. Review topics are host/target
dependency roles, supported field subset, generated-Makefile workaround,
OS layout/environment/make arguments, binary audit, provider/lock boundaries
and the documented packaged-oracle differences. SDK/recipe/runtime formats
and bytes are not changed by documentation cleanup.

`crt_review` remains pending. `adapter_json` excludes review metadata and
`port_key_inputs` includes the declared executor environment/make policy;
recording approval alone must not invalidate an item. Actual policy changes
need new keys and affected-host evidence. The [Linux affected-delta replay](acceptance/sdk_install_acceptance.md#linux-d3-common-change-replay-and-macos-handoff-2026-11-09)
passes at its retained dirty developer inputs; the [matching native macOS delta also passes](acceptance/sdk_install_acceptance.md#macos-d3-common-change-closure-replay-2026-11-09)
on its own identified clean SDK. The historical Linux SDK C shared control's host libz mapping is
explicitly unendorsed and remains a producer-policy review item. Existing final
Windows/x64 evidence is reused only for unchanged inputs. Windows/arm64 D3,
Full installation and public release/promotion remain separate gates.

The [development handoff](guides/development.md#d3-common-change-closure-and-native-handoff)
and producer acceptance own exact replay inputs/results. This paragraph is a
review plan, not final producer approval or a fresh three-host run.

## D3 Windows/x64 Adapter Implementation (2026-11-09)

Reviewed producer `ff6b9e2` and CLI `3db09d7` plus the Windows delta. The unchanged
clean rehearsal.10 SDK from CRT `05b5678` and native policy
`5b1ad5ba0465268a8485035f92066b19e0df9942458c212804cd7121366d29d1`
are exercised with independently pinned CRT host tools. [Native evidence](acceptance/sdk_install_acceptance.md#source-port-d3-windowsx64-implementation-and-replay-2026-11-09)
binds final source/binary/receipt hashes and passes executor, PE/store, provider/lock and oracle cases.
Windows layout and import-library key inputs are CLI adapter policy; recipe schema 1,
native policy 1, host-tools 1 and project lock 1 are unchanged. No producer artifact
promotion or consumer root-lock migration occurs. The Windows/x64 binary is refreshed.
Formal table approval, common-change replay on other hosts and Windows/arm64 remain open.
This local result supersedes the missing-capability boundary below for its tested inputs only.

## D3 Replay Boundary on Windows/x64 (2026-11-09)

Reviewed CRT `a62d5e2d3a17ed0984e659552413a6d044330f6c` and CLI
`4936df5e2abae90e84cd3a52d452b7a9bb612329`. The producer delta since the clean
rehearsal.10 SDK's `05b56788501b02f71a8b8084cc4041effa1475a9` is documentation only;
that public SDK is reused with policy `5b1ad5ba0465268a8485035f92066b19e0df9942458c212804cd7121366d29d1`.
The [Windows record](acceptance/sdk_install_acceptance.md#source-port-d3-replay-windowsx64-2026-11-09)
binds the identical macOS product inventory, corrected Windows-only test fixtures, actual CLI image,
independent CRT host tools, common regression passes and retained input-enabled D3 failures.

No SDK, native policy 1, recipe schema 1, host-tools 1, project lock 1 or product code changes.
The producer Windows replay guards now admit JSON recipe data and the private store-lock helper;
they do not add a runtime capability. The Windows executor, adapter layout and PE port audit remain
unsupported: this records a negative D3 result, not a compatible Windows source-port combination.
Formal table approval, promotion, root locks/defaults, committed binaries and STATUS remain unchanged.

## D3 Source-port Adapter on macOS/arm64 (2026-11-09)

CRT `2f4103d97880d5a51c474ef7b65fe810186c49de` produced a clean local Dev SDK `v0.0.1-rehearsal.7`, content
`02e67f3ef8e8eef48f4497c1f5f5ad938e2fdc98ff143fd6cdf849b46fec999b`, with portable provider
`912094d0016e8d1a8a6c116e1b257867cfc2f284b148de8d5b419f4d6c97e189`.
CLI `1427da0` plus the macOS delta is qualified by the
[native D3 record](acceptance/sdk_install_acceptance.md#source-port-d3-replay-macosarm64-2026-11-09), including exact source/executable and
independent host-tools pins, actual static/shared consumption and the reference-driver differences.

The CLI-owned experimental adapter/store policy now includes Mach-O layouts/audit and macOS OS-SDK metadata in the
key. Linux key serialization and recipe schema 1, native compiler policy 1, host-tools format 1 and project lock 1 are
unchanged. This is local native macOS adoption, not approval of arbitrary future dylibs or a new release. Formal CRT
adapter-table approval remains pending; no producer promotion, consumer root lock/default change, Windows D3 acceptance
or current-delta Linux replay is implied. The earlier Linux records keep their exact tested inputs.

## Windows/x64 Concurrent-install Fix (2026-11-06)

Reviewed CRT `05b5678` (libunwind recipe patch; no SDK format, asset schema or CLI source change) and CLI `ea9b8cd`. The
[record](acceptance/sdk_install_acceptance.md#windowsx64-concurrent-install-sigsegv-fix-2026-11-06) replays the installer, selection, first-build and HTTPS drivers with a CLI self-built against
SDK `v0.0.1-rehearsal.10` (content `b984ec30b4b2...`): 101/101 x3, 68/68, 86/86, 74/74. The previously open Windows/x64 concurrent-install crash is closed by the
root-cause fix; Windows/arm64, a published asset, official trust and promotion remain untouched, and the earlier rehearsal.8 records keep their own scope.

## Windows/arm64 Selection, First Build and HTTPS Replay (2026-11-06)

Reviewed CRT `a00c6be` (host-tools and documentation only since `0631131`) and CLI `160a4a6`. The
[Windows/arm64 record](acceptance/sdk_install_acceptance.md#selection-first-build-and-pinned-https-replay-windowsarm64-2026-11-06) replays the Linux, macOS and Windows/x64 receipt, selection, first-build and pinned-HTTPS
increments against the **existing** rehearsal.7 SDK of CRT `0631131` (content `c4b352012b426c60e2d4d666febf565e17239f8f534714e7b67d89430f051233`, manifest without top-level `format`). No format, producer asset or SDK
byte changes. Installer/receipt driver 101/101, selection 68/68, first build 86/86 and HTTPS 74/74 pass on this native combination; the proven combination is that SDK with the CLI executable `d855f092...0582`. The
Windows/x64 concurrent-install crash is neither fixed nor closed (15 of 15 repeated concurrent installs pass here, as supporting evidence only), and Full-stage metadata, official trust, promotion and STATUS remain untouched.

## Windows/x64 Selection, First Build and HTTPS Replay (2026-11-06)

Reviewed CRT `4db4c85` (host-tools and documentation only since `436b4f2`) and CLI `ea9b8cd`. The
[Windows/x64 record](acceptance/sdk_install_acceptance.md#selection-first-build-and-pinned-https-replay-windowsx64-2026-11-06) replays the macOS/Linux selection,
first-build and pinned-HTTPS increments against the **existing** rehearsal.8 SDK of CRT `436b4f2` (content
`e80fa143094eae0338716e0d1419bda07ea455ceadc21e0309c7e88622487159`, manifest without top-level `format`). No format,
producer asset or SDK byte changes. Selection 68/68, first build 86/86, HTTPS 74/74 and the installer/receipt driver 101/101 pass on this
native combination; the proven combination is that SDK with the CLI executable `01bfa8c7...1e37`. A DLL planted in the caller's working
directory shadows the shared runtime on Windows; that is documented, not defended. The concurrent-install crash is neither fixed nor closed
(one passing run), and Windows/arm64 receipt/selection/first-build/acquisition, official trust, promotion and STATUS remain untouched.

## macOS Private-dylib Host-tools Replay (2026-11-06)

Reviewed CRT `82466be` plus the retained assembler/runtime-alias delta and CLI
`1dc3c03` plus the preceding macOS workflow correction. The executable remains
`94ddda0e...9ea8d`; no further consumer product change is needed. The
[native consumer evidence](acceptance/host_environment_acceptance.md#macosarm64-private-dylib-host-tools-replay-2026-11-06)
and [producer fixture](https://github.com/webos21/crt/blob/main/docs/acceptance/host_tools_acceptance.md#macosarm64-private-dylib-closure-replay-2026-11-06)
bind a real shared-AWK closure to manifest
`1e71a84593d220cbe09d62932c7d446073a5dc8f5bc7313128142aaa9c2301e8`.

Existing host-tools format 1 covers the three private dylibs and six internal
runtime links needed by copied executable aliases. Relative private load names
and the declared OS boundary are producer requirements; CLI's existing pinned
inventory and clean child environment enforce the consumer boundary. This is
local macOS/arm64 fixture adoption, not promotion of the modified SDK view,
every future dynamic bundle or Windows private-DLL acceptance. Static bundle
payload is unchanged. No SDK/default/lock/trust/binary/STATUS adoption occurs.

## macOS Selection, First Build and HTTPS Replay (2026-11-06)

Reviewed CRT `82466be582e57c8770a6816f1c6b9ed0bf819f76` and the CLI
increments `8788b59`, `4f55a52`, `1dc3c03`. The
[macOS/arm64 replay](acceptance/sdk_install_acceptance.md#selection-first-build-and-pinned-https-replay-macosarm64-2026-11-06)
uses clean CRT `784389b` Dev, content
`72d1b37593abb2f5dd9d58a8338f44191b0b2023d6cbf2621cf7cd688ce80b4c`,
and its unchanged original rehearsal.6 archive/contract/manifest. It owns exact
before/after source and CLI identities, affected native cases and retained failures.

The local consumer correction accepts the actual release envelope, which has
no required top-level `format`; **archive `install.format` is 1** and remains
validated. This aligns with existing producer assets without changing source,
receipt, portable-provider, SDK or project-lock formats. No runtime/PAL or SDK
bytes change. Selection, first-build and pinned acquisition are exercised on
this exact native developer combination, not a promoted/default pin.
Earlier Linux records retain their fixture/binary scope; the correction needs
original-producer-asset replay there and on Windows. Windows concurrency/DLL,
broader profiles, official trust and production promotion remain open.
No committed binary, default, root lock, release or STATUS is refreshed.

## Explicit Pinned HTTPS Source Adoption (2026-11-06)

Reviewed CRT `6e064f2cc2ff84b5507d7be8000668c730dfe73a` and CLI
`4f55a52bd75660b4c8d2543da58da6337efd45de`. CLI owns the implemented
`crt-cli.sdk-source`, format 0, acquisition transaction and project integration.
CRT still owns release/install metadata format 1, portable compiler policy,
SDK content/provenance and technical qualification. Existing assets/fields
supply the metadata/archive/contract handoff; no producer schema changes.

The source file explicitly pins HTTPS URLs, CA bytes, manifest size/digest,
SDK content/version and portable-contract digest. Cold acquisition applies the
existing fetch TLS/size/digest checks and local release installer. Verified
installed-identity reuse does not fetch/reverify remote metadata; it compares
caller-trusted SDK/contract pins with the installed receipt and actual payload.
The source is optional local input, never a moving default or publisher key.
Project-lock/build-result formats are unchanged; source input hashes and
transport evidence live in acquisition output rather than changing existing
SDK/tool selection keys.

[Linux consumer evidence](acceptance/sdk_install_acceptance.md#pinned-https-sdk-acquisition-linuxx86_64-2026-11-06)
uses the retained dirty developer SDK/release fixture and disposable local TLS
trust. This qualifies that exact native technical combination, not an official
public release, default trust policy or another-host support claim. Producer
promotion precedes future production adoption; Windows concurrency/DLL and
macOS/Windows first-build/acquisition replay remain open.

## Installed SDK First-build Binding (2026-11-06)

Reviewed producer `c9e6aa9ecb73c85c73ba32761b2715d0b09fbe71` and CLI base
`8788b59a77841537033915b34bbbf3c9a013b906`. CLI owns first-build input
selection and success-only project binding; the SDK still owns all compiler,
startup and link policy. Existing manifest/provider/receipt/project-lock and
build-result formats are retained. A bound or incomplete project requires
explicit configure for selection changes; no automatic lock migration occurs.

The [Linux first-build evidence](acceptance/sdk_install_acceptance.md#first-build-without-configure-linuxx86_64-2026-11-06)
uses the retained explicitly dirty Dev fixture with unchanged provider/SDK pins,
a fresh CLI and isolated new/build/test/run consumers. It is local technical
adoption, not production trust/promotion or another-host qualification. Pure C
shared policy in that retained provider emits static inputs; actual C++ shared
and C static results are recorded separately. CRT tracks the policy audit.
Remote acquisition and native macOS/Windows first-build replay remain open;
existing Windows concurrency/DLL gates are unchanged.

## Installed SDK Full-identity Selection Review (2026-11-05)

Reviewed CRT `d856a009358dcf6391c89ee0af7390b54db2419b` and CLI base
`483e76d846808aa3391b329908c4b5883c815c66`. The consumer matcher now checks
all supplied content-reference digits, including those beyond the store's
12-digit directory suffix. This corrects existing selection semantics without
changing receipt/provider/install-metadata/project-lock formats or requiring
new producer artifacts. CRT owns SDK identity/portable policy; CLI owns exact
selection and lock preservation.

The [Linux collision slice](acceptance/sdk_install_acceptance.md#installed-sdk-selection-and-search-path-collisions-linuxx86_64-2026-11-05)
uses the same explicitly dirty, unpromoted receipt developer fixture, with a
fresh CLI and bounded SDK-only/consumer checks. It records exact source/binary/
SDK/tool identities and synthetic resolver-fixture scope. No new combination
is claimed compatible on macOS/Windows until affected-host replay. Windows
concurrency/receipt/DLL gates retain their existing open scope. No production
pin, default, lock, committed binary, trust root or public artifact is changed.

## Installation Receipt Windows/x64 Scoped Replay (2026-11-05)

Reviewed CRT `dc62e8db883ad0218b32c442915d7d76fe7f5b5e` and CLI
`51f1dc092444b529cbddb01785727f8dbe9ff0b8`. The
[bounded consumer evidence](acceptance/sdk_install_acceptance.md#installation-receipts-and-explicit-repair-windowsx64-2026-11-05)
uses clean CRT `436b4f2` Dev, original rehearsal.8 release inputs and installed
identity `e80fa143094eae0338716e0d1419bda07ea455ceadc21e0309c7e88622487159`.
Its product/test snapshot matches receipt implementation `502992e` and the
Linux/macOS increment. Receipt format 1, pin enforcement, explicit repair and
real Windows symlink refusal pass on this combination. Producer/native-policy/
install-metadata/project-lock formats and SDK bytes remain unchanged.

This is **not full Windows adoption/acceptance**: the first concurrent installer
crashes natively; a passing continuation does not erase it. Exact inputs,
partial/passing results and the reporting-only checker fix live in acceptance.
Native crash investigation and Windows/arm64 receipt replay remain open. No
production/default pin, committed binary, lock, trust or STATUS is refreshed.

## Installation Receipt macOS Replay Adoption (2026-11-05)

Reviewed producer handoff CRT `c3daf0888882a70883b713b38728c8e54d8a8f9d`
and CLI implementation `502992e76e58f271114dc4abf97930cd5979d17d`.
The [macOS/arm64 consumer replay](acceptance/sdk_install_acceptance.md#installation-receipts-and-explicit-repair-macosarm64-2026-11-05)
uses the retained clean `784389b` Development SDK, content
`72d1b37593abb2f5dd9d58a8338f44191b0b2023d6cbf2621cf7cd688ce80b4c`,
and its original `v0.0.1-rehearsal.6` archive/portable contract/manifest.
It owns the exact tested binary and input hashes, SDK-only build, store tests
and isolated receipt/repair/project evidence. The product/test source snapshot
is identical to the Linux increment below; the SDK/runtime combination differs.

This adopts CLI-owned receipt format 1 and explicit repair on this recorded
native combination, without changing producer/native-provider/install-metadata/
project-lock formats or SDK bytes. It is not a current-HEAD runtime rebuild,
a five-pair receipt qualification, artifact promotion or a default SDK/CLI pin.
Native Windows receipt replay remains open. Committed binaries, root locks,
default selection, trust roots and STATUS are unchanged.

## Installation Receipt Local Adoption (2026-11-05)

Reviewed the producer planning baseline `6f2892d` and CLI `4aa9a81`.
The [producer handoff](https://github.com/webos21/crt/blob/main/docs/design/sdk_development_contract.md#installation-time-contract-pin-handoff-crt-31)
reuses existing install metadata and referenced portable-contract assets.
CLI owns the implemented local `crt-cli.sdk-install-receipt`, format 1,
required-presence/digest enforcement and explicit `sdk repair` lifecycle.
SDK/native-provider/install-metadata/project-lock formats and SDK identities
are unchanged; `receipt_stored` is an additive install/repair result field.

The uncommitted product/test source snapshot is
`e380f275fffe299fcb6ab1fde1bea641e44ace9ef55c230554f51ed148f08694`;
tested binary `68f0535d03ec40d1ea719c8f9f214a1a884c7afeec30eff10bc0bc135cb553a7`.
[Consumer acceptance](acceptance/sdk_install_acceptance.md#installation-receipts-and-explicit-repair-linuxx86_64-2026-11-05)
records the exact copied dirty-local SDK/provider and labeled archive/manifest
fixture, native/store checks and isolated transaction/project proof. This is a
bounded Linux developer combination, not a promoted SDK or a new common native
matrix. Earlier clean Stage 2 runs retain their original artifact identities.

New clients refuse missing/untrusted legacy receipts for store-based adoption;
explicit repair requires the original archive and independently pinned release
manifest, never a hash inferred from current contract bytes. Known pins cannot
change or be downgraded; receipt-marked no-contract installs can gain the first
verified contract. Handoff roots and explicitly pinned external policy remain
explicit developer choices. Older clients do not enforce this store policy and
are not qualified receipt readers. Unknown/malformed receipts fail closed.

The new metadata replacement/recovery delta has the subsequent
[macOS replay](#installation-receipt-macos-replay-adoption-2026-11-05);
native Windows replay remains open. The root SDK defaults, committed bin
snapshots, project locks, trust roots and production adoption are unchanged. No release/promotion or
STATUS refresh is performed by this implementation increment.

## First User Workflow Planning Review (2026-11-05)

The subsequent [receipt implementation](#installation-receipt-local-adoption-2026-11-05)
has its own scoped execution evidence; this planning review does not stand in
for that proof.

Reviewed producer CRT `433a7d65b34ee25d71eb9d7c96976c817f5936cd` and consumer
CLI `3978cedbefa2abda7c4cd0c11ca1649912d7943a` before this owner-approved
documentation update. CRT owns SDK/portable compiler/recipe policy and artifact
promotion; CLI owns store receipts, tool selection, first-build binding and
acquisition. The [producer policy](https://github.com/webos21/crt/blob/main/docs/design/sdk_development_contract.md#change-impact-and-first-user-workflow-adopted-2026-11-05)
and [consumer execution/gates](design/crt_cli.md#execution-priorities-adopted-2026-11-05)
retain D0-D7 IDs while removing general updates/self-upgrade and Full metadata
from the first-flow dependency chain. D3 can proceed against fixed contracts.

Local install and Stage 2 project/contract selection already have five native
records, including [Windows/x64](acceptance/sdk_install_acceptance.md#toolchain-contract-and-project-sdk-selection-replay-stage-2-windowsx64-2026-11-05).
Their original SDK/CLI revisions differ and remain unchanged. The latest
[stored-contract verify increment](acceptance/sdk_install_acceptance.md#sdk-verify-covers-the-stored-contract-linuxx86_64-2026-11-05)
has Linux developer/unit evidence only; no common-latest-HEAD qualification or
binary refresh is inferred. Native dev is the supported consumer profile;
broader app profiles and Full installation are separate increments.

The next contract work is preserving installation-time contract digest and
required-presence state, with explicit recovery for existing stores. Its wire
format has not been assigned by this plan. First-build configure and explicitly
pinned remote acquisition are likewise planned, not implemented commands or
new schema capabilities. Dev supplies zlib, so D3 must prove actual isolated
source-build/store consumption and define collisions with the supplied library.

No SDK install metadata, native-provider, project/lock or recipe schema, product
source, artifact pin or runtime combination is changed here. Explicit technical
handoffs remain allowed; approved official trust and actual producer promotion
precede default public acquisition and production consumer adoption. No release,
nightly automation, test execution or publication is claimed. Root README/STATUS
were explicitly synchronized; detailed evidence remains in acceptance.

## Technical Bootstrap Gates and Common Source Contract Review (2026-11-02)

Reviewed producer documentation/tool commit
[`1537a9183419f238d03d6307aa991fc3e0959a0e`](https://github.com/webos21/crt/commit/1537a9183419f238d03d6307aa991fc3e0959a0e)
against consumer baseline `8fca58af136cfc50efed196529e23cf9b6572629`.
The owner closes work-queue D0.5/D0.6 at the five existing native combinations,
matching producer 1.5/1.6. The
[consumer technical review](acceptance/bootstrap_acceptance.md#technical-bootstrap-gate-review-2026-11-02)
links the original per-host identities and scoped execution evidence. This is
not a new runtime combination, a common latest-revision matrix, complete D0/D1
acceptance, or selection of a production SDK/provider/CLI pin.

Accepted the producer's
[common source-stage naming contract](https://github.com/webos21/crt/blob/1537a9183419f238d03d6307aa991fc3e0959a0e/docs/design/sdk_development_contract.md#common-source-stage-assets-adopted-2026-11-02):
one `crt-<version>-<os>-<stage>-source.tar.xz`, with the same selected bytes and
recipe size/SHA-256 across target architectures. Binary SDK archives remain
architecture-specific. This is policy adoption, not an implemented resolver
change or a new source-asset lock. Old candidate names/hashes remain historical
identities; they are not overwritten or silently replaced.

The [producer comparison](https://github.com/webos21/crt/blob/1537a9183419f238d03d6307aa991fc3e0959a0e/docs/acceptance/release_qualification.md#source-asset-comparison-checkpoint-2026-11-02)
records different supplied baselines and preserved stale libc++abi patch state;
it does not establish the cause of the missing original collision pair.
Canonical-source/cache repair, common asset/recipe regeneration, affected
validation and final candidate selection remained CRT 1.7 / CLI D0.7 work at
that review; the later [candidate selection](#common-source-candidate-selection-2026-11-02)
closes those items with new affected-scope evidence.
Regenerated inputs do not inherit the old artifacts' runtime acceptance.
Promote producer artifacts before adopting production consumer pins. This
review changes no executable, SDK payload, schema, provider format or lock,
and grants no public-release approval. Original immutable baselines and all
previous exercised-combination records remain unchanged.

## Independent Host-tools Windows Replay (2026-11-03)

Reviewed CRT `9d8be12e27802b87e0bca61fa562a281b1c7319b` plus the local producer
fixes, committed as [`b6bf52be64047e718dc0f2870472a5ffece913f9`](https://github.com/webos21/crt/commit/b6bf52be64047e718dc0f2870472a5ffece913f9),
against CLI `0b40a7087e567e8b7bfae2aa880d9f4f2e1abdb3` plus Python fixture/doc
edits. Product input hash `2aa32f07ea920ee4405970f194ccdf1183608f3ba8675ca28e60e80920930155` is unchanged from the
Linux/macOS increment. SDK/provider/host-tools/resources formats remain their
existing experimental versions; no new command/schema or production lock.

**Local native Windows/x64 replay passes.** Selected SDK is Development/windows/
x86_64 `development`, producer/base/compile `9d8be12` **dirty=true**, manifest
`31bcc5d0b2874bda33c17198f0c391c588ad9be32b9a59bbd57cf6f6a194b421`, content `8c3e90fe4fcaeda0e00e9748d6e90ec671af251b469d56cbc188be963a6a7057` and provider
`fdb73e4c11389b1085d90e0ba94a96c0f6ac0d9c0a1616f201f7e01c68e9b38a`. Independent tools `513eab805ed0753b67d00939fd8b00e03a577f6f14cbe74b2ad4e3862691b1cf`,
resources `d0f25131acba0fdaead34606aeaf6abefe556fe513009299f3bd9419c2f58602` and CLI `a9d922ef71fb042a8b2ed7419db7da3d5b078700937b661f14dd63d4c1bb223c` bind
this exact combination, not the intermediate failed candidates or a release.

The [producer record](https://github.com/webos21/crt/blob/b6bf52be64047e718dc0f2870472a5ffece913f9/docs/acceptance/host_tools_acceptance.md#windowsx64-independent-bundle-replay-2026-11-03) owns C/C++/tool assembly, runtime repairs,
licenses and build checks. The [Windows consumer record](acceptance/host_environment_acceptance.md#windowsx64-independent-host-environment-replay-2026-11-03)
owns isolated native/bootstrap/imports, independent tools/resources, selected
SDK/project and package-CA HTTPS results. Original artifact provenance remains
dirty; the implementation commit is not substituted for the build identity.

Together with the original Linux/macOS records, this closes the bounded local
three-primary-host D1 increment. It is not production promotion, a new ARM
replay, interactive terminal/source-port acceptance, installer support or
official publisher trust. D2 is next in the queue. Preserve prior combinations,
design baselines, failed receipts, committed binaries/defaults and locks.

## Independent Host-tools macOS Replay (2026-11-03)

Reviewed committed producer
[`518953f4d9ecc48c1d082644414e0a409a5a49ad`](https://github.com/webos21/crt/commit/518953f4d9ecc48c1d082644414e0a409a5a49ad)
and consumer `095afbcde4b0501267520381b24ba8114315d89a`. The previously adopted
experimental host-tools/resource/native-provider format 1 and project formats
are unchanged. New edits are replay tooling/documentation, not an SDK ABI,
consumer command/schema or product implementation change.

**Local macOS/arm64 technical replay passes.** The build SDK remains the verified
clean `8db69f4` Development/macOS/aarch64 `v0.4.0-cli.20261101`, content
`a438a4a08bc0bec98d53ad95d3cbc196525d655428086088508a3df9ea0f2f16`, provider
`489ebea23e8531cfdd57cd3ba526a163f18c42616e9a856961af49ace673a21d`.
Clean `518953f` assembles new independently pinned host tools from that SDK's
C-only predecessor; this is not a fresh SDK build at the assembler revision.
Selected tool manifest
`0a81db3eacb89b54c106d8f57bfd5a0e6bb57a24977e124f583e7c81751f1160`, resource
manifest `e3ea7042fef2258120c1e4bb0a3766c36e6c733196ecb9e6ffd0943c97dfe689` and CLI
`3aec79f15ec1b86d8abb23a9406549d7057c8b9fdbc6a0308b095d18f7d8b898` bind this
combination, not another host's candidate or a newly promoted lock.

The [consumer record](acceptance/host_environment_acceptance.md#macosarm64-independent-host-environment-replay-2026-11-03)
owns product input reconciliation, isolated self-build/807 native checks,
previous-binary bootstrap, 31 tools/resource cases, explicit SDK selection,
32 packaged-CA HTTPS/signature cases and their limits. The producer's
[macOS record](https://github.com/webos21/crt/blob/9d8be12e27802b87e0bca61fa562a281b1c7319b/docs/acceptance/host_tools_acceptance.md#macosarm64-independent-bundle-replay-2026-11-03)
owns assembly/native binding/license evidence. No private dylib collision
scenario is claimed for the actual static-tool/libSystem-only closure.

Producer replay tooling and evidence are committed as
[`9d8be12e27802b87e0bca61fa562a281b1c7319b`](https://github.com/webos21/crt/commit/9d8be12e27802b87e0bca61fa562a281b1c7319b).
That commit records the existing execution; the tested SDK, assembler and
bundle identities above are unchanged, not relabeled as builds of this commit.

This extends the bounded Linux adoption to an identified macOS combination,
not complete D1, production promotion, installer/source-port support or release
trust. Windows/x64 must replay the new increment. Historical combinations and
failed receipts remain intact; committed binaries/defaults, original immutable
design baselines, production locks and STATUS are unchanged.

## Review Baseline, Not an Artifact Lock

The 2026-10-21 documentation review inspected these local pre-change revisions:

| Repository | Inspected revision |
| --- | --- |
| CRT | `a23a1732f982e7bd60ecc01a6704a9d40cd3adc9` |
| CRT-CLI | `a76d8ad9e8bcd69923f24e2d303197461e99ddf3` |
| CRT Studio | `d3793e3d22f423fe589551b0822a1fc3b6e9fb78` |

Both consumer repositories contain documentation only at those revisions.
Their original adopted design baseline remains CRT
`d21430ddeb59aea76cf6abd58c15a69f55cfda52`. Neither that design revision nor
this review snapshot identifies a downloaded/validated SDK or a runnable
CLI/Studio combination. Record later contract adoption explicitly; never
silently follow `main` as an artifact identity.

## Local Candidate Workflow Review (2026-10-28)

Reviewed CRT `3c7f43747872de099eb627c51a0376befb40506b` (plus its existing
uncommitted numbered TODO plan) and CLI
`5fcdc995d231fe2f9dbab4292000a81e0b4fce93` before this working-tree documentation
update. The original design/review revisions above remain unchanged. This
review defines a development workflow; these revisions are not SDK artifact
locks, a schema implementation or an exercised runtime combination.

CRT owns local Dev SDK production, public interfaces and technical verification;
CLI owns the independent consumer and this candidate/adoption record. The
[producer assembly evidence](https://github.com/webos21/crt/blob/3c7f43747872de099eb627c51a0376befb40506b/docs/acceptance/release_qualification.md)
and [SDK split evidence](https://github.com/webos21/crt/blob/3c7f43747872de099eb627c51a0376befb40506b/docs/acceptance/sdk_split_acceptance.md)
do not grant CLI D0/D1 acceptance. The producer's implemented Dev packaging
profile is distinct from the proposed general SDK development contract.

### Local Candidates and Promotion

A candidate can be built/verified locally without a public SDK release. One
authorized session may work on both repositories; follow the
[handoff procedure](guides/development.md#local-dev-sdk-candidate-loop).
The CLI consumes a copied/extracted SDK outside producer trees. Access to CRT
source/build results for diagnosis does not make them consumer build inputs.

Record an actual local experiment with the combination fields below and links
to [D0 case evidence](acceptance/bootstrap_acceptance.md#local-candidate-boundary),
explicitly identifying its local/unpromoted state. Development results may be
Pass/Fail/Not run for a bounded case; they do not silently enter the approved
combination or promoted-lock set. Capture changed artifacts under new identities
and preserve failed records. No candidate or CLI execution is selected by this
documentation update; the runtime ledger remains Not run.

SDK/CLI versions and publication times are independent. Before final consumer
lock adoption/public CLI delivery, validate/promote the producer, replay against
the actual promoted SDK and adopt that exact artifact identity. Local candidate
success does not validate a different merge/release artifact, nor authorize
publication. No new lock/schema version or local-install command is introduced.

### Product Planning Clarification (2026-10-28)

This checkpoint precedes the owner choices and native experiment below;
the [later record](#owner-decisions-and-linux-bootstrap-2026-10-28) supersedes
its pending-choice/runtime status without changing the original review baseline.

The same working-tree review adds early initial-layout decisions, a
single-executable distribution goal, CLI self-upgrade, scoped doctor and
project-specific SDK version/profile selection. The prior dynamic-bundle
default is replaced as a product goal, not invalidated as historical producer
evidence. Source/module directories may evolve while the public project/build
contract remains the same as generated projects.

| Planned surface | Owner and review boundary |
| --- | --- |
| CLI executable/resources | CLI; CRT supplies link/runtime contracts; native one-file and SDK-free HTTPS proof required |
| CLI upgrade/doctor | CLI; explicit self/environment/project scopes and verified candidate activation/recovery; no project-pin mutation |
| Project SDK binding/new | CLI; exact SDK/profile/target/capability/content identities, with producer artifact/ABI rules retained |
| Physical storage/acquisition | CLI decision pending: project-local versus shared immutable payload; new/install/first-build timing not selected |

The executable prefix and detailed data/launcher/helper policy also remain
[open decisions](design/crt_cli.md#10-decisions-for-the-first-implementation).
No new schema version, backend support or implemented command is assigned by
this plan. [Bootstrap](acceptance/bootstrap_acceptance.md) and
[lifecycle](acceptance/lifecycle_acceptance.md) criteria are future gates; all
runtime/adoption results remain Not run. Original pinned baselines above are
unchanged and this update selects no actual SDK/CLI artifact combination.

## Owner Decisions and Linux Bootstrap (2026-10-28)

The owner selected `crt-cli`, shared immutable SDK payloads with exact project
references, first-configure/build acquisition (source-only new), and one shipped
executable allowing OS dependencies/data/certificates/cache/previous versions/
temporary helpers but no permanent launcher. Storage/acquisition/updater are
still planned mechanisms, not capabilities inferred from this decision.

This is the retained CMake checkpoint, superseded for active development by
the native JSON builder record below.

Local experiment `linux-d0-20261028` is **Pass for native Linux D0 only** and
**not promoted**. Original evidence and artifact identities are owned by
[Linux bootstrap acceptance](acceptance/bootstrap_acceptance.md#linuxx86_64-d0-bootstrap-2026-10-28).
It consumes clean producer SDK `3741ea515f129483efa631c6d2663d27de9ebc62`, Dev
profile at the rehearsal version, with exact archive/content hashes in that
record. CLI execution uses the exported dirty source based on
`cfd27bb5c21f95c056cf4567216c03cd32f7d44f`, snapshot
`b07b2ed65ac4918a6a3ea56747a8ebbe7ef44d74975cc71cb92bace8883a9e7c`.
No clean-source compile or matching public-release version is inferred.

Implemented subset: help/version/doctor --bootstrap, CLI-owned bootstrap SDK
input/result format 1, and host-side experimental manifest/lock format 0.
These are not general SDK development-contract v1, native project resolution
or adopted stable lock formats. `crt.lock` remains unresolved; CMake consumes
an explicitly fingerprinted local SDK handoff. Inspector support is currently
native, known-clean Dev input only, not arbitrary Full/dirty/legacy profiles.

Two CTest suites, actual argument/contract/configure rejection cases,
source/SDK-hidden replay and bare-image import/mapping evidence pass. The
compiled input and program bytes are identified in the original receipts.
Executable authentication and actual CLI HTTPS are not verified; D1-07,
macOS/Windows replay, installer/new/updater and formal promotion/adoption remain
open. Older source-asset filename variants remain a producer promotion gate;
this experiment does not substitute a different asset under a recipe.

## Native Manifest/Driver Experiment (2026-10-28)

**Pass, native Linux/x86_64 only; unpromoted.** The owner superseded the initial
CMake/Python prototype with `crt.json`, internal compiler-driver modules and
C/C++ `src/main`/`src/test`. The native app/control/self-build path invokes LLVM
argv directly and has no Python/shell/CMake/Ninja prerequisite. SDK production
keeps its own existing tools; optional upstream configure/make ports are separate.

The earlier clean SDK exposed the getdents64 type defect. Producer fix
`64b447ba40ef339a65ca009adeda80530a83689c` is used by a fresh clean local Dev SDK
`v0.4.0-cli.20261028`, with separately hashed experimental native provider format 0.
CLI base is `cfd27bb` plus source export
`5c5416312a73e0d7b2f8eec7bd94ab00d4db5e971cea1919a4ac83f6cd9ffe66`.
Exact SDK/archive/provider/binary hashes, owner fix, commands, failed attempts,
429 native assertions, SDK/source-hidden replay and import/maps audit are in
[native bootstrap acceptance](acceptance/bootstrap_acceptance.md#native-json-builder-on-linuxx86_64-2026-10-28).
The hosted seed and native self-build yield identical bytes in this experiment.

Bounded new/configure/build/test/run now exist with explicit local inputs.
Format-0 JSON locks distinguish unresolved from local-experiment; no stable or
promoted root pin is adopted. Automatic acquisition/store installation, self-upgrade,
CLI HTTPS, complete host-tool runtime attestation and macOS/Windows replay remain
open. These are not SDK Build Contract v1 or general D5/D6 completion claims.

## Committed Source Checkpoint (2026-10-29)

The source commits for the native Linux experiment are now explicit:

| Role | Commit / meaning |
| --- | --- |
| CRT runtime and SDK build baseline | `64b447ba40ef339a65ca009adeda80530a83689c`; unchanged clean local Dev SDK |
| CRT exporter/contract documentation | `17de3510c37cdb07e3c5c98583b22ebe4e1463ec`; includes the runtime fix and experimental exporter |
| CLI implementation | `1270695ee8e1ab53b661c4540af859cb2463d840`; native modules, manifest/lock, tests and pinned dependency headers |

The [producer contract](https://github.com/webos21/crt/blob/17de3510c37cdb07e3c5c98583b22ebe4e1463ec/docs/design/sdk_development_contract.md#experimental-native-compiler-provider-2026-10-28)
and [exporter](https://github.com/webos21/crt/blob/17de3510c37cdb07e3c5c98583b22ebe4e1463ec/tools/export_cli_toolchain.py)
are reviewed at that immutable source revision. This supplements the original
`d21430d` design baseline; it does not replace historical provenance.
All 19 non-Markdown inputs in the original receipt match the CLI implementation
commit. The exporter bytes match its recorded SHA-256. Execution still belongs
to the 2026-10-28 exported source/candidate; no later clean-build replay, new SDK
identity or acceptance of a changed artifact is inferred from committing files.

Documentation cleanup follows the implementation commit. It preserves original
receipts, failed attempts and the unresolved repository lock. No new code was
needed in this consolidation; version/bootstrap doctor was checked again using
the byte-identical review executable. Complete macOS/Windows/lifecycle gates
remain open, and repository pushes do not promote or publish SDK/CLI releases.

## macOS Native Candidate Review (2026-10-29)

**Local D0 Pass, unpromoted.** Reviewed clean CRT SDK build baseline
`17de3510c37cdb07e3c5c98583b22ebe4e1463ec`, CLI
`0f14ed3bee6b6512a6969b6118dcbd82c1c564b7` plus its exact exported macOS patch,
and unchanged Studio `27548e1c6d29b5a63d7eb6adce8aaf47b2f5d807`.
The [native macOS record](acceptance/bootstrap_acceptance.md#native-json-builder-on-macosarm64-2026-10-29)
owns SDK/archive/provider/exporter/source and bare-binary hashes, 474 assertions,
actual OS isolation, imports/maps, failed attempts and limits. The older Linux
experiment and accepted input identities remain unchanged.

CRT owns the macOS provider's explicit vendor SDK and Bionic runtime/startup
flags; CLI owns native host/format inspection, POSIX process execution and the
local project binding. Provider format 0 adds a macOS target and host-bound
`external_os_sdk` field; existing SDK manifest/profile format 1 is unchanged.
The SDK's copied bytes are not modified. Any later provider or SDK requires a
new exact identity/pin; no promoted root lock is adopted here. The unresolved
repository request is now `*`, while resolved projects still pin the selected
version/content/tool identities and reject version mismatch.

The bootstrap result remains experimental format 1, with additive allocation-
ownership evidence; this is not general SDK Build Contract v1 or stable D6
automation. SDK-free help/version/doctor is exercised, not complete D1 HTTPS,
installer, package/updater or Studio integration. Windows replay and clean
producer promotion/consumer adoption remain open. No public release or
cross-repository merge/lock update is authorized by this local candidate.

## Contract Inventory

This is the original pinned review inventory. The implemented bootstrap-only
formats and current local result are identified above; they do not assign
versions/support to the full proposed command/job/project contracts below.

Versions below are independent. A proposed first version is not an implemented
schema, compatibility guarantee, or public release.

| Surface | Owner / consumer | Observed format or proposal | Required validation |
| --- | --- | --- | --- |
| SDK `manifest.json` | CRT / CLI, Studio | Existing `format: 1`; not a development-contract version | Exact SDK identity, stage/target/options, inventory and consumer fixture |
| Isolated-stage recipe | CRT / stage builder | Existing `schema_version: 2`; not a port recipe | Predecessor/stage/OS and source/build recipe checks |
| Port recipe and executor | CRT technical policy; CLI adapter / CLI | Existing JSON `schema_version: 1`; adapter/registry version not assigned | Pinned installed driver/recipe/tests/shims and actual zlib static/shared build/run |
| SDK development contract | CRT / CLI, Studio | Proposed v1 sidecar/extension; schema/path not implemented | Schema/negative fixtures plus SDK-only consumer compile/link/run and runtime audit |
| Independent Host Tools Bundle | CRT / CLI | Proposed; independent contract version not assigned | Native tool/alias/rootfs/DLL execution; reject incompatible target tools on the build host |
| CLI command/final JSON/job events | CLI / editors, Studio, automation | Bootstrap final envelope 1; bounded editor API 1; job events remain unavailable | [P0 contract](reference/bootstrap_contract.md#public-editor-api-version-1), versioned fixtures and native consumer evidence; separate future event stream |
| Public UI capabilities for Studio | CRT / Studio | Existing public APIs; no separate versioned "Studio UI Profile v1" | Exact SDK capabilities and native GUI/input/IME evidence in Studio |

Source observations are pinned to the reviewed CRT revision:
[manifest producer](https://github.com/webos21/crt/blob/a23a1732f982e7bd60ecc01a6704a9d40cd3adc9/tools/create_dist.py),
[stage schema](https://github.com/webos21/crt/blob/a23a1732f982e7bd60ecc01a6704a9d40cd3adc9/distribution/stage_recipe.schema.json),
[zlib recipe](https://github.com/webos21/crt/blob/a23a1732f982e7bd60ecc01a6704a9d40cd3adc9/porting/recipes/zlib.json).
Existing CRT acceptance does not automatically satisfy these new consumer gates.
When a candidate is selected, record its actual formats rather than assuming
that later artifacts retain these versions.

## Windows Native Candidate Review (2026-10-29)

**Local D0 Pass, unpromoted.** Clean CRT SDK build baseline `d054a665612fc6b0008e5de5bdc40eb85688a4c8` (detached worktree,
`v0.4.0-cli.20261029`, `crt-c-test` 166/166), CLI `265105a51e4a17767419c237e33a73f3936d6a53` plus the exact local Windows
delta (source fingerprint in the
[Windows record](acceptance/bootstrap_acceptance.md#native-json-builder-on-windowsx64-2026-10-29)), Studio unchanged. Provider
format 0 gains a `windows/x86_64` target with `.exe`/`.dll` artifacts and `external_os_sdk` set to the Windows SDK import-library
directory; SDK manifest/profile format 1 is unchanged and the SDK inventory order is now defined component-wise and
case-sensitively. CRT owns the Windows wrappers, startup and the provider; the CLI owns `posix_spawn` execution, the
native-child hint for external tools, per-child runtime `PATH` and the `sdk_consumer_option_sources` project key
(experimental format 0 addition). The changed CLI sources are **not** replayed on Linux/macOS; those records remain valid only
for their original sources. Open producer items (Unicode paths, per-library consumer options, `fread` cost, process groups)
are listed in the Windows record. No promoted combination is adopted.

## Linux/aarch64 Native Replay (2026-10-30)

**Pass, local/unpromoted Linux/aarch64**, CLI `50bda2e96ecb29d4100ac3496053fb02b384ca2d`.
First replay of this host pair. The Dev SDK was built natively from CRT
[`641b034`](https://github.com/webos21/crt/commit/641b0346a08914c80c1a51fae443795e3418c06d)
plus an uncommitted CRT working tree: the toolchain exporter accepts Linux/aarch64
and `include/fcntl.h` carries the arm64 `O_NOFOLLOW`/`O_DIRECTORY` values (the
x86_64 values disabled `O_NOFOLLOW`). The SDK is explicitly dirty and used with
`--allow-dirty-sdk`; patch, test-file, SDK, provider and binary identities are in
[Linux/aarch64 replay](acceptance/bootstrap_acceptance.md#linuxaarch64-native-replay-2026-10-30).
No CLI code changed. The CRT header change is only replayed here: Linux/x86_64,
macOS and Windows must replay it before any combination is approved, and the CRT
changes need producer review and a clean promoted SDK. The root lock stays unresolved.

## Windows/arm64 Native Replay (2026-10-30)

**Pass, local/unpromoted Windows/arm64**, CLI `ec187d5944160b9eaf8f3a9c124ce1fbdeec7aa6`.
First replay of this host pair. The Dev SDK was built natively from a clean CRT
[`67f9516`](https://github.com/webos21/crt/commit/67f951626b9e7164d93fd6510cc25290ff7744d3)
(version `v0.4.0-cli.20261030`, not a tag). That commit follows the Linux/aarch64 `fcntl.h` change and adds the
Windows/arm64 target to the toolchain exporter and replay driver; the replay itself ran with CRT
[`9a31667`](https://github.com/webos21/crt/commit/9a316671ebd372df44cb0fd20b7138d5231a1cd3), which also makes the
exporter's argv recorder freestanding. The provider and SDK profile formats are unchanged. No CLI code
changed. SDK, provider, source and binary identities are in
[Windows/arm64 replay](acceptance/bootstrap_acceptance.md#windowsarm64-native-replay-2026-10-30). Windows/x64 has not
replayed the CRT changes, so no Windows combination is approved; the CRT commits need producer review and a promoted
SDK. The root lock stays unresolved.

## Windows/arm64 Fetch, Unicode and Release-asset SDK (2026-10-31)

**Partial pass, local/unpromoted Windows/arm64.** CLI `f786f85` plus the uncommitted `fetch` command
(experimental; contract in [bootstrap_contract](reference/bootstrap_contract.md#commands-and-results)) replays against a
Development SDK **extracted from a locally collected ZIP** of clean CRT
[`1c3d120`](https://github.com/webos21/crt/commit/1c3d120422451c98e65bd6344177945d3f4f01f5), version `v0.4.0-rehearsal.20261030`
(no tag, nothing uploaded). The ZIP's two symlinks are file copies, so its inventory differs from the producer directory's in
those entries; installer design must define it. The CRT test driver is
[`182d901`](https://github.com/webos21/crt/commit/182d90128908ac499f726e86b8c8701129785c3b). Because no CRT release exists for
this target, the promoted-SDK criterion is not met and no pin is adopted. Windows narrow-path handling is an open CRT/CLI
decision; `ws2_32.dll` is loaded by name from the PAL. Details:
[acceptance](acceptance/bootstrap_acceptance.md#windowsarm64-https-fetch-unicode-paths-and-release-asset-sdk-2026-10-31).

## Windows Narrow-String Model (2026-10-31)

**Implemented locally, replayed on Windows/arm64 only; unpromoted.** CRT
[`85546d9`](https://github.com/webos21/crt/commit/85546d9bd45a7466e75a30905e3db0113a7763c6) embeds a UTF-8 active-code-page
manifest in Windows executables through the SDK link policy (a new SDK file, `share/crt/windows/utf8.manifest`) and adds
`crt_get_narrow_encoding()` and the `crt-narrow-encoding-1` capability, which the exporter now requires. The provider carries
the link option, so the CLI hard-codes nothing, but CLI sources from this increment call the new query and need an SDK that has
it: **older SDKs and the other hosts' recorded replays do not combine with these sources** until their SDKs are rebuilt. A
combination also requires Windows 10 1903 or later for non-ASCII paths. See the CRT
[design](https://github.com/webos21/crt/blob/main/docs/design/windows_narrow_strings.md) and the
[implementation record](acceptance/bootstrap_acceptance.md#windows-utf-8-narrow-strings-implemented-2026-10-31). No pin is adopted.

## Linux Latest-source Revalidation (2026-10-31)

**Pass, local/unpromoted Linux/x86_64.** CLI
`36c6f65012a4166788b10d3ba225d67c67c428d5` plus the scope-only TODO edit replays
against a fresh clean CRT `f826397399eec66153451a18ba4fd0f7a1b5cbc0` Dev SDK
(`v0.4.0-cli.20261031`, a local parameter, no tag). The producer/base/compile
identities agree; `crt-narrow-encoding-1` is present, so the new PAL calls now
have native Linux evidence. No implementation fix was required. The exact
export, SDK content/inventory, compiler provider, runtime audit and 684-check
result belong to [Linux acceptance](acceptance/bootstrap_acceptance.md#linux-latest-source-revalidation-2026-10-31).

All 17 controlled HTTPS transport/integrity cases additionally pass with SDK,
producer/CLI source and provider unavailable. This is not publisher
authentication or complete D1-07. The new binary/local SDK config replace the
previous development selections with preserved backups. The tracked root lock
stays unresolved; no producer promotion or production pin is adopted. The
other native hosts retain their original snapshots and need current-source
replay independently.

## Experimental Publisher Verification and D1 Audit (2026-10-31)

CLI base `36c6f65` plus the separately identified signature/test delta consumes
the same clean CRT `f826397` Dev candidate. It adds optional explicit-key
RSA-PSS/SHA-256 verification using installed Mbed TLS, with no new SDK schema
or producer rebuild. Public-key ownership, official key distribution/rotation,
release-metadata binding and replay protection are unassigned; test keys are
not production pins. The actual native replay, signature negatives, real
repository HTTPS and host-tools findings are in
[D1 acceptance](acceptance/bootstrap_acceptance.md#d1-publisher-and-host-environment-audit-2026-10-31).
Complete D1 remains open, including the independent host-tools/CLI environment
contract and current-source Windows/macOS results. No official signing key,
release publication or production combination is established by this experiment.

## Owner-selected Test Identities on Linux (2026-11-01)

The owner selected disposable test certificates/keys for the current Linux
authentication scope, with Windows/macOS Not run. CLI `bd5359e` and producer
test driver `fa5dc30` pass all 32 controlled TLS/integrity/signature cases with
fresh identities and the original home tree hidden. This needs no official
key/URL and does not adopt a production trust anchor, SDK pin or new schema.
See [the exact replay](acceptance/bootstrap_acceptance.md#linux-test-identity-replay-2026-11-01).
The existing binary/SDK identities and earlier native replay remain unchanged;
full Linux D1 environment/resource work is still open.

## Windows/arm64 Latest-source Revalidation (2026-11-02)

**Pass, local/unpromoted Windows/arm64.** CLI `f36e858972c3342292a6bb09dc5fc18cb55eb8ef` plus one test edit replays against a clean CRT
[`d12e210`](https://github.com/webos21/crt/commit/d12e21013c1da6eed0d9238100df93c8febdba1c) Development SDK (`v0.4.0-cli.20261102`, not a tag). The earlier clean
`ee0b5e3` SDK does **not** combine with these sources: its Windows PAL leaves the `CRT_*` bootstrap variables in a CRT child's environment, which the CLI's
child-environment contract rejects. `d12e210` is the first CRT revision known to combine on this pair; Windows/x64 later combined with it too (see the next section). The OS adds
`PROCESSOR_ARCHITECTURE` to ARM64 processes and the CLI tolerates only that name. No pin or promoted combination is adopted. Details:
[acceptance](acceptance/bootstrap_acceptance.md#windowsarm64-latest-source-revalidation-and-spawn-environment-fix-2026-11-02).

## Linux Merged-source Revalidation (2026-10-30)

**Pass, local/unpromoted Linux/x86_64**, CLI `ddaf288322e3292fbba53bc2bc4946c701ab5241`.
The Windows-shared process/hash/output/HTTP/cache changes now have fresh Linux
evidence. CRT baseline `a46e4307e2350c3c9de0826bd467bd32cae609c4` needed a
non-Windows `POSIX_SPAWN_SETPGROUP` implementation; the failed clean candidate
and corrected dirty source snapshot are separately identified in
[Linux revalidation](acceptance/bootstrap_acceptance.md#linux-revalidation-after-windows-changes-2026-10-30).
No CLI code changed; the original 15 code/config inputs match the executed export.

The corrected Dev SDK is `development`, explicitly dirty/unpromoted, with
producer patch/content/provider identities and native runtime audits in that
record. The root lock stays unresolved. The existing committed Linux executable
also bootstraps current sources against the new SDK through `.sdk.json`, then
rebuilds itself through the native backend; the full native suite belongs to
the separate passing replay. This does not adopt a production SDK
lock or validate a future clean/release artifact. The changed sources/common
PAL path still need native macOS replay; Windows' prior record remains at its
own source/SDK identities.

The producer fix is committed as
[`74ea992a4ef702c853435cb6319e329647db7cee`](https://github.com/webos21/crt/commit/74ea992a4ef702c853435cb6319e329647db7cee).
The exercised SDK remains the recorded `a46e430` plus dirty patch candidate;
committing/pushing the fix does not relabel it as a clean SDK build or adopt a
production lock. CLI source inputs remain byte-identical to `ddaf288`; the
consumer commit records documentation and the verified Linux test executable.

## Windows/x64 Latest-source Revalidation (2026-11-02)

**Pass, local/unpromoted Windows/x64.** CLI `1499a7b5675105a7db5301b17d406832e2962a0d` replays against a clean CRT
[`b4c5b5a`](https://github.com/webos21/crt/commit/b4c5b5a63196c48ea21a35bad8e73423488dd046) Development SDK (`v0.4.0-cli.20261102`, not a tag), which contains
the `d12e210` PAL fix. No CLI source change was needed: Windows/x64 does not add `PROCESSOR_ARCHITECTURE` (measured with Python), so the arm64 test tolerance is
unused there. The earlier x64 SDK (`fa5dc30` plus dirty delta) predates the child-environment check and is not the combination to cite for these sources.
No pin or promoted combination is adopted. Details: [acceptance](acceptance/bootstrap_acceptance.md#windowsx64-latest-source-revalidation-and-spawn-environment-fix-2026-11-02).

## D2 Local SDK Installer on Windows/x64 (2026-11-04)

**Pass, local/unpromoted Windows/x64.** CLI `2df5610` plus the Windows edits (archive streams opened by `path.string()`, POSIX mode checks skipped in the
archive test) installs a rehearsal Development SDK zip (`v0.0.1-rehearsal.3`, install metadata format 1) built from clean CRT
[`1ee0379`](https://github.com/webos21/crt/commit/1ee037923ef6a3460c6f99c6e426d294fe5b7025). CRT `a48000c` alone does **not** combine with these
sources on Windows: its Development SDK build fails `verify_dist` (the xz DLL is recorded as `lib/lzma.dll`) and the shared consumer does not link
liblzma; `1ee0379` is the first CRT revision known to combine on this pair. Install metadata format 1 and the SDK profile are unchanged. No pin or promoted
combination is adopted. Details: [acceptance](acceptance/sdk_install_acceptance.md#windowsx64-isolated-replay-2026-11-04).

## Adoption and Exercised Combinations

There is **no promoted production combination yet**. Local bootstrap replays
exist for all five native pairs at their recorded source/SDK identities;
the latest fetch/encoding sources pass at the recorded Windows/arm64,
Linux/x86_64, Windows/x64 and [macOS/arm64](acceptance/bootstrap_acceptance.md#macos-latest-source-revalidation-2026-11-01) snapshots.
Linux/aarch64 passes the latest sources in the [2026-11-02 replay](acceptance/bootstrap_acceptance.md#linuxaarch64-latest-source-revalidation-2026-11-02).
The earlier [Windows/x64 replay](acceptance/bootstrap_acceptance.md#windowsx64-latest-source-revalidation-2026-11-01)
builds and passes UTF-8/HTTPS checks, but fails owned-descendant timeout cleanup;
that failed combination is retained. The subsequent
[owned-spawn fix](acceptance/bootstrap_acceptance.md#windowsx64-owned-descendant-timeout-fix-2026-11-01) passes
the full native suite with a new local SDK.
Complete D1 and Studio S0/S1 remain open. Use the owning acceptance ledgers for scope, not a general
claim that the SDK/CLI/Studio product combination is compatible.

Add a combination record only with these fields and links to original evidence:

- Review date, scope and producer/CLI/Studio revisions, including dirty-source
  identity if applicable; separate original design provenance from adoption.
- SDK archive size/digest, source/build/content identity, stage, target and
  options/capabilities; build host, host-tools and external-toolchain identities.
- Adopted development/host-tool/recipe/CLI schema versions, or explicit
  draft/unavailable status; implemented command/capability subset consumed.
- Actual CLI distribution/resource/helper policy and project SDK storage mode;
  keep SDK content profile, build mode and physical backend distinct.
- Original case IDs/evidence for fixtures, consumer build/link, native runtime,
  SDK-free HTTPS bootstrap, and Studio live integration as applicable.
- Outcome per scope/host: **Pass**, **Fail**, **Not run**, **Skipped** with
  reason, or **Compile/package only**. Fixture results never stand in for live
  command/GUI evidence; omitted capabilities are not implicitly approved.
- Owner review, limits, rejected/previous combinations, migration/rejection
  policy and exact lock updates. D7 formal approval requires the applicable
  CLI and Studio integration evidence, not merely a version match.

Early SDK-only UI PoCs and protocol fixtures do not wait for D7. Live project
build/run requires implemented workflow commands; JSON drafts begin in D0 and
applicable job/cancellation/package behavior is stabilized in D6. Studio owns
its detailed feature prerequisites in `docs/design/crt_studio.md`; tranche
numbers or fixture success alone are not capability detection.

## Shared-change Review

The producer owns the common review procedure in
`crt: docs/design/sdk_development_contract.md`, section 8 (Cross-repository
Contract Review), in the [CRT repository](https://github.com/webos21/crt).
Use it for owner/baseline changes, version/capability/error/lifetime changes,
proposed vs implemented commands, TODO-to-acceptance links, and producer-first
artifact promotion followed by consumer lock adoption. Preserve the original
design baseline and previous working combinations; do not rewrite them.

This ledger records adoption through linked repository changes, not atomic
three-repository merges. Review source references at immutable revisions before
claiming a new baseline. An unimplemented interface remains a proposal even if
all three documents describe it consistently.

The checklist is manual now. Lightweight automated reference/owner/version/
capability and TODO-to-acceptance checks are planned, not an existing CI job.
They must not require identical Markdown across owners or rebuild WebKit for
every documentation edit. Remote link availability was not a runtime test.

## macOS Merged-source Revalidation (2026-10-30)

**Pass, local/unpromoted macOS/arm64**, CLI `754ca2992e7b6b2ffa339d965f6085f05f505297`.
The Windows-shared process, hash, output, HTTP, cache and `.sdk.json` changes now
have macOS evidence against a Development SDK built from CRT
[`74ea992`](https://github.com/webos21/crt/commit/74ea992a4ef702c853435cb6319e329647db7cee)
(dirty only by the macOS replay driver; used with explicit dirty-SDK acceptance).
The common `POSIX_SPAWN_SETPGROUP` fix works on macOS. The previously committed
macOS executable bootstraps the current sources, and the result rebuilds them
through `.sdk.json`; the two builds match in code and data segments but not in
`LC_UUID`/`__LINKEDIT`, which ld64 varies per build. Details and hashes:
[macOS revalidation](acceptance/bootstrap_acceptance.md#macos-revalidation-after-windows-and-linux-changes-2026-10-30).
No production lock is adopted and the root lock stays unresolved.

## Windows/x64 Latest-source Review (2026-11-01)

**Partial pass; full native regression fails.** CLI
`e66abf2e96a19c6c8c5b3ad59ffcbec48f666b1c` plus a scope-only TODO edit consumes
a fresh clean CRT `fa5dc305efa3cf3c807786550dd727023cad8bd3` Development SDK,
local version `v0.4.0-cli.20261101`. It provides the implemented
`crt-narrow-encoding-1` capability and native-provider format 1; no new schema
is introduced. Exact SDK/provider/tool/source hashes, producer tests and raw
receipts belong to [Windows acceptance](acceptance/bootstrap_acceptance.md#windowsx64-latest-source-revalidation-2026-11-01).

Build/self-build, Unicode app workflows, SDK-hidden runtime/import checks and
32 controlled HTTPS/signature cases pass. The aborting native suite proves a
descendant survives timeout: Windows PAL process-group kill is `ENOSYS`.
Later suite cases are Not run. The producer owns the required process fix;
test-host Python/OpenSSL limitations are recorded separately. Earlier passing
snapshots remain historical and do not qualify this combination. Committed
host binaries and the unresolved root lock are retained; no production pin,
official trust anchor, release or complete D0/D1 approval is adopted.


## Windows/x64 Owned-spawn Fix Review (2026-11-01)

**Pass, local/unpromoted Windows/x64.** CLI implementation base `e66abf2`
consumes CRT `fa5dc30` plus the identified uncommitted PAL/test delta via a new
`development` Dev SDK. Public Bionic signatures and native-provider format 1
are unchanged. Job-backed owned spawn cancellation fixes the preceding failure;
general groups/catchable signals remain unsupported. Exact source, SDK/tool,
provider and binary hashes and producer/consumer receipts are in
[acceptance](acceptance/bootstrap_acceptance.md#windowsx64-owned-descendant-timeout-fix-2026-11-01).

The full 788-check native suite, SDK-hidden runtime/import
audits and 32 transport/signature cases pass. The original failed combination
is retained. The Windows/x64 binary/local defaults are refreshed with backups;
no production lock or promoted SDK is adopted. Windows/arm64 replay, broader
D1 environment/resource gates and official release trust remain open.

### Committed Producer Reconciliation (2026-11-01)

Producer source/contract/evidence commit
[`8db69f404dcfa70b5aa0569cae51a962fd0615d2`](https://github.com/webos21/crt/commit/8db69f404dcfa70b5aa0569cae51a962fd0615d2)
contains the exact three code/test inputs of the passing Windows/x64 candidate.
It was committed after testing; the SDK's `fa5dc30` plus dirty-delta build
identity, provider, binary and failed snapshots are not relabeled. No clean
SDK rebuild, producer promotion or production-lock adoption is claimed.

## macOS Latest-source Review (2026-11-01)

**Pass, local/unpromoted macOS/arm64.** Unchanged CLI product sources at
`a9d43c661f73be2081300695c0337e9e57b60c18` consume a fresh clean CRT
`8db69f404dcfa70b5aa0569cae51a962fd0615d2` Dev SDK, local version
`v0.4.0-cli.20261101`, with `crt-narrow-encoding-1`. The separately hashed
native compiler provider remains format 1; no shared schema or ownership
change is introduced. CLI bootstrap/project formats remain experimental 0.

SDK content `a438a4a08bc0bec98d53ad95d3cbc196525d655428086088508a3df9ea0f2f16`, provider
`489ebea23e8531cfdd57cd3ba526a163f18c42616e9a856961af49ace673a21d` and binary
`72577b9b7dd1e602635ccdabef0fe728e66441c7bd9b07607ae8994ff2de949e` bind the measured combination. Native tests, the
old-binary self-bootstrap loop, SDK-hidden doctor/imports, 32 controlled
HTTPS/signature cases and pinned-repository HTTPS pass. Full product-input
and runtime details belong to
[macOS acceptance](acceptance/bootstrap_acceptance.md#macos-latest-source-revalidation-2026-11-01).

The local binary and ignored config are refreshed; clean provenance is
explicitly exercised without dirty opt-in. Root lock remains unresolved and
no production artifact is adopted. Previous identities are retained. The
SDK-derived make space-SHELL failure remains a host-environment limit;
independent host-tools, shipping trust/resources, general D1 and release
qualification are not approved by this bounded replay. Original immutable
design baselines and earlier host records remain unchanged.

The producer evidence is committed as
[`c4e19f3`](https://github.com/webos21/crt/commit/c4e19f3e47f6fd37f3d0d03c027bec5cfe251677).
That documentation commit records the existing clean `8db69f4` build; the SDK
provenance, content and provider identities above are unchanged. This consumer
commit records the reviewed evidence and verified macOS executable.

## Experimental Child-environment Diagnostics (2026-11-02)

The consumer adds format-0 `env` diagnostics for control, app-build and app-run
using the same environment builder as process execution. This is a CLI-owned
command/result addition; it changes no producer compiler-policy schema, SDK
inventory or pinned design baseline. Project profiles reuse the existing exact
SDK/tool binding, with build host and target recorded separately. No independent
host-tools identity, rootfs layout or port-build adapter is inferred from SDK
contents. `port-build` is rejected until a producer-owned contract is adopted.

Linux validation retains the clean CRT `f826397` handoff/provider from the
preceding Linux record. Source export, new binary, isolation boundaries and
native outcomes belong to the
[environment acceptance record](acceptance/bootstrap_acceptance.md#linux-child-environment-diagnostics-2026-11-02).
Earlier Windows/macOS passes apply to their recorded sources; this command
increment needs its own native replay there. Official trust, SDK promotion and
complete D1 acceptance remain separate.


## Linux/aarch64 Latest-source Review (2026-11-02)

**Pass, local/unpromoted Linux/aarch64.** CLI `9e0110ff2bc9f7030ab66c726bac2286e5526cc2`
consumes a fresh clean CRT `c4e19f3e47f6fd37f3d0d03c027bec5cfe251677` Development
SDK at local version `v0.4.0-cli.20261102`, with `crt-narrow-encoding-1`.
Native-policy format 1, existing profile formats and original immutable design
baselines are unchanged. No producer/consumer code change was needed.

Exact SDK/content/provider/source/binary identities, 766 native checks,
previous-binary bootstrap fixed point, bare import/mapping and SDK-free
32-case HTTPS/signature evidence belong to
[acceptance](acceptance/bootstrap_acceptance.md#linuxaarch64-latest-source-revalidation-2026-11-02).
The clean SDK is selected without dirty opt-in in the bootstrap loop. Local
binary/defaults are refreshed with previous bytes retained. This closes this
pair's latest fetch/encoding/environment replay, without promoting an SDK,
adopting a production lock or approving complete Tranche 1/D1. Windows/arm64
process-fix replay, coherent exact assets and broader D1/resource gates remain
open. Producer records remain owned by CRT SDK split acceptance.

## Common-source Candidate Selection (2026-11-02)

**Selected local technical combination; CRT 1.7 / CLI D0.7 complete.** Producer
[acceptance](https://github.com/webos21/crt/blob/8616fd64b13fa41925c1fce2b08f4937b7e8dcf1/docs/acceptance/release_qualification.md#common-source-candidate-selection-2026-11-02)
selects canonical common Linux 02/03 archives from clean CRT
`49879bf82e2742baeb1878e492d42c7d561b6f7a`, version
`v0.4.0-sourcefix.20261102.5`, after rejecting polluted caches and regenerating
new candidates. It owns upstream/recipe/asset identities, ordinary C++/Dev
consumer evidence, exact nested-recipe validation and aarch64 cross-build scope.
Producer closure documentation is reviewed at `8616fd6`; it does not relabel
the SDK built from `49879bf`. Same version/OS/stage means the same source archive and recipe hash on either
CPU; startup, loader and compiled code still follow the SDK's target identity.

Consumer code baseline is `7cab48e03957b603e010738429a9226129af37e4` (unchanged
product inputs). The selected external Linux/x86_64 Development SDK content is
`cf2eaf9912ff66594dc0c9d403fddfd25cae620f91d46e2ab01fc7a9aa53f658`, native
provider `60ea71f7e55defec6a4faaeb0862e0e01a42dc35bbc39a5a5c43ffe9b15f5185`;
Clang/LLD/LLVM ar 21.1.8. The selected bare binary is
`6457b1a60038860d02452e5216df8fbcee9297e5e011b26050f4aee203c6efc8`.
SDK/base/compile provenance is clean at the producer commit above. Existing
SDK/profile, experimental native-provider format 1 and project/lock format 0
are unchanged; this is no new general SDK contract or installer/resolver API.

The original [consumer replay](acceptance/bootstrap_acceptance.md#common-source-candidate-replay-2026-11-02)
records exact inventory/result hashes, 754 native checks, cold/warm cache,
producer-tree-hidden SDK consumption, ELF/PAL imports and the previous-binary
bootstrap fixed point. `bin/linux-x64/crt-cli` and ignored local defaults now
select that handoff, with backups. Product-input reconciliation distinguishes
later documentation/binary edits from executed source exports.

This selects a bounded **technical candidate**, not a promoted production
combination. Historical five-pair native results keep their own identities;
the new ARM result is cross compile/package/link only, and no new macOS/Windows
SDK execution is claimed. D1 HTTPS/signature, independent host-tools/port-build,
shipping resources/trust and later installation/upgrade gates retain their own
scope. The root lock stays unresolved, old source variants are not overwritten,
and no tag, upload or public release is performed. Producer promotion must
precede any future production consumer pin. STATUS is untouched.

## Independent Host-tools and D1 Linux Adoption (2026-11-02)

Reviewed CRT `8616fd64b13fa41925c1fce2b08f4937b7e8dcf1` and CLI
`adc03b04ed124c71f0726a895da2cc2cde98b78d` before this working-tree increment.
CRT owns the implemented local-only `crt.experimental.host-tools`, format 1,
[contract](https://github.com/webos21/crt/blob/main/docs/design/host_tools_contract.md)
and [producer evidence](https://github.com/webos21/crt/blob/main/docs/acceptance/host_tools_acceptance.md).
CLI adopts exact caller-selected manifest pins and owns `port-build`, bounded
script execution, scoped doctor and `crt-cli.bootstrap-resources`, format 1.
The latter is an executable/notices/trust inventory, not a new SDK format,
release-metadata schema or publisher key policy. Unknown format/host, altered
payload/aliases and missing execute permission fail before a job; no host
fallback or implicit SDK upgrade is introduced.

The Linux technical combination uses the same clean `49879bf` Dev SDK/provider
and LLVM identities as the common-source selection above. The source snapshot
`2aa32f07ea920ee4405970f194ccdf1183608f3ba8675ca28e60e80920930155` is
uncommitted, and produces CLI
`9b82bd300379b45be4cb36becfbef56bf41b1ff5cc3d2cb510b9e60447b10284`.
Independent C-only-derived host-tools `v0.1.0-hosttools.20261102.4` use manifest
`59bdf8f83ce7817175010953abe652fe6f52852f8aff9a5528f2ce8b64812652` and payload
`3b75fb9bbab8c9e9a1c7a542f5ced227f1c66bb92ed875e87d78f86e1aba11bf`.
The resource manifest is
`654e31b1ca2e7a37072d59fcf9ecbc8b997ff346dde3ca6930617acc2645cf05`.
Its pinned CA and explicit resource/fetch signing identities are disposable
tests; they are not official publisher credentials.

[D1 Linux evidence](acceptance/host_environment_acceptance.md) records 767 native
checks, cold/warm build, 31 isolated host-tools/resource cases and 32 isolated
HTTPS/signature cases using the selected package CA. Actual imports, argv,
source lists, old failures and artifact hashes remain there. CLI diagnostics
separate execution host, tools and optional native project SDK; they do not
implement a cross-target recipe/compiler adapter. `bin/linux-x64/crt-cli` is
refreshed with a backup. Other hosts' committed test binaries remain at their
recorded earlier source snapshots and do not inherit these new features.

This is Linux local adoption only. Native Windows/x64 and macOS/arm64 replay
of the new tool/resource/scoped-doctor/process boundary remains open, including
private initial-load resolution. Root locks and SDKs stay unchanged; no product
or host-tools artifact is promoted/published. Producer promotion remains required
before any future production consumer lock. Interactive terminals, source-port
compiler bridges, installer/upgrade transactions and official release trust
retain their separate owners/gates. STATUS is untouched.

## Raspberry Pi ARM64 retained Preview combination (2026-11-25)

The signed public SDK `v0.0.1-preview.20261110.linux.arm64.2`
(producer `e6a94ab9e69b05497b3804328971d24d6071a53d`, content
`cd2ab657615c0fa52a1804f301a57dfa21b1067e3e5ed5a9f9a07d86ae050cc6`)
and CLI `v0.1.0-preview.20261116.linux-arm64.1` are qualified together on
Raspberry Pi 3 B+, 64-bit Debian 13.7/glibc 2.41 and LLVM 19.1.7. Native
C/C++ workflows, static/shared C++ exceptions and actual mapped-image audits
pass. This consumes the existing public compiler policy without a format or
capability change. [Exact inputs, commands and limits](acceptance/ci_acceptance.md#raspberry-pi-arm64-native-compatibility-ci-02-2026-11-25)
and the linked producer handoff own the evidence. No newer producer artifacts,
32-bit Pi OS or general distribution range is adopted by this record.

## Public Full SDK 0.6.0 serial 2 with a CLI candidate (P2-03, 2026-12-29)

Exercised on Linux x64/arm64, macOS arm64 and Windows x64/arm64: the CLI
candidate built from `1da44fd3c902779d9c728f3dd70c01d4f34d1632`
([CI 52470418407](https://github.com/webos21/crt-cli/actions/runs/52470418407)) with the signed public Full SDK from CRT
`9259232b0783b936bc982ab31d8fc36ec3a1a00f`. Release tags, SDK content digests
and portable toolchain contract digests per host are in
[`full-sdk-pins.json`](../.github/ci/full-sdk-pins.json); results and limits
are in [acceptance](acceptance/sdk_install_acceptance.md#public-full-sdk-060-serial-2-on-five-native-hosts-p2-03).
This adds no Full support to the published CLI 0.6.0.


## CLI 0.7.0 public release with Dev and Full SDK 0.6.0 (P2-04, 2026-12-30)

CLI 0.7.0, built from `7f00a3febe7b3c0617c0cd9f63dfba8c38fca137`, is public on
five native hosts and supports the `dev` and `full` profiles. Each publicly
downloaded executable passed signature verification, the Dev SDK 0.6.0 C/C++
workflows, the zlib 1.4 port replay and Dev/UI/Web applications with the signed
Full SDK 0.6.0 serial 2. SDK identities are in
[`pins.json`](../.github/ci/pins.json) and
[`full-sdk-pins.json`](../.github/ci/full-sdk-pins.json). Editor API stays 1.

| Host | Public tag | Stage / finalize | Archive SHA-256 | Inventory manifest SHA-256 |
| --- | --- | --- | --- | --- |
| Linux x64 | [`v0.7.0+linux.x64`](https://github.com/webos21/crt-cli/releases/tag/v0.7.0%2Blinux.x64) | [52748099400](https://github.com/webos21/crt-cli/actions/runs/52748099400) / [52772652585](https://github.com/webos21/crt-cli/actions/runs/52772652585) | `1eca8a5859b4f0839a27618d8ede07bb40db41fbeaa3e9bebeb0d27afeae736f` | `7720d359ffae772d1c78c16bee967e451d2be4ab493a35ab48957dae7ab8b211` |
| Linux arm64 | [`v0.7.0+linux.arm64`](https://github.com/webos21/crt-cli/releases/tag/v0.7.0%2Blinux.arm64) | [52748116987](https://github.com/webos21/crt-cli/actions/runs/52748116987) / [52773431568](https://github.com/webos21/crt-cli/actions/runs/52773431568) | `d53f2c341ed52813a498143c0addab403685a61ab1139172aef8048ac534449a` | `a29889f004b9f5385eed80930c381ab372c259b4bf132b88cad88a2a71e2094d` |
| macOS arm64 | [`v0.7.0+macos.arm64`](https://github.com/webos21/crt-cli/releases/tag/v0.7.0%2Bmacos.arm64) | [52748133887](https://github.com/webos21/crt-cli/actions/runs/52748133887) / [52774194983](https://github.com/webos21/crt-cli/actions/runs/52774194983) | `1e0b5a68aa02c51ea191c1b372a0c45f90918597b62eb01443ed3eadd253f687` | `424660c982dd0d191fdafc2fb6967bd1f6c1316ac0b34bf5b7f1b8229d044e03` |
| Windows x64 | [`v0.7.0+windows.x64`](https://github.com/webos21/crt-cli/releases/tag/v0.7.0%2Bwindows.x64) | [52748151587](https://github.com/webos21/crt-cli/actions/runs/52748151587) / [52775177212](https://github.com/webos21/crt-cli/actions/runs/52775177212) | `04672dceba2840a089787b0f9040017cb12a84e0a201e84665b4dd99191fa404` | `ffc005969c1c27953ecfae5698a61a7382ea1d34151cbc04228a228e45dc5065` |
| Windows arm64 | [`v0.7.0+windows.arm64`](https://github.com/webos21/crt-cli/releases/tag/v0.7.0%2Bwindows.arm64) | [52748169238](https://github.com/webos21/crt-cli/actions/runs/52748169238) / [52775396202](https://github.com/webos21/crt-cli/actions/runs/52775396202) | `17f8078a30a9e73ec4e60011389c5f6f03b387ec3b82f65d1b64d2e4ffcb5062` | `1a57add18d6dc75e74979983b9123b00ed51e3e238f50c64303ffe9f05db4c18` |

This is the combination handed to
[VF06](https://github.com/webos21/crt-vscode/blob/main/STATUS.md#verified-editor-hosts-full-sdk):
CLI 0.7.0 with Full SDK 0.6.0 serial 2. The hosted release runners have no
desktop session, so Web launch there is the
`--smoke` path. CLI 0.6.0 releases are unchanged and remain Dev only.

## Installed VSIX 0.5.0 with CLI 0.7.0 and Full SDK 0.6.0 (Linux x64, 2026-12-31)

The signed public VSIX 0.5.0
(`5eeaeab448fd305e1d4279a392726635dd4bafaac14055c6737017e91c971fea`), the public
CLI 0.7.0 Linux x64 executable
(`ec777a947fc9220ed83c0122eb3e05e7a6f48d277874abaa802aa4185e4ffc9d`) and the
signed Full SDK 0.6.0 serial 2 passed the Full editor workflow on Ubuntu 26.04.1
Wayland with VS Code 1.151.1 and clangd 21.1.8, beside a Dev SDK control.
[Editor evidence and limits](https://github.com/webos21/crt-vscode/blob/7318405/HISTORY.md#replay-the-installed-vsix-050-with-public-cli-070-and-full-sdk-on-linux-x64).

The same signed VSIX also passed on
[macOS/arm64](https://github.com/webos21/crt-vscode/blob/9620198/HISTORY.md#replay-the-installed-vsix-050-with-public-cli-070-and-full-sdk-on-macos-arm64)
and
[Windows/x64](https://github.com/webos21/crt-vscode/blob/9620198/HISTORY.md#replay-the-installed-vsix-050-with-public-cli-070-and-full-sdk-on-windows-x64)
with their corresponding public CLI 0.7.0 and Full SDK serial 2 assets.
Windows Web launch used a short temporary path. The replay records own the
exact tool and artifact identities. No installed VSIX claim is made for
Linux/aarch64 or Windows/arm64.

### Windows application environment after CLI 0.7.0

CRT-CLI [PR #104](https://github.com/webos21/crt-cli/pull/104), merged as
`1faadd9`, forwards `TEMP`/`TMP` to Windows application processes.
A source-built CLI on Windows x64 passed the same Web test with the public
Full SDK serial 2 and a long `USERPROFILE` when a shorter temporary directory
was configured. This tests CLI environment forwarding, not a long temporary
directory in the released SDK's transport. The signed CLI 0.7.0 archives,
CI bootstrap pins and editor replay identities are unchanged.
[Source replay](../docs/history/HISTORY-2026-12.md#windows-application-temporary-directory) ·
[CRT public replay gate](https://github.com/webos21/crt/blob/main/TODO.md#windows-long-temp-public-replay).
