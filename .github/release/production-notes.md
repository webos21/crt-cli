# crt-cli 0.7.0

This release contains the standalone CRT CLI for the host named in
`{{TAG}}`, built from commit `{{COMMIT}}`. It reports `crt-cli 0.7.0`
and provides [Editor API 1](https://github.com/webos21/crt-cli/blob/main/docs/reference/bootstrap_contract.md#public-editor-api-version-1).

The attached archive is {{ARCHIVE_BYTES}} bytes with SHA-256
`{{ARCHIVE_SHA256}}`. It contains the executable, a file-inventory
manifest and the applicable license and provenance notices. Verify the
archive and checksum file with their separate detached signatures and
the [pinned publisher key](https://github.com/webos21/crt/blob/main/docs/security/publisher_signing.md).

Install the host's [Development or Full SDK](https://github.com/webos21/crt/releases)
and declare the LLVM tools needed to build applications. HTTPS SDK
acquisition uses the caller's pinned source and CA bundle.
See the [compatibility ledger](https://github.com/webos21/crt-cli/blob/main/docs/compatibility.md)
for the exercised SDK, Host Tools, compiler and OS versions.

## Changes since 0.6.0

- Installs, verifies and selects the native Full SDK (`full`, stage `06-web`)
  from a pinned release manifest and toolchain contract. New projects stay
  `dev`; opt in with `crt-cli new <project> --sdk-profile full`.
- Linux application runs receive the present `XDG_RUNTIME_DIR` and
  `WAYLAND_DISPLAY` values.
- On Windows, inherited variables such as `SystemRoot` are forwarded to child
  processes whatever their case in the CLI's environment.

## Verified scope and limits

- **SDK setup.** SDK installation and selection cover the native `dev`
  (`02-cxx`) and `full` (`06-web`) profiles, which can share one store. SDK
  updates, store garbage collection and CLI self-upgrade are not included.
- **Full SDK.** The release verifier acquires the signed public Full SDK 0.6.0
  serial 2 and the Dev SDK 0.6.0 with the extracted CLI, then builds, tests and
  runs a Dev application, a UI application and a Web application. It runs on
  hosted machines without a desktop session: the Web application takes its
  `--smoke` path, so visible windows are not part of this check. On Linux the
  Full applications use the host's Wayland, Vulkan, VA-API and DRM libraries.
- **Cancellation on Linux and macOS.** While the CLI owns a child process,
  SIGINT, SIGTERM, SIGHUP and SIGQUIT are forwarded to the owned process
  group; the CLI then exits with status 128 + signal and writes no final JSON
  result. Killing the CLI with SIGKILL leaves its children running, and a
  child that moves to another process group is outside this behaviour. The
  native tests exercise SIGINT, SIGTERM and SIGHUP. The wider replay (run,
  build and port-build cancellation, and interrupted SDK installation) was
  performed on macOS/arm64 with an SDK release candidate.
- **Cancellation on Windows.** On x64 and arm64, console Ctrl-C interrupts an
  active owned job. The CLI cleans up the owned process group and exits 130.
  The release verifier exercises the native console event with the executable
  extracted from the archive. Windows Terminal and ConPTY keyboard coverage is
  recorded separately.
  [Cancellation contract](https://github.com/webos21/crt-cli/blob/main/docs/reference/bootstrap_contract.md).
- **zlib 1.4.** Use the reviewed recipe with the exact zlib source archive and
  signed Host Tools. The release verifier builds zlib with the extracted CLI,
  runs separate static and shared consumers, checks unchanged cache reuse,
  and rejects wrong source bytes, a wrong Host Tools pin and an altered store
  item. The Windows verifier also exercises cancellation and a successful retry
  of the native port build.
- **Trust.** Publisher signatures cover the individual release files. There is
  no platform code signing or notarization, and no built-in default trust or
  download URL.
- **Linux environments.** The Linux/aarch64 evidence is from Ubuntu 26.04
  (glibc 2.43). Raspberry Pi and older glibc versions are not qualified.
