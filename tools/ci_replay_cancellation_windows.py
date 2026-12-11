#!/usr/bin/env python3
"""Provision the signed inputs and launch the native Windows cancellation replay."""

import argparse
import json
from pathlib import Path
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
           *[flag for name in ('ucrt', 'shared', 'um') for flag in ('-imsvc', includes / name)],
           source, ROOT / 'tools/native/windows_start_nocrt.c', '-o', output,
           '-Xlinker', '/entry:mainCRTStartup', '-Xlinker', '/subsystem:console', '-Xlinker', '/stack:4194304,4194304',
           '-L', os_sdk, '-L', version / 'ucrt' / os_sdk.name, '-lkernel32', '-lshell32', '-lucrt',
           *([builtins] if builtins.is_file() else [])])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True, choices=WINDOWS_IMPORT_ARCH)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--llvm-bin', required=True, type=Path)
    args = parser.parse_args()
    if args.host != host_key():
        parser.error('the replay must run on its native Windows host')
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    report = work / 'report'
    report.mkdir()
    prepared_dir = work / 'inputs'
    prepared = prepare(args.host, prepared_dir)
    shutil.copyfile(prepared_dir / 'prepared.json', report / 'inputs.json')
    seed = prepared['cli']
    env = child_env(prepared['home'])
    tools = llvm_tools(args.llvm_bin)
    os_sdk = Path(windows_sdk_path(WINDOWS_IMPORT_ARCH[args.host]))
    flags = ['--sdk', prepared['sdk_content'], '--os-sdk', os_sdk]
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
    cli = build_cli_program(report, 'cli-build', seed, project, flags, env, 'crt-cli.exe')

    sender = work / 'sender'
    invoke(report, 'sender-new', [seed, 'new', sender, '--language', 'c', '--json'], env=env)
    shutil.copyfile(ROOT / 'tools/native/windows_signal_sender.c', sender / 'src/main/main.c')
    sender_exe = build_cli_program(report, 'sender-build', seed, sender, flags, env, 'sender.exe')
    slowcc = work / 'test-tools' / 'slowcc.exe'
    slowcc.parent.mkdir()
    build_slow_compiler(report, tools['cc'], os_sdk, slowcc)
    evidence = {key: sha256_file(path) for key, path in {'cli': cli, 'sender': sender_exe, 'slowcc': slowcc}.items()}
    evidence.update({'os_sdk': str(os_sdk), 'host': args.host})
    (report / 'executables.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')

    logs = work / 'logs'
    try:
        done = invoke(report, 'cancellation', [sys.executable, ROOT / 'tools/replay_cancellation_windows.py', '--cli', cli,
                      '--sender', sender_exe, '--slowcc', slowcc, '--host-tools', prepared['host_tools'],
                      '--host-tools-sha256', prepared['host_tools_manifest_sha256'], '--zlib', prepared['zlib'],
                      '--sdk', prepared['sdk_content'], '--home', prepared['home'], '--llvm-bin', args.llvm_bin,
                      '--os-sdk', os_sdk, '--work', work / 'jobs', '--out', logs], check=False)
    finally:
        for path in logs.glob('*'):
            if path.suffix in ('.out', '.err', '.json'):
                shutil.copyfile(path, report / path.name)
    print(done.stdout.decode('utf-8', 'replace'))
    if done.returncode:
        print(done.stderr.decode('utf-8', 'replace'), file=sys.stderr)
    return done.returncode


if __name__ == '__main__':
    sys.exit(main())
