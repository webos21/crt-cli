#!/usr/bin/env python3
"""Replay signed Full SDK releases with the pinned native CLI candidate, or with a packaged release executable."""

import argparse
import json
import os
from pathlib import Path, PureWindowsPath
import platform
import subprocess
import sys
from urllib.parse import quote

import publisher_signature
from ci_bootstrap import Ci, CiError, EXE, ROOT, host_key, sha256_file, write_sdk_source


REPO = 'webos21/crt-cli'
PINS = ROOT / '.github/ci/full-sdk-pins.json'
TARGETS = {
    'linux-x64': ('linux', 'x86_64', 'x64'),
    'linux-arm64': ('linux', 'aarch64', 'arm64'),
    'macos-arm64': ('macos', 'aarch64', 'arm64'),
    'win-x64': ('windows', 'x86_64', 'x64'),
    'win-arm64': ('windows', 'aarch64', 'arm64'),
}
UI = r'''
#include <crtui/ui.h>
#include <stdio.h>
int main(void) {
    crtui_context* ctx = NULL;
    crtui_window window;
    crtui_widget button;
    unsigned char pixels[64 * 64 * 4];
    const unsigned char* fill = pixels + (20 * 64 + 14) * 4;
    if (crtui_context_create(&ctx) != CRTUI_OK) return 1;
    int ok = crtui_window_create(ctx, &window) == CRTUI_OK &&
        crtui_window_set_size(ctx, window, 64, 64, 1.0f) == CRTUI_OK &&
        crtui_button_create(ctx, window, "OK", &button) == CRTUI_OK &&
        crtui_widget_set_bounds(ctx, button, 10, 10, 44, 28) == CRTUI_OK &&
        crtui_window_render(ctx, window, pixels, 64 * 4, 64, 64) == CRTUI_OK &&
        pixels[0] == 0xf0 && pixels[1] == 0xf0 && pixels[2] == 0xf0 && pixels[3] == 255 &&
        fill[0] == 0xdf && fill[1] == 0x6c && fill[2] == 0x2d && fill[3] == 255;
    crtui_context_destroy(ctx);
    if (ok) puts("crtui: pixels=pass");
    return ok ? 0 : 1;
}
'''
WEB_TEST = r'''
#define main crt_browser
#include "browser.cpp"
#undef main
extern "C" int main(void) {
    char name[] = "web-smoke", mode[] = "--smoke";
    char* args[] = {name, mode, nullptr};
    return crt_browser(2, args);
}
'''


def require(condition, message):
    if not condition:
        raise CiError(message)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def candidate(ci, pins):
    identity = pins['cli']
    run = subprocess.check_output(
        ['gh', 'api', f'repos/{REPO}/actions/runs/{identity["ci_run_id"]}'], timeout=60,
    )
    info = json.loads(run)
    require((info['head_repository']['full_name'], info['head_branch'], info['head_sha'],
             info['event'], info['path'], info['status'], info['conclusion']) ==
            (REPO, 'main', identity['commit'], 'push', '.github/workflows/ci.yml', 'completed', 'success'),
            'the native candidate must come from the pinned successful main CI run')
    base = ci.work / 'cli'
    subprocess.run(['gh', 'run', 'download', str(identity['ci_run_id']), '--repo', REPO,
                    '--name', f'crt-cli-{ci.host}-{identity["commit"]}', '--dir', str(base)],
                   check=True, timeout=180)
    summary = read(base / 'artifact/ci-summary.json')
    executable = base / 'artifact' / f'crt-cli-{ci.host}{EXE}'
    digest = sha256_file(executable)
    require((summary['host'], summary['source_commit'], summary['result'], summary['stage2']['sha256'], digest) ==
            (ci.host, identity['commit'], 'pass', pins['hosts'][ci.host]['cli_sha256'], pins['hosts'][ci.host]['cli_sha256']),
            'the executable or CI summary differs from the pinned native candidate')
    executable.chmod(executable.stat().st_mode | 0o111)
    return executable


def full_source(ci, pins, pem):
    slot = pins['hosts'][ci.host]
    operating_system, arch, tag_arch = TARGETS[ci.host]
    version = pins['version']
    tag = f'{version}+full.{operating_system}.{tag_arch}.2'
    require(slot['tag'] == tag, 'unexpected Full SDK serial or host')
    base = f'https://github.com/webos21/crt/releases/download/{quote(tag, safe="")}/'
    publisher = publisher_signature.pinned_publisher(ci.pins['publisher'], ROOT)
    for role in ('manifest', 'contract'):
        entry = slot[role]
        name = entry['name']
        require(Path(name).name == name and entry['signature']['name'] == name + '.sig',
                f'unsafe pinned {role} name')
        path = ci.work / name
        url = base + quote(name, safe='')
        ci.download(url, path, name)
        require(path.stat().st_size == entry['size'] and sha256_file(path) == entry['sha256'],
                f'{name}: public bytes differ from the pin')
        ci.authenticate('Full SDK ' + role, path, url, entry)
    manifest = read(ci.work / slot['manifest']['name'])
    target = {'os': operating_system, 'arch': arch}
    require((manifest['version'], manifest['profile'], manifest['target'], manifest['host'],
             manifest['commit'], manifest['source_commit'], manifest['working_tree_dirty']) ==
            (version, 'full', target, target, pins['producer_commit'], pins['producer_commit'], False),
            'the signed manifest does not describe the pinned producer and native target')
    for role in ('archive', 'contract'):
        pin = slot[role]
        matches = [item for item in manifest['assets'] if item['name'] == pin['name']]
        require(len(matches) == 1 and all(matches[0][key] == pin[key] for key in ('size', 'sha256')),
                f'public {role} pin differs from the signed manifest')
        if role == 'archive':
            archive = matches[0]
    require(archive['contract'] == slot['contract']['name'] and
            archive['install']['content_sha256'] == slot['content_sha256'],
            'the signed manifest does not bind the pinned SDK and toolchain')
    return write_sdk_source(ci.work / 'full-source.json', pem, {
        'release_base': base, 'version': version, 'profile': 'full', 'manifest': slot['manifest'],
        'archive': slot['archive']['name'], 'signature': slot['archive']['signature'],
        'contract': slot['contract']['name'], 'contract_sha256': slot['contract']['sha256'],
        'content_sha256': slot['content_sha256'],
    }, publisher=publisher)


def call(ci, cli, label, *args, expect=0):
    out, err = ci.run(label, [cli, '--json', *args], timeout=420, expect=expect)
    result = json.loads(out)
    require(result['schema'] == 'crt-cli.bootstrap-result' and result['format'] == 1 and
            result['ok'] is (expect == 0), f'{label}: invalid CLI outcome')
    return result['data'], err


def exercise(ci, cli, root, tools, profile, content, contract, *, web_sdk=None):
    name = root.name
    web = web_sdk is not None
    call(ci, cli, name + '-new', 'new', root, '--language', 'cxx' if web else 'c',
         '--sdk-profile', profile, '--runtime-linkage', 'shared' if profile == 'full' else 'static')
    project = ('--project', root)
    tail = ()
    if profile == 'full':
        path = root / 'crt.json'
        manifest = read(path)
        target = manifest['targets'][0]
        source = 'src/main/browser.cpp' if web else 'src/main/main.c'
        target.update(sources=[source], sdk_libraries=['crtui_skia', 'crtweb_view'] if web else ['crtui'])
        manifest['tests'] = [dict(target, name=name + '-test')]
        marker = 'crtui: pixels=pass'
        if web:
            # The example is shipped in the installed SDK. Its smoke path
            # exercises workers, page load, pixels and JS on desktopless CI.
            (root / source).write_bytes((web_sdk / 'examples/web-browser/main.cc').read_bytes())
            (root / 'src/main/test.cpp').write_text(WEB_TEST, encoding='utf-8')
            manifest['tests'][0]['sources'] = ['src/main/test.cpp']
            marker, tail = 'crtweb_browser: load=pass pixels=pass script=pass', ('--', '--smoke')
        else:
            (root / source).write_text(UI, encoding='utf-8')
        write(path, manifest)
        if not web:
            lock = (root / 'crt.lock').read_bytes()
            refused, _ = call(ci, cli, name + '-wrong-profile', 'configure', *project, *tools,
                              '--sdk', ci.host_pins['sdk']['content_sha256'], expect=1)
            require('profile' in refused['message'] and (root / 'crt.lock').read_bytes() == lock,
                    'a refused Dev selection changed the Full project')
        call(ci, cli, name + '-configure', 'configure', *project, *tools, '--sdk', content)
        build_args = ()
    else:
        # With both profiles installed, an unresolved Dev build must still select Dev.
        marker, build_args = 'Hello from CRT', tools

    built, _ = call(ci, cli, name + '-build', 'build', *project, *build_args)
    selection = built['selection']
    expected_target = dict(zip(('os', 'arch'), TARGETS[ci.host][:2]))
    require((selection['source'], selection['profile'], selection['target'], selection['sdk_content_sha256'],
             selection['contract_sha256']) == ('store', profile, expected_target, content, contract),
            f'{name}: an unexpected SDK was selected')
    lock = sha256_file(root / 'crt.lock')
    doctor, _ = call(ci, cli, name + '-doctor', 'doctor', '--scope', 'project', *project)
    require(doctor['checks']['manifest_sdk_tool_binding'] == 'pass', 'project Doctor did not verify the binding')
    environment, _ = call(ci, cli, name + '-env', 'env', '--profile', 'app-run', *project)
    fixed = environment['fixed']
    if web:
        for key, relative in {'CRTWEB_HOST': 'libexec/crtweb/crtweb_host' + EXE,
                              'CRTWEB_PROCESS_DIR': 'libexec/crtweb',
                              'FONTCONFIG_FILE': 'share/crt/web-fonts.conf'}.items():
            value = fixed[key]
            if ci.host.startswith('win-') and key == 'FONTCONFIG_FILE':
                # The contract declares this path in the CRT /<drive>/ namespace.
                value = value[1] + ':' + value[2:]
            require(Path(value) == web_sdk / relative, f'{key}: path outside the selected SDK')
        if ci.host.startswith('win-'):
            private = PureWindowsPath(fixed['CRTWEB_PRIVATE_LIB_DIR'])
            require(private in [PureWindowsPath(p) for p in fixed['CRTWEB_WORKER_DLL_SEARCH'].split(';')] and
                    private not in [PureWindowsPath(p) for p in fixed['PATH'].split(';')],
                    'the private DLL directory must be visible to Web workers only')
    else:
        require('CRTWEB_HOST' not in fixed and 'FONTCONFIG_FILE' not in fixed, 'unexpected Web runtime variables')
    tested, trial = call(ci, cli, name + '-test', 'test', *project)
    ran, run = call(ci, cli, name + '-run', 'run', *project, *tail)
    require(tested['outcomes'] and all(result['exit_code'] == 0 for result in tested['outcomes']) and
            ran['outcomes'][0]['exit_code'] == 0 and marker in run and (profile == 'dev' or marker in trial),
            f'{name}: missing application success marker')
    warm, _ = call(ci, cli, name + '-warm-build', 'build', *project)
    require(warm['cache']['executed'] == 0 and sha256_file(root / 'crt.lock') == lock,
            f'{name}: warm build changed the project binding')
    return {'selection': selection, 'marker': marker, 'lock_sha256': lock, 'warm': warm['cache']}


def replay(ci, pins):
    cli = candidate(ci, pins)
    if ci.host.startswith('win-'):
        # dict(os.environ) upper-cases names on Windows, and the pinned 0.6.0 candidate matches them case-sensitively:
        # under 'SYSTEMROOT' it does not forward SystemRoot to the application, which needs it to open sockets.
        ci.env.pop('SYSTEMROOT', None)
        ci.env['SystemRoot'] = os.environ['SystemRoot']
    ci.summary['cli'] = pins['cli']
    replay_public(ci, pins, cli)


def replay_package(host, executable, work, llvm_bin):
    """Run the public Full SDK workflows with the executable extracted from a release archive; returns the evidence.

    No SystemRoot spelling workaround here: the packaged CLI must forward the variable as Windows hands it over.
    """
    ci = Ci(argparse.Namespace(host=host, pins=ROOT / '.github/ci/pins.json', work=work, llvm_bin=llvm_bin, os_sdk=None))
    ci.summary['executable_sha256'] = sha256_file(executable)
    try:
        replay_public(ci, read(PINS), executable)
        require(sha256_file(executable) == ci.summary['executable_sha256'], 'the executable changed during the replay')
        ci.summary['result'] = 'pass'
    except (CiError, publisher_signature.SignatureError, OSError, ValueError, KeyError, TypeError,
            subprocess.SubprocessError) as error:
        ci.summary.update(result='fail', error=str(error))
        raise
    finally:
        write(ci.work / 'full-sdk-replay.json', ci.summary)
    return ci.summary


def replay_public(ci, pins, cli):
    # An Actions token is used only to retrieve CI artifacts, never by the CLI or the applications.
    for name in ('GH_TOKEN', 'GITHUB_TOKEN'):
        ci.env.pop(name, None)
    if ci.host.startswith('win-'):
        # WebView builds its native AF_UNIX address from TMPDIR.
        ci.env['TMPDIR'] = str(ci.work / 'tmp')
    slot = pins['hosts'][ci.host]
    ci.summary.update(os=platform.platform(), full=slot)
    tools = ci.tools()
    ci.record_versions()
    ci.summary['native_tools'] = dict(zip(tools[::2], tools[1::2]))
    pem = ci.roots()
    source = full_source(ci, pins, pem)
    dev_source = ci.sdk_source(pem)
    empty, _ = call(ci, cli, 'empty-store', 'sdk', 'list')
    require(empty['sdks'] == [], 'the replay requires an empty initial store')
    full, _ = call(ci, cli, 'full-acquire', 'sdk', 'acquire', '--source', source)
    acquisition = full['acquisition']
    require(full['already_installed'] is False and acquisition['publisher_authentication'] == 'signature_verified'
            and acquisition['publisher_signature_sha256'] == slot['archive']['signature']['sha256']
            and acquisition['manifest_sha256'] == slot['manifest']['sha256']
            and full['identity']['content_sha256'] == slot['content_sha256']
            and any(item['size'] == slot['archive']['size'] and item['sha256'] == slot['archive']['sha256']
                    for item in acquisition['downloads']), 'Full SDK acquisition differs from the public pins')
    reuse, _ = call(ci, cli, 'full-acquire-reuse', 'sdk', 'acquire', '--source', source)
    require(reuse['already_installed'] and reuse['acquisition']['downloads'] == [], 'exact reuse used the network')
    dev_pin = ci.host_pins['sdk']
    dev, _ = call(ci, cli, 'dev-acquire', 'sdk', 'acquire', '--source', dev_source)
    require(dev['identity']['content_sha256'] == dev_pin['content_sha256'] and
            dev['acquisition']['publisher_authentication'] == 'signature_verified', 'Dev control acquisition differs')
    listed, _ = call(ci, cli, 'coexisting-sdks', 'sdk', 'list')
    require({(item['version'], item['profile'], item['stage']) for item in listed['sdks']} ==
            {(pins['version'], 'dev', '02-cxx'), (pins['version'], 'full', '06-web')},
            'Dev and Full of the same version did not coexist')
    for profile, received in (('full', full), ('dev', dev)):
        verified, _ = call(ci, cli, profile + '-verify', 'sdk', 'verify', received['identity']['directory'])
        require(verified['verified'] is True, f'{profile}: SDK verification failed')
    sdk = ci.work / 'home/.crt/sdks' / full['identity']['directory']
    apps = ci.work / 'projects'
    apps.mkdir()
    ci.summary['apps'] = {}
    for name, profile, pin, web in (('dev', 'dev', dev_pin, False),
                                    ('ui', 'full', slot, False),
                                    ('web', 'full', slot, True)):
        contract = pin['contract_sha256'] if profile == 'dev' else pin['contract']['sha256']
        ci.summary['apps'][name] = exercise(ci, cli, apps / name, tools, profile,
                                           pin['content_sha256'], contract, web_sdk=sdk if web else None)
    for profile, received in (('full', full), ('dev', dev)):
        verified, _ = call(ci, cli, profile + '-post-verify', 'sdk', 'verify', received['identity']['directory'])
        require(verified['verified'] is True, f'{profile}: SDK verification failed after execution')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True, choices=TARGETS)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--llvm-bin')
    parser.add_argument('--os-sdk')
    args = parser.parse_args()
    args.pins = ROOT / '.github/ci/pins.json'
    ci = None
    try:
        require(host_key() == args.host, 'run the replay on its native host')
        ci = Ci(args)
        replay(ci, read(PINS))
        ci.summary['result'] = 'pass'
        print(f'{args.host}: public Full SDK and native Dev/UI/Web replay passed')
        return 0
    except (CiError, publisher_signature.SignatureError, OSError, ValueError, KeyError, TypeError,
            subprocess.SubprocessError) as error:
        if ci:
            ci.summary.update(result='fail', error=str(error))
        print(f'Full SDK replay failed: {error}', file=sys.stderr)
        return 1
    finally:
        if ci:
            write(ci.work / 'full-sdk-replay.json', ci.summary)


if __name__ == '__main__':
    sys.exit(main())
