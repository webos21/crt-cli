# crt-cli 0.5.0

This release contains the standalone CRT CLI for the host named in
`{{TAG}}`, built from commit `{{COMMIT}}`. It reports `crt-cli 0.5.0`
and provides [Editor API 1](https://github.com/webos21/crt-cli/blob/main/docs/reference/bootstrap_contract.md#public-editor-api-version-1).

The attached archive is {{ARCHIVE_BYTES}} bytes with SHA-256
`{{ARCHIVE_SHA256}}`. It contains the executable, a file-inventory
manifest and the applicable license and provenance notices. Verify the
archive and checksum file with their separate detached signatures and
the [pinned publisher key](https://github.com/webos21/crt/blob/main/docs/security/publisher_signing.md).

Install the host's [Development SDK](https://github.com/webos21/crt/releases)
and declare the LLVM tools needed to build applications. HTTPS SDK
acquisition uses the caller's pinned source and CA bundle.
See the [compatibility ledger](https://github.com/webos21/crt-cli/blob/main/docs/compatibility.md)
for the exercised SDK, Host Tools, compiler and OS versions.

## Verified scope and limits

- **SDK setup.** SDK installation and selection cover the native `dev`
  profile at stage `02-cxx`. Broader profiles, Full SDK installation, SDK
  updates, store garbage collection and CLI self-upgrade are not included.
- **Cancellation on Linux and macOS.** While the CLI owns a child process,
  SIGINT, SIGTERM, SIGHUP and SIGQUIT are forwarded to the owned process
  group; the CLI then exits with status 128 + signal and writes no final JSON
  result. Killing the CLI with SIGKILL leaves its children running, and a
  child that moves to another process group is outside this behaviour. The
  native tests exercise SIGINT, SIGTERM and SIGHUP. The wider replay (run,
  build and port-build cancellation, and interrupted SDK installation) was
  performed on macOS/arm64 with an SDK release candidate.
- **Cancellation on Windows.** Canceling the CLI, including with Ctrl-C, is
  not verified: the CRT platform layer does not yet deliver these signals, so
  processes started by the CLI may keep running.
  [Cancellation contract](https://github.com/webos21/crt-cli/blob/main/docs/reference/bootstrap_contract.md).
- **Trust.** Publisher signatures cover the individual release files. There is
  no platform code signing or notarization, and no built-in default trust or
  download URL.
- **Linux environments.** The Linux/aarch64 evidence is from Ubuntu 26.04
  (glibc 2.43). Raspberry Pi and older glibc versions are not qualified.
