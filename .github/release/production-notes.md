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
