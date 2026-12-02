#!/usr/bin/env python3
"""Real Ctrl-C through a pseudo-terminal on Linux, for `run` and for a build blocked at the compiler.

Test-host tooling, never a CLI runtime dependency; run `replay_cancellation_linux.py prepare` first.

The earlier probes send SIGINT with kill(). Here the CLI runs on a controlling terminal and the harness writes the byte 0x03 to the
terminal master: the line discipline, not this script, delivers SIGINT to the foreground process group, which is what a user's Ctrl-C does.
A test harness, not a product tool. Liveness is judged from recorded pids, never from command-line text.
"""
import argparse, json, os, pty, select, signal, subprocess, sys, time, shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_cancellation_linux as cancellation
import replay_lifecycle_common as common

LLVM = None  # set from --llvm-bin before any case runs
results = []


def rec(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': str(detail)[:500]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  :: ' + str(detail)[:260]), flush=True)


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        return Path('/proc/%d/stat' % pid).read_text().rsplit(')', 1)[1].split()[0] != 'Z'
    except OSError:
        return False


def descendants(root):
    kids = {}
    for e in Path('/proc').iterdir():
        if e.name.isdigit():
            try:
                kids.setdefault(int((e / 'stat').read_text().rsplit(')', 1)[1].split()[1]), []).append(int(e.name))
            except (OSError, ValueError, IndexError):
                pass
    out, st = [], [root]
    while st:
        for c in kids.get(st.pop(), []):
            out.append(c); st.append(c)
    return out


def run_on_tty(argv, env, until, timeout=40):
    """Start argv on a new controlling terminal. Wait until `until()` is true, then type Ctrl-C.

    Returns (typed, status, terminal output). status is the raw wait status when the child ended by itself and ('TIMEOUT', status) only when it
    was still running after `timeout` seconds and had to be killed. The terminal master reports EIO as soon as the child closes the terminal;
    that ends the *reading*, not the wait, so the wait status is always collected before deciding whether the child timed out.
    """
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(argv[0], argv, env)
    out = b''
    t0, sent, reading = time.time(), False, True
    while time.time() - t0 < timeout:
        if reading:
            r, _, _ = select.select([fd], [], [], 0.05)
            if r:
                try:
                    chunk = os.read(fd, 4096)
                except OSError:
                    chunk = b''
                if not chunk:
                    reading = False
                else:
                    out += chunk
        else:
            time.sleep(0.05)
        if not sent and until():
            os.write(fd, b'\x03')   # Ctrl-C typed at the terminal
            sent = True
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            return sent, status, out
    os.kill(pid, signal.SIGKILL)
    _, status = os.waitpid(pid, 0)
    return sent, ('TIMEOUT', status), out


def main():
    global LLVM
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--work', required=True, help='a work tree made by replay_cancellation_linux.py prepare')
    ap.add_argument('--llvm-bin', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    W = Path(args.work).resolve()
    prepared = json.loads((W / 'prepared.json').read_text(encoding='utf-8'))
    common.llvm_tools(args.llvm_bin)
    LLVM = Path(args.llvm_bin).resolve()
    cli = Path(prepared['cli']); sdk = prepared['sdk_content']; out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    home = Path(prepared['home']); env = {'HOME': str(home), 'PATH': '/nonexistent', 'LC_ALL': 'C', 'TERM': 'xterm'}
    tools = W / 'tools'
    cancellation.build_slow_compilers(tools, LLVM)   # the same native stand-in the other replay builds; rebuilt here so this replay needs no particular order
    flags = ['--cc', str(LLVM / 'clang'), '--cxx', str(LLVM / 'clang++'), '--linker', str(LLVM / 'ld.lld'), '--ar', str(LLVM / 'llvm-ar')]

    def new(name):
        p = W / '프로젝트 공간' / name; shutil.rmtree(p, ignore_errors=True)
        subprocess.run([str(cli), 'new', str(p), '--language', 'c'], env=env, check=True, capture_output=True); return p

    # --- run of a program that never ends
    p = new('pty-run'); pidfile = p / 'child.pid'
    (p / 'src/main/main.c').write_text('#include <stdio.h>\n#include <unistd.h>\nint main(void){FILE*f=fopen("%s","w");if(f){fprintf(f,"%%d\\n",(int)getpid());fclose(f);}puts("started");fflush(stdout);for(;;)sleep(1);}\n' % pidfile)
    done = subprocess.run([str(cli), 'build', '--project', str(p), '--sdk', sdk, *flags], env=env, capture_output=True, text=True)
    child = {'pid': None}

    def child_up():
        if pidfile.exists() and pidfile.read_text().strip():
            child['pid'] = int(pidfile.read_text().split()[0]); return alive(child['pid'])
        return False
    sent, status, tty = run_on_tty([str(cli), 'run', '--project', str(p)], env, child_up)
    time.sleep(0.5)
    code = os.waitstatus_to_exitcode(status) if not isinstance(status, tuple) else status
    rec('Ctrl-C on a terminal stops `run`: the CLI exits 130 and the program (alive before) is gone',
        done.returncode == 0 and sent and code == 130 and child['pid'] and not alive(child['pid']),
        'build %r, typed %r, CLI exit %r, program pid %r alive after %r' % (done.returncode, sent, code, child['pid'], alive(child['pid']) if child['pid'] else None))
    (out / 'pty-run.tty').write_bytes(tty)

    # --- a first build blocked at the compiler
    p = new('pty-build'); (tools / 'slowcc.real').write_text(str(LLVM / 'clang') + '\n')
    for f in ('slowcc.alive',): (tools / f).unlink(missing_ok=True)
    (tools / 'slowcc.hold').write_text('')
    before = {r: (p / r).read_bytes() if (p / r).exists() else None for r in ('crt.lock', '.crt/local.json')}
    wrapped = {'pids': []}

    def compiler_up():
        a = tools / 'slowcc.alive'
        if a.exists() and a.read_text().strip():
            wrapped['pids'] = [int(x) for x in a.read_text().split()]; return any(alive(x) for x in wrapped['pids'])
        return False
    sent, status, tty = run_on_tty([str(cli), 'build', '--project', str(p), '--sdk', sdk, '--cc', str(tools / 'slowcc'), *flags[2:]], env, compiler_up)
    time.sleep(0.5); (tools / 'slowcc.hold').unlink(missing_ok=True)
    code = os.waitstatus_to_exitcode(status) if not isinstance(status, tuple) else status
    after = {r: (p / r).read_bytes() if (p / r).exists() else None for r in ('crt.lock', '.crt/local.json')}
    rec('Ctrl-C on a terminal cancels a first build blocked at the compiler: exit 130, the compiler (alive before) is gone, lock and binding unchanged',
        sent and code == 130 and wrapped['pids'] and not any(alive(x) for x in wrapped['pids']) and after == before,
        'typed %r, CLI exit %r, compiler pids %r still alive %r, state unchanged %r' % (sent, code, wrapped['pids'], [x for x in wrapped['pids'] if alive(x)], after == before))
    (out / 'pty-build.tty').write_bytes(tty)
    r = subprocess.run([str(cli), 'build', '--project', str(p), '--sdk', sdk, *flags], env=env, capture_output=True, text=True)
    rec('the next build after the terminal Ctrl-C succeeds', r.returncode == 0, r.stderr[-160:])
    (out / 'results.json').write_text(json.dumps({'passed': all(x['ok'] for x in results), 'cases': results}, ensure_ascii=False, indent=1))
    print('%d/%d cases passed' % (sum(x['ok'] for x in results), len(results)))
    return 0 if all(x['ok'] for x in results) else 1


if __name__ == '__main__':
    sys.exit(main())
