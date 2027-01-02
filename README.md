# CRT-CLI

CRT-CLI is a CRT-native development-environment manager for building C and C++
applications on Linux, Windows, and macOS. Its executable is `crt-cli`.

It aims to make [CRT](https://github.com/webos21/crt)'s Bionic-compatible runtime
and staged SDKs easier to use: select an SDK, create a project, add libraries,
and build/run/package an application without manually assembling startup
objects, sysroots, special compiler flags, or runtime search paths.

**CRT-CLI 0.7.0 is the current public CLI.** [Download the signed CLI and SDK](#download-crt-cli-070)
for your host, then [build your first project](#try-the-local-workflow).

## What Works Today

The CRT-native C++ CLI reads `crt.json` and invokes LLVM directly. `new`
creates C/C++ sources under `src/main/` and `src/test/`, with headers in
`include/`. Explicit configure/build/test/run, scoped doctor, environment
reports and a bounded non-interactive CRT shell are implemented. Native app
builds and CLI self-build invoke LLVM directly. Global `--json` returns one
final result for commands such as `build`, `sdk list` and `port list`.
[Implemented command contract](docs/reference/bootstrap_contract.md#commands-and-results).

Local SDK management is implemented: `sdk install` accepts pinned local
`tar.xz`/`zip` release assets, `sdk list|verify|recover` manage a shared immutable
store, and configure can select an installed SDK with its stored portable
compiler contract. The released CLI passed the C/C++ workflow with the signed
Dev SDK 0.6.0 on all five native host pairs. See [STATUS](STATUS.md) for scope and
[SDK installation acceptance](docs/acceptance/sdk_install_acceptance.md) for evidence.

The released CLI 0.7.0 supports the native `dev` profile and also installs and
selects `full` / `06-web` from a pinned installable Full release manifest. New
projects remain Dev by default; opt in with
`crt-cli new <project> --sdk-profile full`. All five public executables built,
tested and ran Dev, UI and Web applications with the signed Full SDK 0.6.0
serial 2 on hosted runners without a desktop session.
[Release record](docs/compatibility.md#cli-070-public-release-with-dev-and-full-sdk-060-p2-04-2026-12-30).
The original standalone Full archives are not CLI input.
A fresh unresolved project can bind to an installed SDK on its first `build`
using declared LLVM paths, then use plain build/test/run. This increment has
[Linux/x86_64 evidence](docs/acceptance/sdk_install_acceptance.md#first-build-without-configure-linuxx86_64-2026-11-06)
and [macOS/arm64 replay](docs/acceptance/sdk_install_acceptance.md#selection-first-build-and-pinned-https-replay-macosarm64-2026-11-06);
[Windows/x64](docs/acceptance/sdk_install_acceptance.md#selection-first-build-and-pinned-https-replay-windowsx64-2026-11-06) and
[Windows/arm64](docs/acceptance/sdk_install_acceptance.md#selection-first-build-and-pinned-https-replay-windowsarm64-2026-11-06)
also have identified replay baselines. Multi-port dependency management and
self-upgrade remain planned.
[Explicit pinned HTTPS SDK acquisition](docs/reference/bootstrap_contract.md#explicit-pinned-https-sdk-source-experimental-format-0)
is implemented with Linux, macOS and Windows replay evidence: `sdk acquire --source <file>` or first
`build --sdk-source <file>` verifies a caller-pinned source and reuses an exact
installed identity. Public GitHub release assets need the opt-in
[restricted redirect policy](docs/reference/bootstrap_contract.md#restricted-https-redirects-experimental-cli-owned)
(`"redirect_policy": "github-release"`; default is refusal), exercised on all five host pairs. `fetch` also supports explicit-key RSA-PSS verification.
[Hosted redirect evidence](docs/acceptance/ci_acceptance.md#windowsarm64-hosted-integration-expansion-2026-11-20).
The released CLI accepts a caller-pinned key and detached signature for
SDK acquisition, install and repair. It does not embed a default trust key or
download URL.

The experimental D3 source-port path implements `port build|list|verify|recover|lock` for the pinned zlib recipe on Linux,
macOS, Windows/x64 and Windows/arm64. It builds both static/shared forms through explicitly selected CRT host tools into a separate port store,
never into the SDK. Projects choose provider `sdk` or `port`; optional lock pins bind the latter's exact manifest.
See the [adapter policy](docs/design/source_port_adapter.md) and
[macOS replay](docs/acceptance/sdk_install_acceptance.md#source-port-d3-replay-macosarm64-2026-11-09) and
[Windows/x64 implementation evidence](docs/acceptance/sdk_install_acceptance.md#source-port-d3-windowsx64-implementation-and-replay-2026-11-09).
The bounded adapter contract is [approved and adopted](docs/compatibility.md#d3-bounded-adapter-adoption-2026-11-09).
CLI 0.6.0 builds zlib 1.4 with Dev SDK 0.6.0 through the
[reviewed adapter](docs/compatibility.md#port-adapter-entry-for-zlib-14-dev-sdk-060-2026-12-10);
CLI 0.5.0 rejects that recipe.
Other recipes and general dependency resolution remain planned.

<!-- Existing documentation links used this anchor for the host downloads. -->
<a name="download-the-previews"></a>

<a name="download-crt-cli-050"></a>
<a name="download-crt-cli-060"></a>

<a name="download-crt-cli-070"></a>

## Download CRT-CLI 0.7.0

The five regular GitHub releases each contain one native CLI executable,
its file inventory and license notices. Use the host's signed CLI 0.7.0 with
its Dev SDK 0.6.0 (`dev`, `02-cxx`) or Full SDK 0.6.0 serial 2 (`full`,
`06-web`). The CLI archive runs without an installed SDK; building projects
requires the native SDK and external tools. On Linux the Full applications also
use the host's Wayland, Vulkan, VA-API and DRM libraries.

| Host | Signed CRT-CLI 0.7.0 | Signed Dev SDK 0.6.0 | Signed Full SDK 0.6.0 |
| --- | --- | --- | --- |
| Linux/x86_64 | [`v0.7.0+linux.x64`](https://github.com/webos21/crt-cli/releases/tag/v0.7.0%2Blinux.x64) | [Dev SDK](https://github.com/webos21/crt/releases/tag/v0.6.0%2Blinux.x64) | [Full SDK](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bfull.linux.x64.2) |
| Linux/aarch64 | [`v0.7.0+linux.arm64`](https://github.com/webos21/crt-cli/releases/tag/v0.7.0%2Blinux.arm64) | [Dev SDK](https://github.com/webos21/crt/releases/tag/v0.6.0%2Blinux.arm64) | [Full SDK](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bfull.linux.arm64.2) |
| macOS/arm64 (15.0 or later) | [`v0.7.0+macos.arm64`](https://github.com/webos21/crt-cli/releases/tag/v0.7.0%2Bmacos.arm64) | [Dev SDK](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bmacos.arm64) | [Full SDK](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bfull.macos.arm64.2) |
| Windows/x64 | [`v0.7.0+windows.x64`](https://github.com/webos21/crt-cli/releases/tag/v0.7.0%2Bwindows.x64) | [Dev SDK](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bwindows.x64.2) | [Full SDK](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bfull.windows.x64.2) |
| Windows/arm64 | [`v0.7.0+windows.arm64`](https://github.com/webos21/crt-cli/releases/tag/v0.7.0%2Bwindows.arm64) | [Dev SDK](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bwindows.arm64.2) | [Full SDK](https://github.com/webos21/crt/releases/tag/v0.6.0%2Bfull.windows.arm64.2) |

**Windows/arm64 known limitation.** `port build zlib` has intermittently hung
when rerun after cancellation. This was observed with CLI 0.6.0; the same public
archive passed a second replay.
[Public replay](docs/compatibility.md#cli-060-release-artifacts-with-the-public-dev-sdk-060-on-five-hosts-2026-12-13) ·
[Planned watch item](TODO.md#windowsarm64-zlib-rerun-hang-watch).

Verify the CLI archive and its checksum file with their separate detached
signatures and the independently trusted
[publisher key](https://github.com/webos21/crt/blob/main/docs/security/publisher_signing.md).
For the SDK, also verify the manifest and toolchain contract you use against
their exact signed release assets. See the [CLI release digests and
combinations](docs/compatibility.md#cli-070-public-release-with-dev-and-full-sdk-060-p2-04-2026-12-30).
Linux/aarch64
was qualified on Ubuntu 26.04 with glibc 2.43. Older loaders and Raspberry Pi
remain outside that release scope. Earlier Previews and their original CI
pins remain in [release history](docs/acceptance/preview_acceptance.md).

## Try the Local Workflow

Extract the [published CLI](#download-crt-cli-070) for your host. Keep the
verified SDK archive, release manifest and named toolchain contract together.
Get the full manifest SHA-256 for your host from the
[SDK qualification record](https://github.com/webos21/crt/blob/main/docs/acceptance/release_qualification.md#dev-sdk-060-public-releases-r06-03-r06-04-2026-12-10).
Declare your external tools and substitute the verified file paths and
independently trusted digest below:

```text
crt-cli sdk install --archive <archive> --release-manifest <manifest> --release-manifest-sha256 <sha256> --publisher-key <trusted-public-key> --signature <archive.sig>
crt-cli sdk list
crt-cli new hello --language cxx
crt-cli build --project hello --cc <absolute-clang> --cxx <absolute-clang++> --linker <absolute-ld.lld> --ar <absolute-llvm-ar>
crt-cli test --project hello
crt-cli run --project hello
```

The first build selects the only compatible installed SDK and records exact
pins after the build succeeds. LLVM declarations may also live in ignored
`.sdk.json`; subsequent builds need no tool flags. Use `configure` explicitly
to change an existing binding. If several SDKs fit, select one on the first build explicitly with `--sdk <directory-or-identity-prefix>`; there is no moving
default. Windows also needs its OS SDK import-library location through
`CRT_WINDOWS_SDK_LIBPATH` or `--os-sdk`; macOS uses `xcrun` or an explicit
`--os-sdk`. Tool locations remain local state; the project lock pins SDK,
contract and tool identities. See the [implemented contract](docs/reference/bootstrap_contract.md#sdk-store-and-exact-inputs).

SDKs default to `$USER_HOME/.crt/sdks` on all hosts. Project-specific exact
references share immutable payloads; installation does not migrate another
project's lock. `new` creates sources only. The local example installs an archive
before first build; network acquisition requires an explicit pinned source.
The native builder supports executables, static/shared project libraries and
static/shared runtime linkage using SDK-owned startup/link/ABI policy.
The corrected pure C shared SDK-provider path has native replay evidence;
use the exact tested SDK identity rather than assuming an older Preview
contains the correction.
[Mode and host limits](STATUS.md#limits-and-ordered-follow-up).

For explicit HTTPS acquisition, supply a trusted format-0 source file with
CA/metadata/SDK/contract pins, then use `--sdk-source /absolute/source.json` on
the first build alongside LLVM declarations. Alternatively, put `sdk_source`
and LLVM paths in ignored `.sdk.json` and run plain `build`. `new` downloads
nothing; existing project pins change only through explicit configure. This
workflow has [Linux evidence](docs/acceptance/sdk_install_acceptance.md#pinned-https-sdk-acquisition-linuxx86_64-2026-11-06);
the [macOS replay](docs/acceptance/sdk_install_acceptance.md#selection-first-build-and-pinned-https-replay-macosarm64-2026-11-06)
and [Windows replay](docs/acceptance/sdk_install_acceptance.md#selection-first-build-and-pinned-https-replay-windowsx64-2026-11-06)
also exercise this workflow at their recorded baselines.

The released CLI supports `crt-cli doctor --scope project --project hello`
before the first build when tool paths are declared in `.sdk.json`. See the
[first-build diagnosis guide](docs/guides/development.md#diagnose-a-first-build)
for missing SDK, LLVM and vendor SDK inputs.


## Editor Integration

The released [CRT for VS Code 0.5.0](https://github.com/webos21/crt-vscode/releases/tag/v0.5.0)
uses Editor API 1 for `capabilities --json`, `project info --json` and
`export compile-commands`. The same installed VSIX is verified on Linux/x86_64,
macOS/arm64 and Windows/x64 with CLI 0.7.0 and Full SDK 0.6.0 serial 2,
including UI/Web launch and Run cancellation from the integrated terminal and
Stop Task. Windows Web launch was verified with a short temporary path.
The Windows `TEMP`/`TMP` forwarding fix is on `main`, not in the signed
CLI 0.7.0 downloads. See [current status](STATUS.md#released-cli-070-with-dev-and-full-sdk-060).
The earlier CLI and Dev SDK 0.6.0 replays retain their recorded scope.
[Verified editor combinations](https://github.com/webos21/crt-vscode/blob/main/STATUS.md).

[CRT Examples](https://github.com/webos21/crt-examples) provides independent
projects and a Showcase that use the released CLI and SDKs.
[Public editor API](docs/reference/bootstrap_contract.md#public-editor-api-version-1) ·
[Installed VSIX with SDK 0.5.0](docs/compatibility.md#vsix-050-identity-and-the-verified-editor-hosts-2026-12-02).

SQLite/libpng, broader SDK profiles and self-upgrade remain
[planned](TODO.md#planned).

## Platforms and Requirements

External Clang/LLD/LLVM ar and required vendor OS SDKs are prerequisites; neither
CRT nor this CLI bundles LLVM. The release ships one executable per host
with declared OS dependencies, notices and no permanent launcher.
[CI](docs/guides/development.md#continuous-integration) bootstraps from exact
signed CLI 0.6.0 and Dev SDK pins. See the [current CI inputs](STATUS.md#pinned-ci-inputs).

The independent CRT host-tools profile supplies mksh, toybox, awk and make for
explicit shell/port workflows. It is separate from native app builds and target
SDKs. Windows workflows using real symlinks require Developer Mode; settings
are not changed automatically. The standalone CRT Studio remains a future
consumer of the same contracts.

## Learn More and Contribute

- [Documentation](docs/README.md): design, development guidance, and acceptance.
- [Development guide](docs/guides/development.md): the current bootstrap process
  and what is not implemented yet.
- [TODO](TODO.md): active work and ordered plans.
- [HISTORY](HISTORY.md): current-month completed work and the
  [monthly archive](docs/history/README.md).
- [AGENTS.md](AGENTS.md): repository development rules.

Design and bootstrap contributions should preserve the SDK-only consumer
boundary and avoid making the CRT runtime depend on CLI sources.

## License

Unless otherwise noted, project-owned source code and documentation in this
repository are licensed under the [Apache License, Version 2.0](LICENSE)
(SPDX identifier: `Apache-2.0`).

The CRT runtime and other third-party components retain their respective
licenses. See [dependency ownership and notices](third_party/README.md);
the project license does not replace their license or notice requirements.
