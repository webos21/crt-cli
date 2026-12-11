# Documentation

Start with the [project introduction](../README.md),
[CLI design](design/crt_cli.md), and
[development guide](guides/development.md).
Current work is in [TODO](../TODO.md); completed work is in
[HISTORY](../HISTORY.md) and the [monthly archive](history/README.md).
[STATUS](../STATUS.md) is the explicitly refreshed
evidence snapshot. [AGENTS.md](../AGENTS.md) defines development rules.

## Architecture and Policy

- [D3 native source-port adapter (zlib first)](design/source_port_adapter.md): bounded Linux implementation,
  macOS/Windows adapters, native replay and per-host limits in [acceptance](acceptance/sdk_install_acceptance.md).
- [CRT-CLI: Development Environment and Source-first Ports](design/crt_cli.md):
  product boundaries, installation layout, environment/recipe/project contracts,
  and D0-D7 dependency order. This repository owns subsequent CLI design.
- [Request to CRT: publish the host-tools bundle](crt_host_tools_publication_request.md): producer requests and answered handoffs,
  linking the published signed bundles and their separate consumer integration adoption records.
- [Contract Compatibility and Adoption](compatibility.md): independent existing
  formats vs proposed contracts, exact baseline/adoption records and shared
  review links. Local Linux bootstrap evidence exists; no promoted production
  SDK/CLI/Studio combination is approved yet.

The initial producer-owned design baseline remains pinned below. The later
[committed native-provider review](compatibility.md#committed-source-checkpoint-2026-10-29)
records the exporter/contract and CLI implementation revisions independently
from the SDK build baseline:

- [SDK Development Contract](https://github.com/webos21/crt/blob/d21430ddeb59aea76cf6abd58c15a69f55cfda52/docs/design/sdk_development_contract.md).
- [CRT Studio boundary](https://github.com/webos21/crt/blob/d21430ddeb59aea76cf6abd58c15a69f55cfda52/docs/design/crt_studio.md).

## Development and Usage Guides

- [CLI 0.6.0 release plan](guides/cli_0_6_0_release_plan.md): zlib 1.4, mandatory native Windows Ctrl-C,
  producer-first inputs, exact-package verification, signing and consumer/editor adoption. Planned gates are not release evidence.

- [Windows/x64 CLI Preview](guides/windows_preview.md): package integrity, caller CA, GitHub SDK acquisition and C/C++ first build.

- [Development and Bootstrap Guide](guides/development.md): how to approach the
  initial implementation, [test local unreleased Dev SDK candidates](guides/development.md#local-dev-sdk-candidate-loop),
  record SDK/tool inputs, and document real commands.
  [Linux bootstrap build/test entry points](guides/development.md#build-and-test-the-bootstrap)
  and native local install/selection, first-build binding and pinned HTTPS acquisition have per-host evidence.

## Acceptance Contracts and Evidence

- [Public editor API](reference/bootstrap_contract.md#public-editor-api-version-1):
  versioned capabilities, read-only project state, native compile-plan export
  and final-envelope/error fixtures. [Native P0 evidence](acceptance/editor_api_acceptance.md)
  records the bounded Linux/x86_64 consumer and separate extension/other-host gates.
- [GitHub CI](acceptance/ci_acceptance.md#current-hosted-coverage-2026-11-11):
  six required hosted jobs, full integration across five host pairs, release workflows and retained failed runs.
- [Dev SDK / CLI Preview](acceptance/preview_acceptance.md): bounded local candidate,
  published Linux/x86_64, Linux/aarch64, macOS/arm64, Windows/x64 and Windows/arm64 packages,
  actual SDK/CLI/resource identities, isolated workflows and publication limits.
- [D0/D1 Bootstrap Acceptance](acceptance/bootstrap_acceptance.md): SDK-only
  CLI consumption, initial layout/decisions, single-executable feasibility,
  SDK-free self-doctor/HTTPS and Windows host-environment gates, and
  the evidence format. Planned criteria are not passing results.
  The [D1 audit](acceptance/bootstrap_acceptance.md#d1-publisher-and-host-environment-audit-2026-10-31)
  separates measured Linux/explicit-key cases from official trust and native-host gaps.
- [CLI Lifecycle Acceptance](acceptance/lifecycle_acceptance.md): future
  self-upgrade/activation/recovery, per-project SDK/new, scoped doctor and
  shipping-artifact gates. Complete lifecycle gates remain Not run; partial
  project-generation/self-build evidence is linked to native D0 acceptance.
- [D1 Host Environment and Bootstrap Resources](acceptance/host_environment_acceptance.md):
  independently pinned CRT tools, scoped doctor, non-interactive shell, resource
  pin/signature negatives, the Windows/x64 private-DLL replay and the Windows/arm64 public D1 replay.
- [D2 Local SDK Installer](acceptance/sdk_install_acceptance.md):
  Local install/verify/recover and stored-contract/project-selection evidence
  on all five native pairs; the later Linux verify increment has its own scope.
- [Implemented Bootstrap Contract](reference/bootstrap_contract.md): SDK input
  and command/result formats, experimental project fixtures and actual limits.

## Document Ownership

| Document | Owns | Does not own |
| --- | --- | --- |
| Root README | User-facing purpose, maturity, navigation | Detailed roadmap, per-host measurements |
| AGENTS | Contributor/agent rules and boundaries | Running work status |
| STATUS | Explicitly requested, dated evidence snapshot | Live work queue or a replacement for acceptance |
| TODO | Concise In Progress and Planned steps | Completed investigation logs |
| HISTORY | Dated completed changes and why they were made | Future work queue |
| `docs/design/` | Architecture, contracts, decisions, dependency order | Duplicate completion checklist |
| `docs/guides/` | Actual setup/build/use/reproduction procedures | Claims of unimplemented commands |
| `docs/acceptance/` | Acceptance requirements, measured evidence, limitations | General user introduction |
| `docs/compatibility.md` | Contract adoption and links to exercised combinations | Duplicate SDK/CLI/Studio measurement logs |

Write documentation in English. Update the owning document and link to it
rather than restating the same status in multiple places. Each completed
increment records its detailed outcome in HISTORY and applicable acceptance and
is checked off in TODO. Checked items stay until every item of their section is
complete and are then removed only when the user asks. Keep unsuccessful attempts
separate from accepted evidence.

Do not routinely create/update STATUS; it is an explicitly requested snapshot,
not another work queue. Add reference, release, or monthly-history directories
only when actual content needs them. A later history archive must preserve
decisions, reproduction entry points, limitations, and original Git references.

The local CLI design is adopted from a pinned CRT cross-repository baseline,
not a live mirror. Coordinate future shared SDK contract changes explicitly.
Keep CRT ABI/runtime measurements in CRT acceptance and link their original
evidence. Keep CLI installation/port/project results here; later Studio UX
results belong to Studio.
