#!/usr/bin/env python3
"""Provision the signed inputs and launch the native Windows cancellation replay."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from ci_bootstrap import WINDOWS_IMPORT_ARCH, windows_sdk_path
from replay_lifecycle_common import ROOT, ReplayError, child_env, host_key, llvm_tools, prepare, sha256_file


def invoke(report, label, command, *, env=None, check=True, timeout=3600):
    done = subprocess.run(list(map(str, command)), cwd=ROOT, env=env, capture_output=True, timeout=timeout)
    (report / (label + '.out')).write_bytes(done.stdout)
    (report / (label + '.err')).write_bytes(done.stderr)
    if check and done.returncode:
        raise ReplayError('%s exited %s: %s' % (label, done.returncode, (done.stdout + done.stderr)[-2500:].decode('utf-8', 'replace')))
    return done


def build_cli_program(report, label, seed, project, flags, env, executable):
    done = invoke(report, label, [seed, 'build', '--project', project, '--json', *flags], env=env)
    reply = json.loads(done.stdout)
    output = project / 'out' / 'native' / executable
    if not reply['ok'] or sha256_file(output) != reply['data']['executable_sha256']:
        raise ReplayError('%s executable differs from its build receipt' % label)
    return output


def build_slow_compiler(report, cc, os_sdk, output):
    source = ROOT / 'tools/native/slow_compiler_windows.c'
    normal = invoke(report, 'slowcc-native', [cc, '-O1', '-fuse-ld=lld', source, '-o', output], check=False)
    if normal.returncode == 0:
        return
    # A native ARM64 LLVM installation need not come with ARM64 MSVC startup libraries.
    version = os_sdk.parents[1]
    includes = version.parents[1] / 'Include' / version.name
    resource = Path(invoke(report, 'clang-resource', [cc, '-print-resource-dir']).stdout.decode().strip())
    arch = 'aarch64' if os_sdk.name == 'arm64' else 'x86_64'
    builtins = resource / 'lib' / 'windows' / ('clang_rt.builtins-%s.lib' % arch)
    invoke(report, 'slowcc-ucrt', [cc, '-O1', '-fno-stack-protector', '-mno-stack-arg-probe', '-nostdlib', '-fuse-ld=lld',
           *[flag for name in ('ucrt', 'shared', 'um') for flag in ('-isystem', includes / name)],
           source, ROOT / 'tools/native/windows_start_nocrt.c', '-o', output,
           '-Xlinker', '/entry:mainCRTStartup', '-Xlinker', '/subsystem:console', '-Xlinker', '/stack:4194304,4194304',
           '-L', os_sdk, '-L', version / 'ucrt' / os_sdk.name, '-lkernel32', '-lshell32', '-lucrt',
           *([builtins] if builtins.is_file() else [])])


def download_sdk_candidate(args, work, report, arch):
    """Download the external package of one exact successful CRT SDK integration job."""
    repo = 'webos21/crt'
    api = lambda path: json.loads(subprocess.check_output(['gh', 'api', f'repos/{repo}/{path}']))
    run = api(f'actions/runs/{args.sdk_run}')
    if (run['path'] != '.github/workflows/sdk-integration.yml' or run['head_sha'] != args.sdk_commit or
            run['event'] != 'workflow_dispatch'):
        raise ReplayError('expected a manual CRT SDK integration run at the requested commit')
    jobs = api(f"actions/runs/{args.sdk_run}/attempts/{run['run_attempt']}/jobs")['jobs']
    if not any(job['name'] == f'sdk (windows-{arch})' and job['conclusion'] == 'success' for job in jobs):
        raise ReplayError('the requested Windows SDK job must pass its producer verification')
    name = f'sdk-windows-{arch}-{args.sdk_commit}'
    artifacts = api(f'actions/runs/{args.sdk_run}/artifacts')['artifacts']
    matches = [item for item in artifacts if item['name'] == name and not item['expired']]
    if len(matches) != 1 or not re.fullmatch(r'sha256:[0-9a-f]{64}', matches[0].get('digest', '')):
        raise ReplayError('expected one identified Windows SDK artifact')
    assets = work / 'candidate'
    invoke(report, 'candidate-download', ['gh', 'run', 'download', args.sdk_run, '--repo', repo,
                                         '--name', name, '--dir', assets])
    return assets, {'producer_run': args.sdk_run, 'artifact': matches[0]}


def install_sdk_candidate(args, work, report, seed, env):
    arch = 'aarch64' if args.host == 'win-arm64' else 'x86_64'
    if args.sdk_run:
        assets, origin = download_sdk_candidate(args, work, report, arch)
    else:
        assets, origin = args.sdk_assets.resolve(strict=True), {'local_assets': str(args.sdk_assets.resolve())}
    manifests = list(assets.rglob(f'release-manifest-dev-windows-{arch}.json'))
    if len(manifests) != 1:
        raise ReplayError('expected one candidate SDK release manifest')
    manifest = manifests[0]
    data = json.loads(manifest.read_bytes())
    target = {'os': 'windows', 'arch': arch}
    if data['source_commit'] != args.sdk_commit or data['target'] != target or data['profile'] != 'dev':
        raise ReplayError('candidate SDK provenance or target does not match the requested producer run')
    archives = [asset for asset in data['assets'] if 'install' in asset]
    if len(archives) != 1 or Path(archives[0]['name']).name != archives[0]['name']:
        raise ReplayError('expected one candidate SDK archive with a flat name')
    asset = archives[0]
    archive = manifest.parent / asset['name']
    installed = invoke(report, 'candidate-install', [seed, '--json', 'sdk', 'install', '--archive', archive,
                       '--release-manifest', manifest, '--release-manifest-sha256', sha256_file(manifest)], env=env)
    identity = json.loads(installed.stdout)['data']['identity']
    if identity['content_sha256'] != asset['install']['content_sha256']:
        raise ReplayError('installed SDK content does not match the candidate manifest')
    (report / 'candidate-sdk.json').write_text(json.dumps({**origin, 'commit': args.sdk_commit,
        'manifest_sha256': sha256_file(manifest), 'archive_sha256': asset['sha256'],
        'installed': identity}, indent=2) + '\n', encoding='utf-8')
    return identity['content_sha256']


def run_replay(host, cli, sdk_content, llvm_bin, work, report, prepared, *, console, zlib_version=None, repeat=0):
    """Replay an identified CLI using the given SDK store and signed port inputs."""
    env = child_env(prepared['home'])
    seed = prepared['cli']
    tools = llvm_tools(llvm_bin)
    os_sdk = Path(windows_sdk_path(WINDOWS_IMPORT_ARCH[host]))
    flags = ['--sdk', sdk_content, '--os-sdk', os_sdk]
    for name, path in tools.items():
        flags += ['--' + name, path]

    sender = work / 'sender'
    invoke(report, 'sender-new', [seed, 'new', sender, '--language', 'c', '--json'], env=env)
    shutil.copyfile(ROOT / 'tools/native/windows_signal_sender.c', sender / 'src/main/main.c')
    sender_exe = build_cli_program(report, 'sender-build', seed, sender, flags, env, 'sender.exe')
    slowcc = work / 'test-tools' / 'slowcc.exe'
    slowcc.parent.mkdir()
    build_slow_compiler(report, tools['cc'], os_sdk, slowcc)
    evidence = {key: sha256_file(path) for key, path in {'cli': cli, 'sender': sender_exe, 'slowcc': slowcc}.items()}
    evidence.update({'os_sdk': str(os_sdk), 'host': host})
    (report / 'executables.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')

    extra = ['--zlib-version', zlib_version] if zlib_version else []
    groups = ['shell', 'run', 'build', 'port', 'unsupported', *(['console'] if console else [])]
    if repeat:
        groups = ['port']
        extra += ['--port-phases', 'configure', '--repeat', str(repeat)]
    logs = work / 'logs'
    try:
        done = invoke(report, 'cancellation', [sys.executable, ROOT / 'tools/replay_cancellation_windows.py', '--cli', cli,
                      '--sender', sender_exe, '--slowcc', slowcc, '--host-tools', prepared['host_tools'],
                      '--host-tools-sha256', prepared['host_tools_manifest_sha256'], '--zlib', prepared['zlib'],
                      '--sdk', sdk_content, '--home', prepared['home'], '--llvm-bin', llvm_bin,
                      '--os-sdk', os_sdk, '--work', work / 'jobs', '--out', logs,
                      '--groups', *groups, *extra], check=False, timeout=5400 if repeat else 3600)
    finally:
        for path in logs.glob('*'):
            if path.suffix in ('.out', '.err', '.json'):
                shutil.copyfile(path, report / path.name)
    print(done.stdout.decode('utf-8', 'replace'))
    if done.returncode:
        print(done.stderr.decode('utf-8', 'replace'), file=sys.stderr)
    return done.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True, choices=WINDOWS_IMPORT_ARCH)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--llvm-bin', required=True, type=Path)
    candidate = parser.add_mutually_exclusive_group()
    candidate.add_argument('--sdk-run', type=int, help='CRT SDK integration run for a local-only candidate')
    candidate.add_argument('--sdk-assets', type=Path, help='external directory of locally verified candidate SDK assets')
    parser.add_argument('--sdk-commit', help='exact CRT producer commit for --sdk-run')
    parser.add_argument('--console', action='store_true', help='select the native console Ctrl-C gate')
    parser.add_argument('--rerun-rounds', type=int, default=0,
                        help='only repeat "cancel port configure, rebuild", with the signed CLI 0.6.0 and the pinned SDK')
    args = parser.parse_args()
    if args.host != host_key():
        parser.error('the replay must run on its native Windows host')
    has_candidate = args.sdk_run is not None or args.sdk_assets is not None
    if (has_candidate != bool(args.sdk_commit) or (args.sdk_commit and not re.fullmatch(r'[0-9a-f]{40}', args.sdk_commit)) or
            (args.sdk_run is not None and args.sdk_run < 1)):
        parser.error('candidate mode requires --sdk-run or --sdk-assets and a full --sdk-commit')
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    report = work / 'report'
    report.mkdir()
    prepared_dir = work / 'inputs'
    prepared = prepare(args.host, prepared_dir, **({'version': '0.6.0'} if args.rerun_rounds else {}))
    shutil.copyfile(prepared_dir / 'prepared.json', report / 'inputs.json')
    seed = prepared['cli']
    env = child_env(prepared['home'])
    tools = llvm_tools(args.llvm_bin)
    os_sdk = Path(windows_sdk_path(WINDOWS_IMPORT_ARCH[args.host]))
    sdk_content = install_sdk_candidate(args, work, report, seed, env) if has_candidate else prepared['sdk_content']
    flags = ['--sdk', sdk_content, '--os-sdk', os_sdk]
    for name, path in tools.items():
        flags += ['--' + name, path]

    project = work / 'cli-src'
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT)
    for name in filter(None, tracked.decode('utf-8').split('\0')):
        source = ROOT / name
        if source.is_file():
            target = project / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    cli = Path(seed) if args.rerun_rounds else build_cli_program(report, 'cli-build', seed, project, flags, env, 'crt-cli.exe')

    return run_replay(args.host, cli, sdk_content, args.llvm_bin, work, report, prepared, console=args.console,
                      repeat=args.rerun_rounds)


if __name__ == '__main__':
    sys.exit(main())
