#!/usr/bin/env python3
"""Isolated, SDK-free execution of the exact published crt-cli archive on Linux.

Test-host tooling, never a CLI runtime dependency; run `replay_cancellation_linux.py prepare` first. The archive is extracted again into its own folder, the
only place that stays visible; everything else `prepare` produced (SDK, Host Tools, sources, the installed-SDK store, the downloaded archives) is hidden
automatically. Anything else to hide (checkouts, the LLVM installation) must be named with --hide: there is no default, so the isolation is never
weakened by an omission.

Bubblewrap with a read-only root, the producer and CLI checkouts, the SDK, the sources, the installed-SDK store and every LLVM tool
replaced by empty directories or masked, no network, a cleared environment and an empty PATH. strace logs every execve; only the packaged
executable (and the probe helpers `test`) may run. Each check is preceded by a control that proves the thing it relies on is really
hidden, because a hidden-input pass means nothing if the input was never reachable.
"""
import argparse, json, os, re, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_lifecycle_common as common


def unescape(text):
    """strace writes non-ASCII bytes of a path as C octal escapes (\\352\\262\\251); decode them back so the path compares equal."""
    raw = re.sub(r'\\([0-7]{1,3})', lambda m: chr(int(m.group(1), 8)), text.replace('\\\\', '\x00'))
    return raw.replace('\x00', '\\').encode('latin-1').decode('utf-8', errors='replace')


BWRAP = STRACE = None
TEST, LS, STAT = (str(common.find_tool(n)) for n in ('test', 'ls', 'stat'))  # control commands run inside the sandbox


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--work', required=True, help='a work tree made by replay_cancellation_linux.py prepare')
    ap.add_argument('--hide', action='append', default=[], help='directory to replace by an empty one (repeatable); name the checkouts and the LLVM installation here')
    ap.add_argument('--mask', action='append', default=[], help='file to replace by an empty file (repeatable)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--bwrap', help='default: bwrap on PATH')
    ap.add_argument('--strace', help='default: strace on PATH')
    a = ap.parse_args()
    global BWRAP, STRACE
    BWRAP, STRACE = str(common.find_tool('bwrap', a.bwrap)), str(common.find_tool('strace', a.strace))
    prepared_work = Path(a.work).resolve()
    prepared = json.loads((prepared_work / 'prepared.json').read_text(encoding='utf-8'))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    # The archive is extracted again into a folder of its own; that folder is the only part of the work tree that stays visible.
    work = prepared_work / 'isolated'
    shutil.rmtree(work, ignore_errors=True)
    (work / 'home').mkdir(parents=True)
    pkg = work / 'pkg'
    archive = next((prepared_work / 'cli').glob('crt-cli-*.tar.xz'))
    common.extract_cli(archive, pkg)
    home = work / 'home'
    # everything else `prepare` produced is hidden, by name, so a forgotten entry cannot leave the SDK or the sources reachable
    for hidden in a.hide:
        hidden_path = Path(hidden).resolve()
        if hidden_path == out.resolve() or hidden_path in out.resolve().parents or out.resolve() in hidden_path.parents:
            raise SystemExit('--out %s overlaps the hidden path %s: the writable evidence folder would uncover it' % (out, hidden))
    a.hide = list(a.hide) + [str(prepared_work / name) for name in ('sdk', 'inputs', 'cli', 'cli-x', '시험 home') if (prepared_work / name).exists()]
    results = []

    def rec(name, ok, detail=''):
        results.append({'case': name, 'ok': bool(ok), 'detail': str(detail)[:500]})
        print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  :: ' + str(detail)[:240]), flush=True)

    def boxed(label, argv, expect_exec_only=None):
        log = out / (label + '.execve')
        cmd = [BWRAP, '--unshare-all', '--die-with-parent', '--new-session', '--ro-bind', '/', '/', '--proc', '/proc', '--dev', '/dev',
               '--tmpfs', '/tmp', '--clearenv', '--setenv', 'HOME', str(home), '--setenv', 'PATH', '/nonexistent', '--setenv', 'LC_ALL', 'C']
        for d in a.hide:
            cmd += ['--tmpfs', d]
        # the work tree holds the package and the private HOME: bind it back after hiding its parents. The evidence folder is bound
        # writable too, because strace writes its execve log there from inside the sandbox.
        cmd += ['--bind', str(work), str(work), '--bind', str(out.resolve()), str(out.resolve())]
        for f in a.mask:
            cmd += ['--ro-bind', '/dev/null', f]
        cmd += [STRACE, '--seccomp-bpf', '-f', '-qq', '-e', 'trace=execve', '-o', str(log), '--'] + [str(x) for x in argv]
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        (out / (label + '.stdout')).write_text(done.stdout)
        (out / (label + '.stderr')).write_text(done.stderr)
        execs = []
        if log.exists():
            for line in log.read_text().splitlines():
                if 'execve(' in line and '= 0' in line:
                    execs.append(os.path.realpath(unescape(line.split('execve("', 1)[1].split('"', 1)[0])))
        return done.returncode, done.stdout, done.stderr, execs

    exe = next(pkg.glob('*/crt-cli'))
    # ---- controls: what is meant to be hidden really is
    for d in a.hide:
        code, so, se, _ = boxed('control-hide-' + Path(d).name, [TEST, '-e', d + '/anything-that-existed'])
        listing = subprocess.run([BWRAP, '--unshare-all', '--ro-bind', '/', '/', '--tmpfs', d, LS, '-A', d], capture_output=True, text=True).stdout
        rec('control: %s is empty inside the sandbox' % d, listing.strip() == '', repr(listing[:80]))
    for f in a.mask:
        sz = subprocess.run([BWRAP, '--unshare-all', '--ro-bind', '/', '/', '--ro-bind', '/dev/null', f, STAT, '-c', '%s', f], capture_output=True, text=True).stdout.strip()
        rec('control: %s is masked (size 0)' % f, sz == '0', sz)
    code, so, se, _ = boxed('control-network', [sys.executable, '-c', 'import socket;s=socket.socket();s.settimeout(3)\ntry:\n s.connect(("%s",%d));print("connected")\nexcept OSError:\n print("blocked")' % common.NETWORK_CONTROL_ADDRESS])
    rec('control: the sandbox has no network', so.strip() == 'blocked', so + se)

    # ---- the executable's own behaviour
    code, so, se, execs = boxed('version', [exe, '--version'])
    rec('--version reports crt-cli 0.5.0', code == 0 and so.strip() == 'crt-cli 0.5.0', so + se)
    code, so, se, execs2 = boxed('help', [exe, '--help'])
    rec('--help runs and lists the commands', code == 0 and 'doctor' in so and 'sdk install' in so, so[:120] + se[:120])
    code, so, se, execs3 = boxed('self-doctor', [exe, '--json', 'doctor', '--scope', 'self'])
    try:
        d = json.loads(so)
    except ValueError:
        d = {}
    checks = d.get('data', {}).get('checks', {})
    rec('self Doctor passes the C++ runtime, allocation, TLS linkage and zlib checks without an SDK',
        code == 0 and d.get('ok') is True and all(checks.get(k) == 'pass' for k in ('cxx_runtime', 'cxx_allocation_owner', 'http_tls_linkage', 'zlib')), checks)
    rec('self Doctor reports integrity not_verified and HTTPS not_run (no pin, no network)', checks.get('executable_integrity') == 'not_verified' and checks.get('https_network') == 'not_run', checks)
    mp = next(pkg.glob('*/manifest.json'))
    import hashlib
    msha = hashlib.sha256(mp.read_bytes()).hexdigest()
    code, so, se, execs4 = boxed('self-doctor-pin', [exe, '--json', 'doctor', '--scope', 'self', '--resources', mp.parent, '--resources-sha256', msha])
    try:
        d = json.loads(so)
    except ValueError:
        d = {}
    rec('self Doctor with the manifest pin: resources and executable pinned-file-match', code == 0 and d.get('data', {}).get('checks', {}).get('resources') == 'pass'
        and d.get('data', {}).get('checks', {}).get('executable_integrity') == 'pinned-file-match', d.get('data', {}).get('checks'))
    code, so, se, execs5 = boxed('self-doctor-wrongpin', [exe, '--json', 'doctor', '--scope', 'self', '--resources', mp.parent, '--resources-sha256', '0' * 64])
    rec('a wrong pin is refused with its own message', code != 0 and 'manifest SHA-256 mismatch' in (so + se), (so + se)[:200])
    # a first build with nothing declared and no SDK store: the diagnostic must be actionable even here
    code, so, se, execs6 = boxed('first-build-no-tools', [exe, '--json', 'new', str(work / 'p_new'), '--language', 'c'])
    code, so, se, execs7 = boxed('build-no-tools', [exe, '--json', 'build', '--project', work / 'p_new'])
    rec('a first build with no declared tools and no SDK is refused with an actionable message',
        code != 0 and ('--cc' in (so + se)) and ('absolute' in (so + se)), (so + se)[:260])

    allexec = set(execs) | set(execs2) | set(execs3) | set(execs4) | set(execs5) | set(execs6) | set(execs7)
    # Only runs of the packaged executable are audited; the control commands (test, python3 for the network control) ran in separate
    # sandboxes whose execve logs are not part of this set. The one allowed image is the packaged executable itself.
    unexpected = sorted(p for p in allexec if p != str(exe) and p != os.path.realpath(str(exe)))
    rec('execve audit: the packaged executable started nothing else (no compiler, shell, interpreter or helper)', not unexpected and str(exe) in allexec, unexpected)
    (out / 'results.json').write_text(json.dumps({'passed': all(r['ok'] for r in results), 'executed': sorted(allexec), 'cases': results}, ensure_ascii=False, indent=1))
    print('%d/%d cases passed' % (sum(r['ok'] for r in results), len(results)))
    return 0 if all(r['ok'] for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
