# CRT-CLI History: December 2026

[Monthly archive](README.md) · [Original December log, lines 14-437](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L14-L437).
Public artifact identities belong to the [compatibility ledger](../compatibility.md).

## CLI 0.5.0 and the Dev SDK baseline

The standalone signed CLI 0.5.0 went public on five native hosts with Dev
SDK 0.5.0. Clean public replays covered archive isolation, tool and SDK
diagnostics, selected port builds and Editor API 1 where exercised. Linux
source replays moved into the repository. Signed installed VSIX results
retained their own editor, tool and host scope.
[Public tuples](../compatibility.md#cli-050-release-artifacts-with-the-public-dev-sdk-050-on-five-hosts-2026-12-02) ·
[Original closeout](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L324-L340).

## CLI 0.6.0, Host Tools and Windows cancellation

Adopted signed Dev SDK and Host Tools 0.6.0 on five hosts and qualified
zlib 1.4. The initial Windows SDK lacked working console Ctrl-C for the
owned process tree; with the signed `.2` SDK replacements, native Windows
Terminal and CLI cancellation replays checked cleanup and successful reruns.
The CLI also fixed the signal between two child jobs: it now exits with
`128 + signal` instead of changing disposition in the idle interval.

The five signed CLI 0.6.0 packages passed public replay. Windows/arm64
had one zlib rerun hang after cancellation; the same public bytes passed
on retry and later repetition did not reproduce it. It remains a watch
item, not a fixed cause. The signed Dev-only CLI and installed VSIX
replays are not evidence of Full support.
[Public replay](../acceptance/ci_acceptance.md#cli-060-signed-publication-and-public-replay-cli06-05-2026-12-13) ·
[Cancellation and rerun evidence](../acceptance/ci_acceptance.md#signal-between-two-child-jobs-2026-12-14) ·
[Original closeout](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L123-L163).

## Full SDK support and CLI 0.7.0

- P2-01 installed and selected immutable `full`/`06-web` alongside Dev,
  keeping Dev defaults and format-1 project locks. The macOS candidate
  passed local and pinned HTTPS installation.
- P2-02 exercised the Full component link policy and actual WebView worker
  and resource launch. The unchanged macOS candidate passed GFX, Skia,
  Media, UI and Web; Linux and Windows x64/arm64 passed app and forced
  recovery checks. The Windows retest changed only the harness path
  comparison. [Candidate evidence](../acceptance/sdk_install_acceptance.md#full-sdk-native-application-and-recovery-replay-p2-02-closeout).
- P2-03 pinned and replayed the signed public Full SDK serial 2 on five
  hosts. Linux Wayland variables were forwarded for desktop launch; on
  Windows the CLI learned to inherit `SystemRoot` case-insensitively.
  [Public SDK acceptance](../acceptance/sdk_install_acceptance.md#public-full-sdk-060-serial-2-on-five-native-hosts-p2-03).
- P2-04 required that Dev/UI/Web replay run from the extracted executable.
  The five signed CLI 0.7.0 packages from `7f00a3fe` passed public replay,
  including Dev controls and zlib 1.4. Hosted Web tests were headless;
  installed VSIX results are separate. The release did not change CLI
  0.6.0 archives or the CI bootstrap pins.
  [Release ledger](../compatibility.md#cli-070-public-release-with-dev-and-full-sdk-060-p2-04-2026-12-30).

## Windows application temporary directory

CLI 0.7.0 omitted `TEMP` and `TMP` from Windows app children, so the
temporary prefix could come from a long `USERPROFILE` instead. PR #104
(`864df84`, merged as `1faadd9`) forwards both to Run and Test without
changing the build or control environments. A Windows x64 CLI rebuilt from
source passed the Web test with the same project, public Full SDK and
76-character profile, with a short temp directory configured. The native
suite passed 1,129 checks; port suites were skipped without inputs. The
patch was not packaged or tested with a public Windows/arm64 CLI. The
separate long-temp transport fix belongs to CRT.
[Original reproduction](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L16-L30) ·
[CRT public replay gate](https://github.com/webos21/crt/blob/main/TODO.md#windows-long-temp-public-replay).
