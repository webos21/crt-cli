#!/usr/bin/env python3
"""Replay Full SDK P2-01 installation and selection with a published Dev control."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from replay_macos_sandbox import MacSandbox


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inputs(source, manifest_name, target):
    target.mkdir()
    manifest = shutil.copy2(source / manifest_name, target / manifest_name)
    manifest = Path(manifest)
    release = json.loads(manifest.read_text())
    archive = next(entry for entry in release["assets"] if "install" in entry)
    contract = next(entry for entry in release["assets"] if entry["name"] == archive["contract"])
    for asset in (archive, contract):
        path = target / asset["name"]
        shutil.copy2(source / asset["name"], path)
        assert digest(path) == asset["sha256"]
    return manifest, target / archive["name"], archive["install"]["content_sha256"], contract["sha256"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cli", "dev-cli", "full-release", "dev-release", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--hide", type=Path, action="append", default=[])
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    work = Path(tempfile.mkdtemp(prefix="crt-p2-", dir="/private/tmp"))
    scratch = work / "scratch"
    home = scratch / "home"
    home.mkdir(parents=True)
    cli, dev_cli = work / "crt-cli", scratch / "published-cli"
    shutil.copy2(args.cli, cli)
    shutil.copy2(args.dev_cli, dev_cli)
    dev = inputs(args.dev_release, "release-manifest-dev-macos-aarch64.json", work / "dev")
    full = inputs(args.full_release, "release-manifest-macos-aarch64.json", work / "full")
    tools = {name: subprocess.check_output(["/usr/bin/xcrun", "--find", tool], text=True).strip()
             for name, tool in (("cc", "clang"), ("cxx", "clang++"), ("linker", "ld"), ("ar", "ar"))}
    sandbox = MacSandbox()
    sandbox.prepare(work, scratch, cli, tools, [path.resolve() for path in args.hide])
    cases = []

    def record(label, passed, detail=""):
        cases.append({"case": label, "passed": passed, "detail": detail})
        print(("PASS " if passed else "FAIL ") + label, flush=True)
        assert passed, detail

    def call(label, *tail, error=None, program=cli):
        sandbox.cli = program
        proc = subprocess.run(sandbox.command(tail, home), capture_output=True, text=True,
                              timeout=45, **sandbox.process_options(home))
        (output / (label + ".json")).write_text(proc.stdout)
        (output / (label + ".stderr")).write_text(proc.stderr)
        reply = json.loads(proc.stdout)
        data = reply.get("data", {})
        passed = (proc.returncode == 0 and reply["ok"]) if error is None else (
            proc.returncode != 0 and not reply["ok"] and error in data.get("message", ""))
        record(label, passed, str(data.get("message", proc.stderr))[:600])
        return data

    def install(label, assets, **kwargs):
        manifest, archive, _, _ = assets
        return call(label, "sdk", "install", "--archive", archive, "--release-manifest", manifest,
                    "--release-manifest-sha256", digest(manifest), **kwargs)

    flags = [item for name in tools for item in ("--" + name, tools[name])]
    dev_project, full_project = scratch / "dev-project", scratch / "full-project"
    try:
        sandbox.verify(record)
        install("dev-install", dev, program=dev_cli)
        call("dev-new", "new", dev_project, program=dev_cli)
        call("dev-lock-with-public-cli", "build", "--project", dev_project, *flags, program=dev_cli)
        before = digest(dev_project / "crt.lock")
        installed = install("full-install", full)
        full_id = installed["identity"]["directory"]
        record("Full identity and stored policy", installed["contract_stored"] and installed["identity"]["content_sha256"] == full[2])
        call("full-verify", "sdk", "verify", full_id)
        entries = call("sdk-list", "sdk", "list")["sdks"]
        record("both profiles listed", {entry["profile"] for entry in entries} == {"dev", "full"})
        call("dev-explicit-full-refused", "configure", "--project", dev_project, "--sdk", full_id, *flags,
             error="project SDK profile mismatch")
        warm = call("dev-warm-build", "build", "--project", dev_project)
        record("existing Dev lock and cache preserved", digest(dev_project / "crt.lock") == before and warm["cache"]["executed"] == 0)
        default = scratch / "default-project"
        call("default-new", "new", default)
        auto = call("default-selects-dev", "configure", "--project", default, *flags)["selection"]
        record("default binding keeps Dev identity", auto["profile"] == "dev" and auto["sdk_content_sha256"] == dev[2])
        call("full-new", "new", full_project, "--sdk-profile", "full")
        selection = call("full-explicit-selection", "configure", "--project", full_project,
                         "--sdk", full[2], *flags)["selection"]
        record("Full lock binds profile, target and digests", selection["profile"] == "full" and
               selection["target"] == {"os": "macos", "arch": "aarch64"} and selection["sdk_content_sha256"] == full[2] and
               selection["contract_sha256"] == full[3] and
               json.loads((full_project / "crt.lock").read_text())["selection"] == selection)
        call("full-base-build", "build", "--project", full_project)
        call("full-base-test", "test", "--project", full_project)
        call("full-base-run", "run", "--project", full_project)
        staged = home / ".crt/sdks/.staging"
        record("installation staging empty", not list(staged.iterdir()))
        damaged = work / "missing-contract.json"
        data = json.loads(full[0].read_text())
        next(asset for asset in data["assets"] if "install" in asset).pop("contract")
        damaged.write_text(json.dumps(data))
        install("full-manifest-without-contract-refused", (damaged, *full[1:]), error="lacks its portable toolchain asset")
    except Exception as error:
        cases.append({"case": "replay completed without a harness error", "passed": False, "detail": str(error)})
        raise
    finally:
        (output / "result.json").write_text(json.dumps({"work": str(work), "cases": cases,
            "passed": bool(cases) and all(case["passed"] for case in cases), "cli_sha256": digest(cli),
            "dev_cli_sha256": digest(dev_cli), "full_manifest_sha256": digest(full[0]),
            "full_archive_sha256": digest(full[1]), "full_content_sha256": full[2], "full_contract_sha256": full[3]}, indent=2) + "\n")


if __name__ == "__main__":
    main()
