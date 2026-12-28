"""Replay native Full SDK applications from an isolated macOS SDK store."""

import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
from threading import Lock

from replay_full_sdk_macos import digest, inputs
from replay_macos_sandbox import MacSandbox

gfx = r"""#include <crtgfx/window.h>
#include <stdio.h>
int main(void) {
  const crtgfx_window_desc desc = {"P2-02", 40, 32, 0};
  crtgfx_window *window = 0;
  crtgfx_framebuffer frame;
  int rc = crtgfx_window_create(&desc, &window);
  if (rc != CRTGFX_OK) { fprintf(stderr, "GFX create: %d\n", rc); return 1; }
  rc = crtgfx_window_begin_frame(window, &frame);
  if (rc == CRTGFX_OK && frame.pixels && frame.width >= 40 && frame.height >= 32) {
    unsigned char *pixel = frame.pixels;
    pixel[0] = 60; pixel[1] = 90; pixel[2] = 120; pixel[3] = 255;
    rc = crtgfx_window_end_frame(window);
  } else if (rc == CRTGFX_OK) rc = -1;
  crtgfx_window_destroy(window);
  if (rc != CRTGFX_OK) { fprintf(stderr, "GFX frame: %d\n", rc); return 2; }
  puts("p2_gfx: ok");
  return 0;
}
"""
skia = """#include <crtgfx/skia.h>
#include <stdio.h>
int main() {
  auto surface = SkSurfaces::Raster(SkImageInfo::MakeN32Premul(2, 2));
  if (!surface) return 1;
  puts("p2_skia: ok");
}
"""
web = """#include <crtweb/crtweb.h>
#include <stdio.h>
int main(void) {
  if (crtweb_api_version() != CRTWEB_API_VERSION) return 1;
  puts("p2_web_api: ok");
  return 0;
}
"""

parser = argparse.ArgumentParser(description=__doc__)
for option in ("cli", "full-release", "crt-source", "output"):
    parser.add_argument("--" + option, type=Path, required=True)
parser.add_argument("--manifest-sha256", required=True)
parser.add_argument("--hide", type=Path, action="append", default=[])
parser.add_argument("--case", action="append", help="replay only these named application cases")
args = parser.parse_args()
root = args.crt_source.resolve()
out = args.output.resolve()
out.mkdir(parents=True)
work = Path(tempfile.mkdtemp(prefix="crt-p2-02-", dir="/private/tmp"))
scratch = work / "scratch"
home = scratch / "home"
home.mkdir(parents=True)
cli = Path(shutil.copy2(args.cli, work / "crt-cli"))
manifest, archive, content, contract = inputs(args.full_release,
    "release-manifest-macos-aarch64.json", work / "candidate")
assert digest(manifest) == args.manifest_sha256
tools = {name: subprocess.check_output(["/usr/bin/xcrun", "--find", tool], text=True).strip()
         for name, tool in (("cc", "clang"), ("cxx", "clang++"), ("linker", "ld"), ("ar", "ar"))}
box = MacSandbox()
box.prepare(work, scratch, cli, tools,
            [root, Path(__file__).resolve().parents[1], *[path.resolve() for path in args.hide]])
policy_lock = Lock()
results = {"work": str(work), "manifest_sha256": digest(manifest), "archive_sha256": digest(archive), "content_sha256": content,
           "contract_sha256": contract, "cli_sha256": digest(cli), "steps": {}, "cases": {}}


def call(label, *args, cwd=None, web_ipc=False):
    options = box.process_options(home)
    if cwd is not None:
        options["cwd"] = cwd
    with policy_lock:
        argv = box.command(args, home)
    if web_ipc:
        # Allow local WebView IPC without allowing IP traffic.
        policy = Path(argv[2])
        policy.write_text(policy.read_text().replace("(deny network*)", '(deny network*)\n'
            '(allow network* (local unix-socket))\n(allow network* (remote unix-socket))'))
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True, text=True, **options)
    try:
        stdout, stderr = proc.communicate(timeout=55)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        stdout, stderr = proc.communicate()
    (out / (label + ".json")).write_text(stdout)
    (out / (label + ".stderr")).write_text(stderr)
    reply = json.loads(stdout) if stdout.lstrip().startswith("{") else {}
    ok = proc.returncode == 0 and reply.get("ok") is True
    data = reply.get("data", {})
    results["steps"][label] = {"ok": ok, "exit": proc.returncode,
        "message": data.get("message", ""), "cache": data.get("cache"),
        "stderr_tail": stderr[-3000:]}
    print(f"{'PASS' if ok else 'FAIL'} {label}", flush=True)
    return ok, data, stderr


def setup(label, *args):
    ok, data, _ = call(label, *args)
    assert ok, label
    return data


def fixture(name, language, linkage, source, libraries, marker, files=None, web_ipc=False, failure=None):
    project = scratch / name
    case = results["cases"][name] = {"libraries": libraries, "linkage": linkage, "completed": False}
    if not call(name + "-new", "new", project, "--sdk-profile", "full",
                "--language", language, "--runtime-linkage", linkage)[0]:
        return
    filename = "src/main/smoke." + ("c" if language == "c" else "cpp")
    (project / filename).write_text(source)
    for rel, data in (files or {}).items():
        (project / rel).write_bytes(data)
    config = project / "crt.json"
    spec = json.loads(config.read_text())
    spec["targets"][0].update(sources=[filename], sdk_libraries=libraries)
    spec["tests"] = [dict(spec["targets"][0], name=name + "-smoke")]
    if web_ipc:
        (project / "src/main/test.cpp").write_text(r"""#define main webview_example_main
#include "smoke.cpp"
#undef main
int main() {
  char name[] = "webview-smoke", smoke[] = "--smoke";
  char* args[] = {name, smoke, nullptr};
  return webview_example_main(2, args);
}
""")
        spec["tests"][0]["sources"] = ["src/main/test.cpp"]
    config.write_text(json.dumps(spec))
    flags = [item for flag, tool in tools.items() for item in ("--" + flag, tool)]
    common = ["--project", project]
    ok, data, _ = call(name + "-configure", "configure", *common, "--sdk", content, *flags, cwd=project)
    if failure:
        assert not ok and failure in data.get("message", ""), data
        case["expected_rejection"] = True
        return
    if not ok:
        return
    selection = data["selection"]
    assert selection["profile"] == "full" and selection["sdk_content_sha256"] == content
    assert selection["contract_sha256"] == contract
    locked = digest(project / "crt.lock")
    build_ok, build, _ = call(name + "-build", "build", *common, cwd=project)
    if not build_ok:
        return
    if "crtgfx_skia" in libraries or "crtui_skia" in libraries:
        compile_commands = [command for command in build["commands"] if "-c" in command]
        assert compile_commands and all("-DCRTGFX_HAVE_METAL" in command for command in compile_commands)
    env_ok, env, _ = call(name + "-env", "env", "--profile", "app-run", *common, cwd=project)
    assert env_ok, name
    web_binding = env["fixed"].get("CRTWEB_HOST")
    if web_ipc or "crtweb" in libraries:
        package = home / ".crt/sdks" / (installed["identity"]["directory"])
        assert web_binding == str(package / "libexec/crtweb/crtweb_host"), env
        assert env["fixed"]["CRTWEB_PROCESS_DIR"] == str(package / "libexec/crtweb"), env
        assert env["fixed"]["FONTCONFIG_FILE"] == str(package / "share/crt/web-fonts.conf"), env
    else:
        assert not web_binding and "FONTCONFIG_FILE" not in env["fixed"], env
    test_ok, _, test_log = call(name + "-test", "test", *common, cwd=project, web_ipc=web_ipc)
    tail = ("--", "--smoke") if web_ipc else ()
    run_ok, _, run_log = call(name + "-run", "run", *common, *tail, cwd=project, web_ipc=web_ipc)
    warm_ok, warm, _ = call(name + "-warm", "build", *common, cwd=project)
    doctor_ok, _, _ = call(name + "-doctor", "doctor", "--scope", "project", *common, cwd=project)
    case.update(test_ok=test_ok, run_ok=run_ok, run_marker=bool(marker and marker in run_log),
                test_marker=bool(marker and marker in test_log), warm_hits=warm.get("cache"),
                lock_unchanged=digest(project / "crt.lock") == locked, doctor_ok=doctor_ok,
                completed=test_ok and run_ok and bool(marker and marker in run_log) and warm_ok
                and warm.get("cache", {}).get("executed") == 0 and doctor_ok
                and digest(project / "crt.lock") == locked)


def boundary(label, passed):
    results["boundary"] = passed
    assert passed, label


try:
    box.verify(boundary)
    installed = setup("install", "sdk", "install", "--archive", archive, "--release-manifest", manifest,
                      "--release-manifest-sha256", digest(manifest))
    assert installed["contract_stored"] and installed["identity"]["content_sha256"] == content
    identity = installed["identity"]["directory"]
    setup("verify", "sdk", "verify", identity)
    sdk = home / ".crt/sdks" / identity
    media = (root / "libcrtmedia/tests/demux_decode_test.c").read_text()
    wav = (root / "libcrtmedia/assets/test_tone.wav").read_bytes()
    ui = (root / "libcrtui/tests/render_test.c").read_text()
    ui_assets = {"src/main/encoded_images.h": (root / "libcrtui/tests/encoded_images.h").read_bytes()}
    jobs = []
    selected = set(args.case or [])
    with ThreadPoolExecutor(max_workers=4) as pool:
        def submit(name, *positional, **options):
            if not selected or name in selected:
                jobs.append(pool.submit(fixture, name, *positional, **options))

        submit("webview-shared", "cxx", "shared", (sdk / "examples/web-browser/main.cc").read_text(),
               ["crtui_skia", "crtweb_view"], "crtweb_browser: load=pass pixels=pass script=pass", web_ipc=True)
        for linkage in ("static", "shared"):
            submit("gfx-" + linkage, "c", linkage, gfx, ["crtgfx"], "p2_gfx: ok")
            submit("media-" + linkage, "c", linkage, '#define CRTMEDIA_TEST_WAV_PATH "test_tone.wav"\n' + media,
                   ["crtmedia"], "crtmedia_demux_test: ok", {"test_tone.wav": wav})
            submit("skia-" + linkage, "cxx", linkage, skia, ["crtgfx_skia"], "p2_skia: ok")
            submit("ui-" + linkage, "c", linkage, ui, ["crtui"], "crtui_render_test: ok", ui_assets)
        submit("web-api-shared", "c", "shared", web, ["crtweb"], "p2_web_api: ok")
        submit("web-api-static-refused", "c", "static", web, ["crtweb"], None,
               failure="does not support static linkage")
        for job in jobs:
            job.result()
    assert results["cases"] and selected.issubset(results["cases"]), "unknown --case"
    results["passed"] = all(case["completed"] or case.get("expected_rejection") for case in results["cases"].values())
    assert results["passed"], "see result.json for the failed replay cases"
finally:
    (out / "result.json").write_text(json.dumps(results, indent=2) + "\n")
