# CRT-CLI history: November 2026

This is a retrospective, not a current support matrix. The
[original November work log](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L111-L1819)
retains the exact inputs and all failure/positive controls. See the
[archive index](README.md#exact-source-and-recovery) for recovery.

## D0-D2: independent inputs and first build (November 1-6)

- Closed technical D0 bootstrap on recorded native pairs and selected CRT's
  canonical common-source candidate without promoting it. D1 split
  mksh/toybox/awk/make, resource pins and scoped Doctor from the target SDK.
  Replays retained collisions between private tool dependencies and the
  host search path. The macOS private-dylib gate proved actual installed
  resolution, not just package presence. Windows owned-descendant cleanup
  fixed a timeout where a reaped leader did not imply an empty process tree.
- D2 installed local archives into an immutable, shared store, paired an SDK
  with its portable toolchain contract, and selected by exact identity.
  Receipts guard against same-content/different-contract replacement and
  explicit repair preserves existing locks. Native collision, missing or
  changed policy and restricted replay evidence is keyed by host, not inferred
  from one run. The Windows/x64 concurrent-install access violation was traced
  to CRT libunwind losing nonvolatile XMM state across catch; the producer
  fix and rebuilt SDK, rather than a CLI workaround, cleared the replays.
- Unresolved projects gained first-build selection, explicit declared LLVM/OS
  SDK inputs and caller-pinned HTTPS acquisition that reuses installed
  identities. Explicit configure changes an existing project binding;
  successful first build publishes the initial lock. No floating selection,
  self-upgrade or Full SDK installation was adopted.

Evidence: [bootstrap](../acceptance/bootstrap_acceptance.md),
[host environment](../acceptance/host_environment_acceptance.md),
[SDK transactions and native replays](../acceptance/sdk_install_acceptance.md),
and [compatibility](../compatibility.md).

## D3: bounded zlib source port (November 6-10)

- Added verified archive extraction, a constrained recipe reader and
  declared host-tool execution for upstream zlib 1.3.1. The build key and
  audited port store bind the source, SDK, tools and options; a project
  chooses the SDK or port provider explicitly and can lock the exact port.
  Static/shared output, relocation and actual loaded provider are separate
  proofs. An independent Python oracle compares selected behavior and
  ignores only documented intentional output differences.
- Linux/x64, macOS/arm64 and Windows/x64 native evidence closed the bounded
  contract. The Mach-O adapter verifies the install name and removes
  producer paths; the Windows adapter uses native PE layout rather than
  Linux naming assumptions. Later integration covered Windows/arm64 with
  signed Host Tools. Other recipes were not silently added to D3.

Evidence: [D3 adapter policy](../design/source_port_adapter.md) and
[adoption record](../compatibility.md#d3-bounded-adapter-adoption-2026-11-09).

## Published Previews and hosted gates (November 10-25)

- Native CLI Previews replaced repository-carried binaries. Restricted
  GitHub release redirects require opt-in; caller-pinned CA/digests and
  detached publisher signatures are validated separately. Authentication
  expanded from `fetch` to acquisition, install and repair, with native
  wrong-key, signature and failure controls. Old Linux loader coverage was
  retained as a separate Ubuntu 24.04 job after the SDK repair.
- CI required one `CI gate` across host legs, with a documentation-only path.
  Five native targets eventually ran redirect and port integration with
  signed SDK/Host Tools inputs; the Linux x64 target retained both Ubuntu
  qualification legs. Windows/arm64 large-output relay fixed the earlier
  D1 timeout before its workflow-built Preview passed D1 32/32. Windows/x64
  separately verified actual private DLLs using local shared AWK; its public
  Host Tools bundle was not an all-shared release.
- Staging, offline owner signing and approval-gated finalization became
  separate. The hosted gate denied an unsigned approved draft. November 25
  public Linux/x86_64 download matched the receipt and both detached
  signatures; the recorded CI pin promotion was a separate check. A physical
  Raspberry Pi replay was device evidence, not a wider loader release claim.

Evidence: [Preview releases](../acceptance/preview_acceptance.md),
[CI acceptance](../acceptance/ci_acceptance.md),
and [offline signing gate](../acceptance/ci_acceptance.md#hosted-sign-before-publishing-gate-2026-11-25).

## Runtime provider, store and editor workflow (November 20-26)

- Pure C shared-provider replay exposed the wrong loaded libz/CRT and
  verified the corrected producer contract on the recorded Linux, macOS
  and Windows inputs. Windows external C++17 replays covered the corrected
  public compile persona, direct filesystem path streams and Unicode paths.
  These were candidate or CI receipts, not retroactive fixes to older releases.
- The Windows/arm64 port contention replay led to replacing the directory
  lock with an OS file lock and closing the legacy takeover race. The regression
  uses independent CLI processes, not just multiple threads in one CLI.
- Completed Editor API 1 and first-user Doctor. Capability discovery, project
  info and compilation database export use the resolved native build plan.
  The hosted P0 acceptance compared eight C/C++ commands per host against
  actual compiler argv; separate editor replays belong to crt-vscode.
  Linux first-build diagnostics preserved locks and project state on refusal.
- The 0.5.0 candidates recorded C/C++ policy, static/shared artifacts,
  archive/diagnostic checks and signed Host Tools on the matching host
  tuples, with macOS RC2 setting the 15.0 target. macOS cancellation exposed
  surviving children and was fixed by forwarding signals to owned process
  groups with a bounded grace period. Windows cancellation was not covered.
  Actual 0.5.0 publication and public archive/VSIX replays belong to December.

Evidence: [Editor API acceptance](../acceptance/editor_api_acceptance.md#hosted-p0-acceptance-2026-11-25),
[first-user and cancellation evidence](../acceptance/lifecycle_acceptance.md),
and the [release-candidate compatibility ledger](../compatibility.md).
