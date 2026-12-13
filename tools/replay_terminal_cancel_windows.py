#!/usr/bin/env python3
"""Replay keyboard Ctrl-C with the exact Windows CLI release candidate."""

import argparse
import ctypes as ct
import json
import os
from msvcrt import get_osfhandle
from pathlib import Path
import subprocess
import sys
import time

from ci_release import names, production_package_identity, require_artifact_match, require_commit
from package_cli_archive import verify
from replay_cancellation_windows import Watch, descendants
from replay_lifecycle_common import child_env, find_tool, host_key, pins, prepare_port_inputs, sha256_file, spki_sha256
from windows_pseudoconsole import Pseudoconsole, check, kernel


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, data):
    stage = path.with_suffix('.tmp')
    stage.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    stage.replace(path)


def guest(work):
    """Run inside the terminal. The guest never sends a control event."""
    config = load(work / 'guest.json')
    mode = ct.c_ulong()
    console_input = os.open('CONIN$', os.O_RDWR | os.O_BINARY)
    try:
        handle = ct.c_void_p(get_osfhandle(console_input))
        check(kernel.GetConsoleMode(handle, ct.byref(mode)))
        check(kernel.SetConsoleMode(handle, mode.value | 1))  # ENABLE_PROCESSED_INPUT
    finally:
        os.close(console_input)
    check(kernel.SetConsoleCtrlHandler(None, False))
    ping = [str(Path(os.environ['SystemRoot']) / 'System32/ping.exe'), '-n', '360', '127.0.0.1']
    procs = []
    try:
        control = subprocess.Popen(ping, stdout=subprocess.DEVNULL)
        procs.append(control)
        unrelated = subprocess.Popen(ping, stdout=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        procs.append(unrelated)
        with (work / 'cancel.out').open('xb') as out, (work / 'cancel.err').open('xb') as err:
            cli = subprocess.Popen(config['argv'], cwd=work, env=config['env'], stdout=out, stderr=err)
        procs.append(cli)
        check(kernel.SetConsoleCtrlHandler(None, True))  # Only the launcher ignores Ctrl-C.
        save(work / 'active.json', {'guest': os.getpid(), 'cli': cli.pid, 'control': control.pid,
                                    'unrelated': unrelated.pid, 'processed_input': True})
        deadline = time.monotonic() + config['timeout']
        while cli.poll() is None and not (work / 'ready.json').exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        if (work / 'ready.json').exists() and cli.poll() is None:
            with open('CONOUT$', 'w', encoding='ascii') as display:
                print('CRT keyboard replay READY - press Ctrl+C now', file=display, flush=True)
        try:
            cli_exit = cli.wait(timeout=max(1, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            cli_exit = None
        try:
            control_exit = control.wait(timeout=5)
        except subprocess.TimeoutExpired:
            control_exit = None
        save(work / 'guest-result.json', {'cli_exit': cli_exit, 'control_exit': control_exit,
                                         'unrelated_alive': unrelated.poll() is None})
    finally:
        for proc in reversed(procs):
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=10)


def extract(args, work, ci):
    release = args.release_dir.resolve(strict=True)
    n = names(args.host, None, args.serial, production=True)
    archive = release / n['archive']
    sums = release / n['sums']
    digest = require_artifact_match(archive, sums.read_text(encoding='ascii'), archive.name)
    package = load(release / 'release.json')
    executable = production_package_identity(package, host=args.host, commit=require_commit(args.commit),
                                          names=n, archive=archive, digest=digest, sdk=ci['sdk'])
    receipt = load(args.verify_receipt)
    if (receipt.get('archive_sha256'), receipt.get('host'), receipt.get('tag'),
            receipt.get('windows_replay', {}).get('executable_sha256')) != (digest, args.host, n['tag'], executable):
        raise ValueError('Windows native verification receipt differs from the candidate')
    info = verify(archive, work / 'extracted')
    cli = Path(info['root']) / info['executable']
    if sha256_file(cli) != executable or info['manifest_sha256'] != receipt['manifest_sha256']:
        raise ValueError('extracted executable differs from the candidate receipt')
    return cli, digest, executable


def await_tree(work, watch):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline and not (work / 'guest-result.json').is_file():
        if (work / 'active.json').is_file():
            active = load(work / 'active.json')
            snapshot = watch.snapshot()
            children = {pid for pid, parent, _ in snapshot if parent == active['cli']}
            grandchildren = {pid for pid, parent, _ in snapshot if parent in children}
            owned = descendants(active['cli'], [(pid, parent, Path(name)) for pid, parent, name in snapshot])
            if children and grandchildren and any(name.lower().removesuffix('.exe') == 'sleep' for _, _, name in owned):
                return {'active': active, 'processes': snapshot, 'children': sorted(children),
                        'grandchildren': sorted(grandchildren)}
        time.sleep(0.05)
    raise TimeoutError('the nested shell and its grandchild did not reach the keyboard checkpoint')


def run(args):
    if args.host != host_key():
        raise ValueError('the candidate must run on its native Windows host')
    work = args.work.resolve()
    work.mkdir(parents=True)
    ci, host_tools, zlib, key, expected_spki = pins(args.host)
    if spki_sha256(key) != expected_spki:
        raise ValueError('publisher key differs from the pin')
    cli, archive_sha256, executable_sha256 = extract(args, work, ci)
    inputs = prepare_port_inputs(host_tools, zlib, key, work / 'inputs')
    home = work / 'home'
    home.mkdir()
    env = child_env(home)
    done = subprocess.run([str(cli), '--version'], cwd=work, env=env, capture_output=True, timeout=15, check=True)
    if done.stdout.strip() != b'crt-cli 0.6.0':
        raise ValueError('unexpected candidate version')
    finish = work / 'finish'
    script = work / 'job.sh'
    if "'" in finish.as_posix():
        raise ValueError('the fixture path must not contain a single quote')
    script.write_text(f"if [ -f '{finish.as_posix()}' ]; then printf rerun; exit 0; fi\n"
                      "trap '' TERM\n/system/bin/sh -c '/system/bin/sleep 330; :'\n:\n",
                      encoding='utf-8', newline='\n')
    command = [str(cli), '--json', 'shell', '--host-tools', inputs['host_tools'], '--host-tools-sha256',
               inputs['host_tools_manifest_sha256'], '--script', str(script), '--directory', str(work), '--timeout', '340']
    timeout = 300 if args.mode == 'terminal' else 65
    save(work / 'guest.json', {'argv': [*command, '--work-root', str(work / 'shell')],
                              'env': env, 'timeout': timeout})
    argv = [sys.executable, str(Path(__file__).resolve()), '--guest', str(work)]
    watch = Watch([work], [cli])
    console = None
    try:
        if args.mode == 'conpty':
            console = Pseudoconsole(argv, work, work / 'terminal.vt')
        else:
            subprocess.run([str(find_tool('wt.exe')), '-w', 'new', 'new-tab', '--title',
                            'CRT keyboard replay', '--suppressApplicationTitle', *argv], check=True, timeout=15)
        ready = await_tree(work, watch)
        save(work / 'ready.json', ready)
        if console:
            console.interrupt()
        print(f'{args.mode}: keyboard checkpoint ready', flush=True)
        deadline = time.monotonic() + timeout + 10
        outcome = work / 'guest-result.json'
        while not outcome.is_file() and time.monotonic() < deadline:
            time.sleep(0.05)
        result = load(outcome)
        left = watch.snapshot()
        clean = (result['cli_exit'] == 130 and result['control_exit'] == 0xC000013A
                 and result['unrelated_alive'] and not left and not (work / 'cancel.out').read_bytes())
        rerun = False
        if clean:
            finish.touch()
            done = subprocess.run([*command, '--work-root', str(work / 'rerun')], cwd=work, env=env, capture_output=True, timeout=30)
            (work / 'rerun.out').write_bytes(done.stdout)
            (work / 'rerun.err').write_bytes(done.stderr)
            rerun = done.returncode == 0 and json.loads(done.stdout)['data']['stdout'] == 'rerun'
        evidence = {'passed': clean and rerun, 'host': args.host, 'mode': args.mode, 'commit': args.commit,
                    'archive_sha256': archive_sha256, 'executable_sha256': executable_sha256,
                    'host_tools_manifest_sha256': inputs['host_tools_manifest_sha256'],
                    'before': ready, 'after': result, 'survivors': left, 'rerun': rerun}
        save(work / 'result.json', evidence)
        print(json.dumps(evidence, indent=2))
        return 0 if evidence['passed'] else 1
    finally:
        watch.sweep()
        if console:
            console.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    if len(sys.argv) == 3 and sys.argv[1] == '--guest':
        guest(Path(sys.argv[2]))
        return 0
    parser.add_argument('--host', required=True, choices=('win-x64', 'win-arm64'))
    parser.add_argument('--mode', choices=('conpty', 'terminal'), default='conpty')
    parser.add_argument('--release-dir', type=Path, required=True)
    parser.add_argument('--verify-receipt', type=Path, required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--serial', type=int, default=1)
    parser.add_argument('--work', type=Path, required=True)
    return run(parser.parse_args())


if __name__ == '__main__':
    sys.exit(main())
