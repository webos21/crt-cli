# Implemented Native Bootstrap Contract

Experimental contract, not SDK Build Contract v1 or a promoted release. Native
policy export supports Linux/x86_64, Linux/aarch64, macOS/arm64, Windows/x64 and
Windows/arm64 (each replayed locally and unpromoted). Earlier format-0 evidence remains historical in
[acceptance](../acceptance/bootstrap_acceptance.md).

## Modules and Dependencies

`src/main/` contains command dispatch, project/target builds, toolchain selection,
PAL process execution, filesystem/hash operations and bootstrap diagnosis.
Project-owned headers live under `include/crtcli/`, not `src/main/`.
`src/test/` contains C++ regression tests. Generated projects have `include/`,
`src/main/` and `src/test/`; source paths are explicit, not globbed.

The CLI consumes public CRT/POSIX APIs, not host-specific preprocessor branches,
dyld declarations or `/proc` parsing. CRT's `crt/platform.h` supplies native
target information, executable screening and user-home lookup; `crt/dl.h`
enumerates real loaded images without fabricating ELF structures on Mach-O/PE.
These are documented CRT extensions, not functions attributed to Bionic.

JSON and SHA-2 are SDK dependencies: `nlohmann/json.hpp` and Mbed TLS SHA-256
replace the old CLI-owned nlohmann/PicoSHA2 copies. The Dev SDK also provides
embedded C cJSON and SHA-224/384/512. Source pins, notices and static/shared
evidence belong to CRT recipes and SDK metadata. The CLI does not fetch these
dependencies during its build, and redistribution still requires their notices.

LLVM and a selected SDK are app-build prerequisites. Command handlers invoke
native compiler/linker/archiver argv; they do not execute Python, shell, CMake,
Ninja or SDK wrappers. A producer-side seed/replay may use Python to expand the
same policy and build a **CRT-native** first CLI. The old host-C++ seed command
is obsolete because it cannot provide the public CRT PAL boundary. No seed or
permanent launcher is distributed. Optional configure/make port environments
remain distinct from native application builds.

## Windows Host Behaviour (2026-10-29)

Process creation is `posix_spawn` on every host. External native tools (compiler, linker, archiver) are marked as host tools
so CRT's Windows PAL redirects their stdio (`CRT_SPAWN_NATIVE_WINDOWS`); CRT-built children are not. `test`/`run` give a
child `PATH=<sdk>/bin;<sdk>/lib` on Windows only. A target may list `sdk_consumer_option_sources`: the SDK profile's
`consumer_compile_options` (Windows: `-U_WIN32 ...` for the curl headers) apply only to those sources and must stay away from
translation units that use `<filesystem>`. A running executable that the build must replace is renamed aside
(`<name>.old-<n>`, removed on the next build). Output, receipts and replies replace invalid UTF-8 from OS text.

Narrow strings are UTF-8 (2026-10-31): the SDK's link policy embeds CRT's UTF-8 active-code-page manifest, which the provider's
link argv carries, so the CLI and the programs it builds read `argv`, the environment and paths as UTF-8 (Windows 10 1903 or
later). `doctor --bootstrap` reports `narrow_encoding` and fails when it is not `utf-8`. Before any command the CLI rejects, with
exit 2, non-ASCII arguments in a process that is not UTF-8 and, on Windows, any argument that is not valid UTF-8; dependency
paths reported by the compiler get the same Windows check. A project directory's basename must still be a package identifier.

## Project and Target Declaration

New projects use `manifest_format: 1`:

```json
{
  "manifest_format": 1,
  "package": {"name": "hello", "version": "0.1.0"},
  "sdk": {"profile": "dev", "version": "*", "target": "native", "storage": "shared-immutable"},
  "include_dirs": ["include"],
  "targets": [
    {"name": "greeting", "kind": "static-library", "sources": ["src/main/greeting.cpp"]},
    {"name": "hello", "kind": "executable", "runtime_linkage": "static",
     "sources": ["src/main/main.cpp"], "dependencies": ["greeting"]}
  ],
  "tests": [{"name": "greeting-test", "sources": ["src/test/greeting_test.cpp"], "dependencies": ["greeting"]}]
}
```

`kind` is `executable` (default), `static-library` or `shared-library`.
`runtime_linkage` selects `static` or `shared`, independently of the CLI product's
single-executable distribution policy. Executables default to static CRT;
shared libraries require shared CRT. Static libraries are PIC archives, with
their final runtime selected by the consumer. Executable consumers of direct
or transitive shared-library dependencies must select shared CRT to avoid a
second runtime instance. Artifact names/startup/PIC/link flags come from the SDK
provider, not OS branches in the CLI. Native LLVM/platform `ar` is explicitly
selected and hashed; compiler drivers own linking.

`dependencies` names project library targets. The driver builds them in
dependency order, rejects cycles/unknown/executable dependencies and propagates
C++ link requirements. SDK library names use `sdk_libraries`; optional
`sdk_library_linkage` selects static/shared artifacts declared by the provider,
defaulting to target runtime linkage. Static archives do not embed dependency
libraries: executable/shared consumers resolve their transitive dependencies.

With an explicitly selected Full SDK, a `sdk_libraries` name in
`full.components` uses that component's policy instead of the flat artifact
lookup. Its `compile_cxx` options apply only to that target's C++ sources.
At the final link, the component selects the driver as needed and supplies
ordered `link_argv` at `@LIBRARIES@` and `system_link_argv` after the base
command. A component must provide the final CRT linkage; an explicit
`sdk_library_linkage` override may not switch it to a different CRT domain.
For example, `["crtui_skia", "crtweb_view"]` supports a shared CRT target
even though the UI Skia companion is an archive. The component policy does
not change Dev or ordinary flat SDK library resolution.

Shared SDK/port selections, including an explicit `sdk_library_linkage: "shared"`
on a transitive static-library dependency, require the final executable's
`runtime_linkage: "shared"`. The complete closure is checked before configure
writes a local binding or build creates outputs; rejection preserves an unresolved
lock. A shared runtime may consume static SDK/port libraries. The SDK owns C
startup/runtime/search argv; CLI validation does not compensate for an incorrect
producer policy. [Linux candidate evidence](../acceptance/sdk_install_acceptance.md#linux-c-shared-candidate-consumer-replay-2026-11-20)
retains the legacy public SDK's unqualified shared control separately.

`ports` (experimental, CLI-owned, per target): `[{"name":"zlib","provider":"sdk"}]` or
`[{"name":"zlib","provider":"port","build_key":"<64 hex>"}]`. The provider is always explicit,
one per port per project; provider `port` consumes the verified item `CRT_HOME/ports/store/<key>/`
in place of the SDK's library, and a closure that also lists the SDK library the port replaces
(`sdk_libraries`) is refused. Record: [acceptance](../acceptance/sdk_install_acceptance.md#project-provider-choice-and-consumer-proof-d3-step-5-linuxx86_64-2026-11-08).

Use `.c` for C99, `.cpp`/`.cc`/`.cxx` for C++17. Source/include paths must remain
inside the project after resolving symlinks; output symlinks are rejected.
Target names are unique across build/test targets. Legacy format-0 `application`
declarations are read for migration; `application` and `targets` cannot coexist.
The driver caches requested target steps using the command, SDK/tool identity
and input/header content; changed inputs invalidate the affected steps.
Optimization remains O1 with debug info, separate from SDK profiles.
Tests have an executable main and a bounded `timeout_seconds` (1..3600).

`build --target <name>` builds one target and its dependencies; plain build
builds all declared targets. `test --target <test-name>` selects a test.
`run --target <name>` requires an executable; libraries cannot be run.
Without a run target, the first executable declaration is selected.

## SDK Store and Exact Inputs

Every host uses `$USER_HOME/.crt/sdks/<sdk-id>/` as the default SDK installation
root. CRT PAL resolves the home (`HOME` on Unix, `USERPROFILE` on Windows).
There is no XDG/AppData/Application Support default for SDKs. The driver never
falls back to its working directory if home is unavailable.

`configure --sdk <ref>` selects an SDK published by `sdk install` (directory `<version>-<content12>`) by that name or
by 8–64 lowercase hex digits of its content identity. Every supplied digit
must match: references longer than the 12-digit directory suffix are checked
against the full installation receipt identity, followed by the normal SDK
content/provider verification. Without `--sdk`, `--sdk-id` or `--sdk-root`, the installed SDK is used
only when exactly one fits the project (manifest's `sdk.profile` and `sdk.version`, this host's target); none or several
is an error that lists the candidates, so a project never follows a moving default. The directory name must equal the
version and content identity the SDK proves, so a renamed or substituted directory is refused. `--sdk-id <relative-id>`
(any directory under the root, traversal and escaping symlinks rejected) and `--sdk-root` remain local handoff
selections; the three options are mutually exclusive. A SDK installed from a release manifest that names a toolchain contract keeps that contract at
`$USER_HOME/.crt/sdks/.contracts/<directory>.json`; `configure` then needs no `--sdk-contract` (the lock records
`contract_source: store` and the digest, `.crt/local.json` no path). Dev supports the existing explicit provider option.
A contract that refers to the host's OS SDK (`@OS_SDK@`, `os_sdk.kind`) is completed on this host (`xcrun`, or
`CRT_WINDOWS_SDK_LIBPATH`, or `--os-sdk <directory>`); the location is local state and never locked.
Explicit pinned acquisition is defined below; general channels/GC remain later work.

`new <dir>` defaults to `dev`; `new <dir> --sdk-profile full` writes
`sdk.profile: full`. A Full project uses a verified installed `06-web` SDK
and its stored contract. It cannot select Dev, use an unpacked handoff root,
or replace the provider at configure time. A Dev project cannot select Full,
even with an exact `--sdk` identity. Both profiles can share a version and
store without a lock format change; no install migrates a project lock.

### Installation receipt (CLI-owned format 1)

New installations record `.receipts/<directory>.json` outside the immutable SDK
payload. Schema `crt-cli.sdk-install-receipt`, format 1, contains `sdk` (the
exact version, full content SHA-256 and directory) and `contract`: either null
(explicitly none at installation) or `{"sha256":"<installation-time-pin>"}`
(that file is required). The digest comes from the independently pinned release
manifest/verified install request, not from reading the current stored file.
This does not change SDK install metadata, native-provider or lock formats.

Full installations require a pinned release manifest and its separately
hashed portable contract. The install metadata must identify native
`full` / `06-web`, including the `full.json` path and digest. The receipt
adds a `full` object containing profile, stage, target, sidecar digest and
producer commit. Verification and selection refuse a missing or mismatched
Full binding. Dev receipts are unchanged.

`sdk verify` validates SDK content plus receipt identity, required presence,
contract bytes/format/portability and SDK binding. Fresh store-based configure
uses that receipt pin, so a valid-looking modified contract cannot be adopted
as a new project pin. An explicit provider cannot replace a known installation
pin; an installation without a contract can still use an explicitly pinned
external provider. Local handoff roots remain explicit developer inputs.

Ordinary reinstall is idempotent and preserves required contract state. A
contract may be added to a receipt-marked installation that previously declared
none, but an already known contract pin is immutable. The SDK is published by
one directory rename; contract/receipt files use temporary writes and atomic
renames, with the receipt as final commit record. A crash between publications
fails closed rather than accepting partial metadata. `sdk recover` sweeps only
dead-writer contract/receipt temporaries; it never invents missing trust pins.

Existing SDK directories without receipts are legacy/untrusted for store-based
selection. Explicit recovery is:

```text
crt-cli sdk repair <sdk-directory> --archive <original-archive> --release-manifest <original-manifest> --release-manifest-sha256 <trusted-pin> [--store <dir>]
```

Repair verifies the original manifest's archive/contract sizes/digests, extracts
and validates the archive, and requires its full identity to equal the named
existing SDK and actual installed bytes. It restores metadata only; SDK payload
and project locks are unchanged. Raw archive SHA alone is insufficient for
repair. A known receipt cannot be downgraded or assigned a different contract;
it can gain the first contract after an interrupted explicit addition. Missing
legacy receipts are established only from these pinned release inputs. Unknown,
malformed or symlinked receipts are refused for manual diagnosis, not silently
rewritten. Losing/changing a required contract can be repaired with its original
pin. None of these local digests authenticates an official publisher.

Older CLI versions do not enforce receipts; they are not qualified readers of
this store policy. The earlier [shape-only guard](../acceptance/sdk_install_acceptance.md#sdk-verify-covers-the-stored-contract-linuxx86_64-2026-11-05)
keeps its original evidence; the receipt increment has its own native record.

`new` writes sources and an unresolved format-1 `crt.lock` without acquiring an
SDK. Lock format 0 is no longer read: `build`/`test`/`run` refuse it and say to run `configure` again; a lock is never
migrated implicitly. Explicit configure writes `state: local-experiment` with exact version,
profile, target, provenance, full SDK inventory, provider hash and tool/resource
hashes, and `source` (`store` with the SDK `sdk_directory`, or `handoff`). A store selection keeps no machine path: it is
found again through the store by its locked identity, and is an error if that SDK is no longer installed. Absolute
paths (handoff SDK root and external tools) stay in ignored `.crt/local.json`. A dirty SDK is rejected
unless `--allow-dirty-sdk true` is explicitly selected; that choice and the true
dirty provenance are locked. It is an unpromoted local experiment, never a clean
release claim. The repository lock remains unresolved.

Experimental, CLI-owned: `crt-cli port lock` may add `ports` (name, build key, manifest digest, SDK content identity) to a
local-experiment lock to pin the project's source-built ports; a lock with `ports` is enforced at every build and `configure`
keeps it only for the same SDK. See the [pin record](../acceptance/sdk_install_acceptance.md#crtlock-port-pins-d3-linuxx86_64-2026-11-09).

The native D3 executor supports Linux, macOS and Windows for the single pinned zlib recipe. Windows uses the adapter's PE
layout (`libz.so.1.3.1` plus its links), forward-slash shell paths, job-local `AR`/`RANLIB` scripts and the explicit Windows SDK
import-library directory; its build key binds the content of `kernel32.lib` and `synchronization.lib`; the audit reads PE images. See
the [Windows policy](../design/source_port_adapter.md#9-windows-adapter-policy-2026-11-09) and
[acceptance](../acceptance/sdk_install_acceptance.md#source-port-d3-windowsx64-implementation-and-replay-2026-11-09).
macOS uses the adapter's dylib
layout, relocatable `@rpath/libz.1.dylib` install name, declared archiver/sibling ranlib and explicit OS `SDKROOT`.
The macOS build key also binds `SDKSettings.json`; Linux key serialization is unchanged. These are CLI-owned
experimental executor/audit policy extensions, not new recipe/SDK/lock formats. See the
[macOS policy](../design/source_port_adapter.md#8-macos-adapter-policy-2026-11-09) and
[acceptance](../acceptance/sdk_install_acceptance.md#source-port-d3-replay-macosarm64-2026-11-09).

### Explicit pinned HTTPS SDK source (experimental format 0)

The CLI owns `crt-cli.sdk-source`, format 0. It is a caller-trusted acquisition
input, separate from producer release manifests with archive install metadata format 1,
portable compiler policy format 1 and the format-1 project lock. It defines no
channel, registry, default publisher or new SDK profile. Replace the placeholders
in this input template with independently trusted values:

```json
{
  "schema": "crt-cli.sdk-source",
  "format": 0,
  "ca_file": "/absolute/trust/ca.pem",
  "ca_sha256": "<64 lowercase hex digits>",
  "manifest": {
    "url": "https://example.test/releases/release-manifest.json",
    "sha256": "<64 lowercase hex digits>",
    "size": 1696
  },
  "archive": {
    "name": "crt-example-linux-x86_64-dev.tar.xz",
    "url": "https://example.test/releases/crt-example-linux-x86_64-dev.tar.xz"
  },
  "contract_url": "https://example.test/releases/crt-example-linux-x86_64-dev-toolchain.json",
  "sdk": {
    "version": "example",
    "content_sha256": "<64 lowercase hex digits>",
    "contract_sha256": "<64 lowercase hex digits>"
  },
  "timeout_seconds": 60
}
```

Unknown input fields are rejected. Source files are bounded to 64 KiB; CA files
must be absolute regular files of at most 1 MiB matching their pin. URLs require
HTTPS without credentials, query or fragment. Redirects are not followed unless the
source names an explicit allow-list (below); peer/host verification is always enabled
at every hop, minimum TLS is 1.2 and the supplied PEM is the trust input. Metadata is bounded to 1 MiB, contracts to 16 MiB and compressed
archives to 2 GiB. Timeout defaults to 60 seconds and accepts integer 1–3600.
Optional `redirect_policy: "github-release"` or `redirect_hosts: [<authority>...]` (mutually
exclusive, at most 8 entries) and `max_redirects` (1-5, default 3) enable the restricted
redirect policy of `fetch`; see "Restricted HTTPS redirects". Producer install metadata
separately bounds extraction. Archive/contract names
must be distinct plain file names; internal acquisition names are reserved.
The `sdk.profile` field is optional and defaults to `dev` for existing
descriptors. Explicitly use `"profile": "full"` in the `sdk` object to
acquire the native Full candidate. A project/source profile mismatch fails
before fetching. Offline reuse requires the same profile, content and
stored contract as the descriptor.

Optional `publisher` authenticates the SDK archive with a caller-pinned key (the only trust input, never a downloaded key):

```json
"publisher": {
  "key_file": "/absolute/crt-release-publisher.pub",
  "key_spki_sha256": "<64 lowercase hex digits: SHA-256 of the DER SubjectPublicKeyInfo>",
  "archive_signature": {"url": "https://.../<archive>.sig", "size": 256, "sha256": "<64 lowercase hex digits>"}
}
```

The key file must be an absolute regular file of at most 64 KiB; the signature is at most 1024 bytes and is fetched first under its own
size/SHA-256 pin (same CA and redirect options), so a missing or changed signature stops before the archive is requested. The archive is
then fetched with `fetch --publisher-key --signature` (detached RSA-PSS, SHA-256, MGF1-SHA256, salt 32, RSA 2048-4096) and the resulting key
fingerprint must equal `key_spki_sha256`. Any failure removes the staged bytes and publishes nothing. On success the acquisition record has
`publisher_authentication: "signature_verified"`, `publisher_key_spki_sha256` and `publisher_signature_sha256`. Without `publisher` it stays
`not_verified`. Only the archive is authenticated (its bytes are what the release manifest pins); the manifest and contract keep their digest pins.
`sdk install` and `sdk repair` accept the same authentication for local files: `--publisher-key <public.pem> --signature <file>
[--publisher-key-spki-sha256 <hex>]` (key and signature together; the fingerprint pin needs them). The archive must hash to the digest the
command was pinned to (release manifest or `--archive-sha256`) and that digest must carry a valid RSA-PSS signature by the given key;
otherwise nothing is installed. A verified install adds `publisher_authentication: "signature_verified"` and a `publisher` object (key
fingerprint, algorithm, archive digest) to its result; without the options the result is unchanged and carries no such field.
An already installed matching SDK is reused without network access; the record then says the signature was not re-checked and stays
`not_verified`. `redirect_policy`, `timeout_seconds` and the reserved acquisition name `publisher-signature.bin` apply as for the other downloads.

`crt-cli sdk acquire --source <file> [--store <absolute-dir>]` validates the
expected SDK/contract identity against an existing installed receipt and actual
SDK inventory. A compatible exact match needs no network access, even if the
URLs are unavailable. The declared CA file/pin must still be available. This
path verifies caller-declared content pins; it does not claim to have retrieved
or reauthenticated the remote manifest. Missing/modified metadata is refused,
never repaired implicitly. No persistent raw-download cache is introduced.

The CRT release envelope has no required top-level `format`; format 1 belongs
to the selected archive's `install` object and is checked before asset downloads.
When absent, the CLI fetches pinned metadata, checks version/native target/dev
profile/content and contract pins before fetching assets, then fetches the
contract and archive with metadata sizes/digests. Native `fetch` and the ordinary
release-based `sdk install` are reused; no external curl, Python or shell is
executed. Downloads are private PID-owned `.staging` transactions. Normal failure
removes the transaction; `sdk recover` preserves live writers and reclaims dead
ones after interruption. Installed SDK payload/receipt rules remain unchanged.
No retry loop, automatic policy repair or in-place SDK replacement is performed.

An unresolved first `build` (or explicit `configure`) accepts `--sdk-source
<file>`. Ignored `.sdk.json` may declare absolute `sdk_source` alongside its LLVM
paths. Explicit SDK selectors replace the defaults' selector; a source cannot
be combined with another SDK/provider selector. The expected source version
must satisfy `crt.json`, and tools are checked before network access. A bound
build ignores changed local defaults and refuses explicit configuration flags.
`new` remains source-only. Acquisition may publish a valid reusable SDK before
a later compilation fails, but project pins are published only after successful
build. Provider paths/flags remain producer-owned.

The source descriptor pins exact inputs; it is not official publisher
authentication. Acquisition results record source/manifest/CA digests, fetched
URLs/sizes/digests and `publisher_authentication: not_verified`; the project lock
continues to pin installed SDK/contract/tool identities with its existing schema.
Official default acquisition still requires approved trust inputs and producer
promotion. The [Linux evidence](../acceptance/sdk_install_acceptance.md#pinned-https-sdk-acquisition-linuxx86_64-2026-11-06)
owns exercised combinations and remaining native-host gates.

### First build without configure

`build` can bind an unresolved format-1 project created by `new`, using a
compatible installed SDK and explicit external LLVM declarations. Supply
`--cc`, `--cxx`, `--linker`, `--ar` as absolute native executable paths on the
first build or declare them in ignored `.sdk.json` (`--sdk-config <file>` is
also accepted). First-build flags follow configure's per-key override rules;
`--target` remains a build target, never a toolchain input. The same optional
SDK/provider/OS-SDK inputs as configure are accepted, including explicitly
pinned local developer handoffs. The default path selects the only fitting
installed native `dev` SDK; `--sdk <ref>` resolves ambiguity explicitly.
No compiler or SDK is discovered on PATH or bundled. SDK downloads require
an explicit pinned `--sdk-source` input; promotion remains a producer operation.

Only `lock_format: 1, state: unresolved` without a selection and without
`.crt/local.json` qualifies. Other lock formats, malformed/duplicate-key locks,
resolved locks missing local state and partially published bindings are never
re-resolved implicitly. Missing SDKs/tools or ambiguity are actionable failures.
`test` and `run` continue to require an existing binding; run `build` first.

SDK/contract/tool validation and compilation finish before initial binding
publication. The CLI stages local metadata and a resolved lock, publishes local
paths first and the lock last. An ordinary publication error removes its own
staging and newly published local state; the unresolved lock is not truncated.
A process interruption between publication renames leaves an incomplete binding
that subsequent builds refuse; inspect it and use explicit configure to recover.
This is not a power-loss durability or concurrent same-project build guarantee.
Build outputs may remain after failure and are independently keyed for reuse.

After success, the normal format-1 lock pins SDK/content/provider/provenance and
LLVM/resource identities. Subsequent plain builds use that exact selection,
ignore changed `.sdk.json` defaults and refuse changed toolchain/SDK bytes.
Configuration flags on an already bound/incomplete project are refused: explicit
`configure` is the operation that changes a binding. The build JSON/receipt
keeps its existing schema and `selection` fields; no new producer or project
format is introduced. Native evidence belongs to
[SDK installation acceptance](../acceptance/sdk_install_acceptance.md#first-build-without-configure-linuxx86_64-2026-11-06).

### Local `.sdk.json`

`.sdk.json` (ignored by git, also in the `.gitignore` written by `new`) records
this machine's SDK handoff and host tools so `configure`, or an unresolved
project's first `build`, needs no flags. It is
local state, never a lock and never committed. Format 0 is a flat JSON object:

| Key | Meaning |
| --- | --- |
| `format` | must be `0` |
| `sdk` / `sdk_root` / `sdk_id` | a published store SDK reference, an absolute handoff path, or an id under the SDK store (mutually exclusive) |
| `sdk_contract`, `contract_sha256` | provider JSON path and its exact SHA-256 |
| `cc`, `cxx`, `linker`, `ar` | absolute external tool paths (the `ld.lld` name is preserved) |
| `allow_dirty_sdk` | boolean; `true` only for an unpromoted local experiment |
| `seed`, `origin` | informational strings (the previous CLI executable, where the values came from); `configure` ignores them |

`configure` reads `<project>/.sdk.json`, or the file named by `--sdk-config
<path>`, as defaults. Explicit flags override per key, and `--sdk-root` /
`--sdk-id` / `--sdk` / `--sdk-source` replace the file's SDK selection instead of conflicting with it.
Unknown keys, relative tool paths and a wrong provider digest are rejected. The
file only supplies inputs: everything is still verified and the resulting
identities are written to the project lock.

## Producer-owned Native Policy

CRT exports `crt.experimental.native-toolchain`, **format 1**, from installed
SDK wrappers. The exporter is producer tooling, not a CLI runtime dependency.
Format-0 providers are rejected rather than implicitly migrated. The Dev SDK
must declare `crt-platform-queries-1` and `json-sha2-1` capabilities.

The provider binds the full SDK inventory and packaging provenance; `modes`
contains C/C++ compile/link argv for `executable-static`, `executable-shared`,
`static-library` and `shared-library`, with a native archive argv for archives.
Typed slots carry SDK/resource roots, source, objects, output/name, project
include/compile options and selected libraries. The producer owns ABI, startup,
runtime ordering, PIC and artifact naming. Every workflow checks exact selected
bytes before executing external tools. Local hashes are pinning, not publisher
authentication or complete attestation of the vendor SDK/tool runtime.

On macOS the provider records an explicit external vendor SDK and `-isysroot`
for libSystem/linker lookup while retaining `-nostdinc`/`-nostdinc++` and CRT
headers. It is not permission to add host standard headers or a host C++ runtime.

## Public Editor API (version 1)

This bounded CLI-owned API uses an installed native Dev SDK and an existing
format-1 project binding. It changes neither the producer policy nor the
project lock format. Initial native qualification is Linux/x86_64; extension
adoption, clangd and other native hosts retain their own acceptance gates.

```text
crt-cli capabilities --json
crt-cli project info --project <directory> --api-version 1 --json
crt-cli export compile-commands --project <directory> --output <file.json> --api-version 1 --json
```

`--project` defaults to the current directory. `--api-version` defaults to 1
on these three commands only; an unsupported version is refused before reading
project inputs. Consumers must discover `data.api_versions` and the named
entry in `data.commands`, then validate the returned schema/format. Neither
help text nor the development version string is a capability check. Additive
fields may be ignored; unknown required API/schema/format versions must fail
clearly. A changed required field or semantic contract needs another version.

### Capability discovery

`capabilities --json` returns `data.schema: crt-cli.capabilities`, `format: 1`,
`api_versions: [1]` and the CLI version. `commands` advertises
`project.info`, `export.compile-commands`, `sdk.list` and `port.list`, with
their API/envelope or payload formats. `result` identifies the existing
`crt-cli.bootstrap-result`, format 1 envelope, `single-final-object` stdout,
child/log `stderr` and `job_events: false`. This works without a project, SDK,
external compiler or network. Streaming events remain a separate future D6
protocol, never interleaved with final JSON.
For export, `schema`/`format` identify the final response data;
`database_format: clang-json-compilation-database` identifies the separate
standard array file, which has no invented top-level schema/version fields.

### Read-only project information

`project info` returns `data.schema: crt-cli.project-info`, `format: 1`,
`api_version: 1`. A successful query describes the state; callers must inspect
`data.state`, even when the envelope has `ok: true`.

| Field | Contract |
| --- | --- |
| `state` | `unresolved` (no binding yet), `ready` (exact inputs and compile plan validated), or `incompatible` (missing/stale/unsupported bound inputs) |
| `project` | Canonical root, package, manifest format and byte SHA-256, SDK request |
| `lock` | Null when missing; otherwise path, exact byte SHA-256, recorded format/state |
| `selection` | Full verified existing lock selection when ready, otherwise null; includes SDK content, producer provenance, policy and external-tool digests |
| `sdk` | Selected installed/handoff root, stored/explicit contract path, profile and target when ready; otherwise null |
| `tools` | Ready-state declared native compiler/linker/archiver and resource paths; identities are in `selection.tools` |
| `build_directory`, `executable` | Absolute native output directory and first non-test executable path; executable null until a ready plan exists |
| `targets` | Validated targets/tests with name, kind, runtime linkage, output path and file existence; not a claim that an existing artifact is current or runnable |
| `generated_header` | Native bootstrap header path and existence; queries do not generate it |
| `diagnostics` | Array of `{code,message}` explaining unresolved/incompatible prerequisites |

An incompatible response may retain partial project/target metadata; only a
ready response supplies a verified selection. Ready means planning is possible,
not that outputs or generated headers exist. Missing generated includes still
need the ordinary explicit build before parsing sources that include them.
No query chooses another SDK, installs/downloads anything, builds a port,
migrates a lock, creates a binding or writes project/cache files. SDK policy,
inventory, tool and port verification is the builder's existing validation;
the declared compiler may be queried for its resource directory. Changed local
defaults cannot override a bound lock.

### Compilation database export

The file is the [Clang JSON compilation database](https://clang.llvm.org/docs/JSONCompilationDatabase.html)
array, using `directory`, absolute `file`, absolute object `output` and
unescaped string-array `arguments`. Multiple entries for a source compiled
in different targets/modes are retained. All declared targets and tests are
included, in deterministic dependency order. There is no shell `command`
string, linker invocation, startup object or editor-side flag reconstruction.

The native builder and export share per-source flags and SDK placeholder
expansion, including the real driver, dependency-file flags, language standard,
SDK/resource/OS include paths, target macros and declared consumer options.
Target and sysroot policy comes from that SDK, not a guessed additional flag.
Compiler/archive/link children now explicitly use the project root as working
directory; `directory` records that same root. The exact execution argv and
directory participate in the cache key; older cache entries can rebuild once
without changing a project lock. Export does not execute the compile argv.

Only the explicitly requested database is written. Its parent must already
exist; the output needs a `.json` suffix and cannot replace project sources,
bindings, SDK/store/resource inputs or native outputs. Symlink destinations
and existing unrelated files are refused. An existing compilation database
can be atomically replaced through a unique sibling staging file, after the
entire plan and manifest/lock identities are rechecked. Failure preserves the
previous database and removes staging; no directories, generated headers,
SDKs or ports are created. There is no concurrent same-project editing or
power-loss durability guarantee; refresh after manifest/lock changes.

The normal final envelope reports `data.schema: crt-cli.compile-commands-export`,
`format: 1`, `api_version: 1`, `output`, entry count `entries`, manifest/lock byte
digests and the verified `selection`. Re-export after an explicit SDK/lock
change; stale inputs fail rather than silently refreshing pins.

### Errors and existing list results

New API usage errors exit 2 with `data.code` `invalid_arguments`,
`unsupported_command` (new subcommands) or `unsupported_api_version`.
Operational export errors exit 1 with `project_not_found`, `project_unresolved`,
`project_incompatible`, `output_conflict` or `output_error`. A missing project
directory/manifest is `project_not_found`; malformed or stale project contents
are described as incompatible by `project info`. Legacy/unexpected errors keep
their existing `failure`/`invalid_input` codes and nonzero status; diagnostic
message text is not a machine compatibility key.

All JSON commands, including successful/failed `build`, still emit exactly one
`{schema,format,command,ok,data}` envelope on stdout. Build compiler output and
application stdout are relayed to stderr. CLI errors have `data.code/message`;
workflow child failures retain `data.outcomes` with child exit/timeout status,
and CLI workflow exit 1. Do not interpret either a child failure or an
unresolved-state query as a JSON transport error. The payload fixtures in
`src/test/data/editor_api.json` and native `editor-test` exercise these distinctions.

No extra list API or payload version is introduced:

| Existing command | Format-1 final envelope `data` |
| --- | --- |
| `sdk list [--store <dir>]` | `store`, `sdks` array of directory/version/content12/path/has_contract/target/stage/profile records; listing metadata is not full identity verification |
| `port list` | `store`, `items` array of immutable build-key strings; no recipe execution or resolution |

Use the ready project query for exact selected identities; `sdk verify` and
`port verify` retain their own verification semantics. P0's native evidence and
editor adoption boundaries are recorded in [compatibility](../compatibility.md).

## Commands and Results

The [public editor API](#public-editor-api-version-1) adds `capabilities`,
`project info` and `export compile-commands`. These commands use the same
format-1 final envelope as the existing commands below.

`new <dir> [--language c|cxx] [--kind executable|static-library|shared-library]
[--runtime-linkage static|shared]` creates sources only. Existing commands are
`--help`, `--version`, `doctor`, `env`, `shell`, `fetch`, `configure`, `build`, `test`, `run`.
Configure requires SDK selection, provider path/hash, `--cc`, `--cxx`, `--linker`
and `--ar`. Subsequent commands use the locked local binding.

`fetch --url <https-url> --ca-file <pem> --output <file> --sha256 <hex> --size <bytes>
[--timeout <seconds>]` (2026-10-31) is the minimal HTTPS download primitive for the D1-07
gate, not an SDK installer. Every option except `--timeout` (default 60, at most 3600 s)
is required. The URL must be `https://`, name a host and carry no credentials; the CA
file is the **only** trust input (no system store, environment variable or default
bundle is consulted); the SHA-256 is 64 lowercase hex digits and the size, in
1..2 GiB, is both the cap and the expectation. libcurl with Mbed TLS runs with peer and
host verification always on (there is no option to disable them), TLS 1.2 or newer, no
proxy, no redirects unless an explicit allow-list is named (see "Restricted HTTPS redirects") and HTTP 200 only. The body is written to a staging file beside the
output, checked for size and digest, then renamed. Failure removes the staging file and
publishes nothing; an existing output is never replaced (exit 2, content untouched). Exit
2 is an invalid request (no network was used), exit 1 a transfer or verification failure
with `data.code` one of `tls`, `network`, `timeout`, `interrupted`, `http_status`,
`too_large`, `size_mismatch`, `digest_mismatch`. Success reports bytes, digest, HTTP
status and the trust settings, plus `integrity: pinned-digest` and
`publisher_authentication: not_verified`: a digest the caller pinned says the bytes match
it, not who published them.

Experimental explicit-key authentication adds paired options
`--publisher-key <public.pem> --signature <signature.bin>`. The caller supplies
a trusted PEM SubjectPublicKeyInfo RSA public key independently of the download;
the CLI has no official embedded key or key-discovery service. RSA keys must be
2048..4096 bits. The detached binary signature covers the exact downloaded bytes
using RSA-PSS with SHA-256, SHA-256 MGF1 and exactly 32 salt bytes. Other padding,
salt lengths, weak/private/malformed keys and mismatched signatures are rejected.
Key/signature reads are bounded to 16 KiB/512 bytes; invalid inputs fail before
network use. A signature mismatch returns exit 1 with
`publisher_signature_invalid`, removes staging and publishes nothing.

Successful signed fetch reports `publisher_authentication: signature_verified`
and `publisher.trust: explicit-public-key`, the algorithm and the SHA-256 of the
canonical DER SubjectPublicKeyInfo. This authenticates bytes to the explicitly
selected key; it does not label that key an official CRT publisher. Unsigned
fetch remains available and reports `not_verified`. Metadata may be fetched
and authenticated this way, but release-metadata schema, artifact binding,
expiry/replay protection, official key distribution/rotation/revocation and
in-memory executable attestation are not implemented. The local resource pin
check below compares executable file bytes. No production trust policy or
new SDK schema is assigned by this experimental primitive.

### Restricted HTTPS redirects (experimental, CLI-owned)

`fetch` and source-driven `sdk acquire` refuse redirects by default (`http_status` 301/302/...).
Public GitHub release assets answer with a redirect to GitHub's storage delivery host, so a
caller may opt in with exactly one of `--redirect-policy github-release` (fixed, reviewed
authorities `release-assets.githubusercontent.com`, `objects.githubusercontent.com`,
`github-releases.githubusercontent.com`) or `--redirect-hosts <authority[,authority...]>`
(lower-case `host` or `host:port`; the default port 443 is not written; no wildcard, IP literal
or empty entry), plus optional `--max-redirects 1..5` (default 3). The same options exist in the
SDK source as `redirect_policy`, `redirect_hosts` and `max_redirects`.

libcurl never follows. The CLI re-checks every hop: status 301/302/303/307/308 with exactly one
`Location`; the resolved target is HTTPS, has no credentials or fragment, no HTTP downgrade, and
its authority is allow-listed or equals the requesting URL's authority; no URL is revisited and at
most `max-redirects` hops are taken. Peer/host verification, TLS 1.2 minimum, the explicit CA, the
size cap and an overall timeout (shared by all hops) apply to every hop. Each hop restarts an empty
staging file, and the final bytes still need the pinned size and SHA-256 before publication. No
`Authorization`, `Cookie` or `Referer` header is ever sent. A signed storage URL's path and query
are never logged or reported: `data.trust.redirects` and acquisition provenance record only the
policy, allow-list, limit, hop count and the authorities visited. A refused hop is `data.code`
`redirect`; failures after a redirect keep their ordinary code (`tls`, `http_status`,
`too_large`, `interrupted`, `timeout`, digest/size mismatch). The allow-list is part of the
caller-trusted input; it is not publisher authentication.

## Child environment diagnostics (experimental format 0)

`env --profile control|app-build|app-run [--project <directory>]` reports the
same environment construction used by `execute`, without launching a shell,
building targets, writing project bindings or changing the parent environment.
It uses the normal result envelope; `data.environment_format` is `0`.
Human output is the diagnostic JSON, not a shell script to evaluate.

| Profile | Prerequisites | Child environment |
| --- | --- | --- |
| `control` | None; `--project` is rejected | Fixed PATH `/nonexistent`, locale `C`, bounded inheritance |
| `app-build` | Configured local project, verified SDK/provider/tools | Control values plus `CRT_SPAWN_NATIVE_WINDOWS=1` for Windows vendor tools; compiler roles use absolute executable paths |
| `app-run` | Same verified project binding | Control values, Windows `TEMP`/`TMP` or Linux Wayland session variables when present, and the selected SDK's runtime lookup policy |

`env --profile app-run --target <name>` selects the environment of one
executable (default: the first application). `run -- <args>` forwards
arguments without interpreting them as CLI options. For Full applications
using `crtweb` or `crtweb_view`, `run` and `test` bind
`CRTWEB_HOST`, `CRTWEB_PROCESS_DIR`, `FONTCONFIG_FILE`,
`CRTWEB_FONT_DIR`, and `CRTWEB_PRIVATE_LIB_DIR` from the selected installed
SDK. Use `CRTWEB_HOST` in `WebView::launch`. The C API can use its normal
process-directory setting or the declared environment. None of these paths
come from the caller's environment, and unrelated targets do not get them.

On Windows the direct Web C API needs its declared `dll_search` in the
app child's PATH before PE loads the public DLL. For the out-of-process
WebView, the CLI exposes the validated `CRTWEB_WORKER_DLL_SEARCH` list for
the application's worker launcher instead of exposing private Web DLLs to
the application loader. The packaged browser sample sets its worker PATH
from the installed host location. No global library search path is changed.

`fixed` contains computed variable values. `inherited_names` lists present
names from `HOME`, `USERPROFILE`, `TMPDIR`, and `SystemRoot`. Windows `app-run` also inherits
`TEMP` and `TMP` when present, so applications keep the caller's temporary
directory instead of falling back to the user profile. Linux `app-run`
also inherits `XDG_RUNTIME_DIR` and `WAYLAND_DISPLAY` when present, for both
`run` and executed test targets. These two variables let the application
connect to the caller's Wayland session. Diagnostics display inherited names
only. Other ambient variables, including PATH, compiler/loader inputs
and credentials, are excluded from children. `control` describes helper-child
construction, not the environment of the already-running CLI. This filtering
is not an OS sandbox; inherited home paths can still affect tool behavior. The list is what the CLI passes: the operating system may add its own
variables to a new process (Windows/arm64 adds `PROCESSOR_ARCHITECTURE`; Windows/x64 did not in the measured run), and CRT's Windows runtime removes its own spawn-bootstrap variables from a child's
environment (CRT `d12e210`). The native suite tolerates only the OS-added name.
Windows runtime directories must be absolute UTF-8 paths without semicolons;
search-list delimiters cannot represent a semicolon inside a directory name.

Project profiles include the exact existing `selection`, separate `build_host`
and canonical project path. Only `app-build` lists compiler executable roles.
Validation reuses `Toolchain::load`, including SDK inventory, provider and tool
digests and the native compiler resource-directory query; it requires installed
development inputs even for the `app-run` diagnostic. It does not inspect a
packaged application's mapped library closure. Runtime-only package acceptance remains
separate. No SDK acquisition, tool discovery or host-tools identity is invented.

The independent `port-build` profile and non-interactive `shell` are described
below. Interactive terminal handling and the general source-port recipe engine
remain unimplemented. No producer SDK schema or official trust policy changes.

`--json` emits one `crt-cli.bootstrap-result`, format 1, with command/ok/data.
Child stdout is bounded at 8 MiB and relayed to stderr; result JSON remains
parseable. Private child environments preserve only explicit user-home/temp/OS
root variables plus fixed PATH/locale, not loader/compiler injection variables.
Timeouts own a process group and retain child exit/signal/truncation outcomes.
Normal completion also kills remaining members of that owned process group.

**Cancellation (POSIX hosts).** Because each child has its own process group,
a signal to the CLI or to the terminal's foreground group does not reach it.
From its first child on, the CLI catches SIGINT, SIGTERM, SIGHUP and SIGQUIT
(a signal ignored on entry stays ignored). While it owns a child, it forwards
the signal to each owned group, sends SIGKILL after a grace period of two to
three seconds if a child is still there, and then exits with status
**128 + signal**. No final JSON result is written, and no output of a canceled
child is published. Between two children, or after the last one, there is
nothing to forward and the CLI exits with the same status at once, without
cleanup, as an interrupted command. Before the first child, and in commands
that start none, these signals keep their host action. SIGKILL of the CLI cannot be
handled and leaves its children running. A child that moves itself or its
descendants to another process group is outside this contract. The status is
an exit code, not a signal termination. That choice was made against SDK
`v0.5.0-rc.2`, whose `raise()` only emulated delivery. CRT
[delivers it for real](https://github.com/webos21/crt/blob/main/docs/design/signal_delivery.md#sending-a-signal-and-default-actions-2026-11-27)
since 2026-11-27; ending by the signal instead can be revisited once the pinned
SDK contains that change.

**Windows console cancellation (requires the CRT console bridge).** A CLI built
with the corrected SDK receives console Ctrl-C as `SIGINT` while it owns a job.
It forwards `SIGTERM` to the owned Windows group through the CRT child channel,
then applies the bounded forced group cleanup when needed. The CLI reports the
original cancellation as exit **130** and emits no final JSON result. Console
Ctrl-C, programmatic `SIGTERM` from a CRT parent, and an editor stopping a task
have separate acceptance. See the [CLI 0.6.0 release plan](../guides/cli_0_6_0_release_plan.md)
for the candidate and runtime gates.

`out/native/last-build.json` records target kinds/linkage, artifact hashes,
compiler/archive/link argv and outcomes. Bootstrap doctor checks C++ exceptions,
local new/delete ownership through public `dladdr`, compression and HTTP/TLS
initialization, and reports the PAL SDK store/image list. The doctor itself does not use
the network, so its HTTPS check stays `not_run` (`fetch` is exercised separately), and
authenticated executable integrity stays `not_verified`. SDK installation,
self-upgrade, general package resolution/deployment and public release are not
implemented by this contract increment.

### Independent host environment (experimental format 1)

CRT owns [`crt.experimental.host-tools`, format 1](https://github.com/webos21/crt/blob/main/docs/design/host_tools_contract.md).
It is independently versioned and contains CRT-native mksh, toybox, separate awk,
make, explicit applet aliases, runtime dependencies and notices. The CLI validates
the explicit manifest pin, execution host, complete payload, alias dispatchers and
executable permissions before constructing an environment. Unknown schema/host,
changed bytes, missing tools and escaping links fail without a host fallback.
This local-only artifact does not alter the target SDK/provider formats.

```sh
crt-cli env --profile port-build --host-tools /path/to/tools \
  --host-tools-sha256 <manifest-sha256> --work-root /path/to/new-job
crt-cli shell --host-tools /path/to/tools --host-tools-sha256 <manifest-sha256> \
  --work-root /path/to/new-job --script /path/to/script.sh \
  --directory /path/to/existing-working-directory --timeout 180
```

`env` validates and reports; it creates no job. `shell` requires a script, a new
work directory with an existing parent, and a timeout in 1..3600 seconds (default
180). The fresh job rootfs links `system`, `bin`, `usr` to the immutable bundle
and creates writable `tmp`, `data/local`, `data/local/tmp`. Parent-directory links
are resolved before rejecting jobs inside immutable inputs. Windows requires
real directory links/Developer Mode; the CLI never changes that setting.
The job remains caller-owned scratch after execution; no automatic store GC.

PATH contains only the bundle's physical `system/bin`. `CRT_ROOTFS` selects the
job overlay; `SHELL`/`CONFIG_SHELL`, `MAKE`, `AWK` use the bundle's virtual
`/system/bin` paths. GNU make also receives `MAKEFLAGS=SHELL=/system/bin/sh`
(`sh.exe` on Windows), avoiding physical shell-path splitting. Temp variables
point inside the job; ambient PATH, MAKEFLAGS, CRT_ROOTFS and compiler/credential
variables are excluded. As for other profiles, home/OS-root names are bounded
inheritance and their values are not printed. Filtering/rootfs mapping is not
an OS sandbox for scripts.

Optional `--project <configured-dir>` verifies the existing native SDK/provider
binding, records its exact selection separately from host-tools identity and
sets `CRT_SYSROOT`. Without it the environment is SDK-free. No compiler-wrapper
bridge, recipe engine, target execution or cross-target build support is implied;
those belong to D3. Child cwd uses `posix_spawn_file_actions_addchdir_np`, leaving
the parent unchanged. JSON data retains child stdout, exit_code, timed_out and
output_truncated; exit 124 denotes timeout, other child exits propagate. This is
non-interactive; terminal/session UX and adversarial process escapes are outside
the bounded owned-process-group contract.

### Scoped doctor and bootstrap resource pins

`doctor` defaults to `--scope self`, requiring no SDK/compiler. `doctor --bootstrap`
retains its existing result for old callers. Plain self diagnosis reports
integrity `not_verified` and HTTPS `not_run`. Additional scopes are read-only:

- `doctor --scope environment --host-tools <dir> --host-tools-sha256 <hex>` checks
  the selected tools and aliases, with execution `not_run`; it needs no target SDK.
- `doctor --scope project [--project <dir>]` validates the current manifest,
  SDK/provider/tool binding through app-build diagnostics. For a new project
  with an unresolved format-1 lock, it reads the ignored `.sdk.json` and
  checks first-build inputs with the same SDK selection and LLVM validation
  as `build`. An installed SDK and valid tools yield `first_build_inputs: pass`,
  `manifest_sdk_tool_binding: not_bound`, `compile_link_run: not_run` and a
  `next_step`. A configured `sdk_source` requires an explicit `build` or
  `sdk acquire` and is never accessed by doctor. Bound projects retain the
  existing result and ignore first-build defaults. Doctor may query the
  declared compiler's resource directory. It does not compile, acquire an
  SDK, write project state or diagnose a packaged application's closure.
- `doctor --scope self --resources <dir> --resources-sha256 <hex>` validates a
  `crt-cli.bootstrap-resources`, format 1 manifest and its complete regular-file
  inventory, target, executable filename and explicit trust-data declaration.
  The running executable's file hash must match the selected package. Success
  reports `executable_integrity: pinned-file-match`; this is not memory attestation.
  Paired `--publisher-key`/`--signature` authenticate the exact manifest with the
  same explicit RSA-PSS policy as fetch. Without them publisher authentication
  remains `not_verified`; a local pin alone is not publisher identity.

The producer-only `tools/create_bootstrap_resources.py` assembles one executable,
dependency notices/provenance and optional `share/trust/ca.pem`, refusing named
output replacement, symlinks or overlap with immutable inputs. It is not executed
by the product. Current packages include the CLI's own Apache-2.0 license and
the linked liblzma dependency's xz notices/recipe as well as CRT/LLVM/curl/
Mbed TLS/zlib/nlohmann-json records; missing required records prevent publication.
This corrects package contents without changing bootstrap-resources format 1.
External pins/public keys/signatures remain separate from the
inventory. `fetch` still requires an explicit `--ca-file`; it never implicitly
adopts a package CA. No helper/launcher is needed by this package. Installation,
self-upgrade, official release metadata/expiry/key policy and native release
qualification remain separate gates. Evidence and exact limits are in
[D1 host-environment acceptance](../acceptance/host_environment_acceptance.md).
