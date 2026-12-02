#!/usr/bin/env python3
"""Cancellation, failure and interrupted-install replay for the exact published crt-cli archive on Linux (aarch64 or x86_64).

Test-host tooling, never a CLI runtime dependency. `prepare` downloads the host's published CLI, SDK, Host Tools and zlib source, checks every one
against its pin or its signed checksum and installs the SDK; `run` then drives the cancellation cases. Host-specific digests and paths come from
.github/ci/*.json and from `--llvm-bin`, never from this file.

Each case runs the packaged `crt-cli` with a cleared environment, an empty PATH, a private HOME and a work path containing a space and Hangul.
The cases send the signals that Ctrl-C, a terminal close and a task terminate action use. Ctrl-C typed on a terminal is a separate replay
(replay_terminal_cancel_linux.py). Raw output of every command is kept in --out.

Two traps are guarded explicitly:
  * "no process is left" is only evidence if the process existed before the signal: each cancellation case first waits for the slow
    compiler wrapper (`slowcc`, built from tools/native/slow_compiler.c) to report that it started, records its pid and its descendants, and only then signals the CLI.
  * the CLI's own argument list is never matched: liveness is decided from recorded pids, not from command-line text.
"""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

LLVM = None  # set from --llvm-bin before any case runs
results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': str(detail)[:600]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  :: ' + str(detail)[:300]), flush=True)
    return ok


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        state = Path('/proc/%d/stat' % pid).read_text().rsplit(')', 1)[1].split()[0]
    except OSError:
        return False
    return state != 'Z'


def descendants(root):
    """pids whose ancestor chain contains root (read from /proc, so it also sees reparented-then-recorded children)."""
    children = {}
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            stat = (entry / 'stat').read_text()
            ppid = int(stat.rsplit(')', 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        children.setdefault(ppid, []).append(int(entry.name))
    found, stack = [], [root]
    while stack:
        pid = stack.pop()
        for child in children.get(pid, []):
            found.append(child)
            stack.append(child)
    return found


class Harness:
    def __init__(self, cli, sdk_content, out, work, key=None):
        self.cli, self.sdk, self.out, self.work = Path(cli), sdk_content, Path(out), Path(work)
        self.home = self.work / '시험 home'
        self.tools = self.work / 'tools'
        self.n = 0

    def env(self):
        return {'HOME': str(self.home), 'PATH': '/nonexistent', 'LC_ALL': 'C'}

    def log(self, label):
        self.n += 1
        return self.out / ('%03d-%s' % (self.n, label.replace(' ', '_').replace('/', '_')[:50]))

    def run(self, label, *args, timeout=600, home=None):
        base = self.log(label)
        env = self.env()
        if home is not None:
            env['HOME'] = str(home)
        with open(str(base) + '.out', 'w') as o, open(str(base) + '.err', 'w') as e:
            done = subprocess.run([str(self.cli), *map(str, args)], stdout=o, stderr=e, env=env, timeout=timeout)
        return done.returncode, Path(str(base) + '.out').read_text(), Path(str(base) + '.err').read_text()

    def start(self, label, *args, group=True):
        """Start the CLI in its own session so a signal to its group stands for Ctrl-C without touching this harness."""
        base = self.log(label)
        o, e = open(str(base) + '.out', 'w'), open(str(base) + '.err', 'w')
        proc = subprocess.Popen([str(self.cli), *map(str, args)], stdout=o, stderr=e, env=self.env(), start_new_session=group)
        proc.base = base
        return proc

    def finish(self, proc, timeout=60):
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            code = proc.wait()
            code = ('TIMEOUT', code)
        return code

    # -- the slow compiler ---------------------------------------------------------------------------------------------
    def wrapper(self, language='c'):
        return 'slowcc' if language == 'c' else 'slowcxx'

    def hold(self, language='c'):
        (self.tools / (self.wrapper(language) + '.alive')).unlink(missing_ok=True)
        (self.tools / (self.wrapper(language) + '.hold')).write_text('')

    def release(self):
        for name in ('slowcc', 'slowcxx'):
            (self.tools / (name + '.hold')).unlink(missing_ok=True)

    def wait_wrapper(self, language='c', timeout=30):
        flag = self.tools / (self.wrapper(language) + '.alive')
        end = time.time() + timeout
        while time.time() < end:
            if flag.exists() and flag.read_text().strip():
                return [int(x) for x in flag.read_text().split()]
            time.sleep(0.05)
        return []

    def tool_flags(self, slow=True, language='c'):
        """The slow wrapper replaces the compiler the project actually uses: --cc for C, --cxx for C++."""
        cc, cxx = LLVM / 'clang', LLVM / 'clang++'
        if slow and language == 'c':
            cc = self.tools / 'slowcc'
        if slow and language != 'c':
            cxx = self.tools / 'slowcxx'
        return ['--cc', cc, '--cxx', cxx, '--linker', LLVM / 'ld.lld', '--ar', LLVM / 'llvm-ar']

    def new(self, name, language='c'):
        project = self.work / '프로젝트 공간' / name
        shutil.rmtree(project, ignore_errors=True)
        code, _, err = self.run('new-' + name, 'new', project, '--language', language)
        assert code == 0, err
        return project


def lock_state(project):
    out = {}
    for rel in ('crt.lock', '.crt/local.json'):
        p = project / rel
        out[rel] = p.read_bytes() if p.exists() else None
    return out


def no_outputs(project):
    native = project / 'out' / 'native'
    if not native.exists():
        return True
    return not [p for p in native.rglob('*') if p.is_file() and p.suffix in ('.o', '') and p.name not in ('last-build.json',) and not p.name.endswith('.json')]


def cancellation_case(h, sig_name, sig, language, mode):
    """mode: first (no binding yet) or rebuild (bound project, source changed).

    The project always uses the slow wrapper as its C compiler. With no `.hold` file the wrapper hands over to the real clang at
    once, so the preparation build is fast; with `.hold` present the compiler is demonstrably running while the signal arrives.
    """
    project = h.new('cancel-%s-%s-%s' % (mode, sig_name, language), language)
    tools = h.tool_flags(slow=True, language=language)
    sdk = ['--sdk', h.sdk]
    label = '%s build canceled by %s (%s)' % (mode, sig_name, language)
    h.release()
    if mode == 'rebuild':
        code, _, err = h.run('prepare-%s-%s' % (sig_name, language), 'build', '--project', project, *sdk, *tools)
        if code != 0:
            return record(label + ': preparation build', False, err[-200:])
        source = project / 'src' / 'main' / ('main.c' if language == 'c' else 'main.cpp')
        source.write_text(source.read_text() + '\n/* changed for the rebuild */\n')
        args = ['build', '--project', project]
    else:
        args = ['build', '--project', project, *sdk, *tools]
    before = lock_state(project)
    h.hold(language)
    proc = h.start('cancel-%s-%s-%s' % (mode, sig_name, language), *args)
    pids = h.wait_wrapper(language)
    started = {p for p in pids if alive(p)}
    if not started:
        h.release()
        h.finish(proc, 120)
        return record(label + ': the slow compiler was running before the signal', False, 'wrapper pids %r, none alive' % pids)
    tree = started | set(sum((descendants(p) for p in started), []))
    if sig_name == 'SIGINT':
        os.killpg(proc.pid, sig)   # what a terminal's Ctrl-C does: the whole foreground group
    else:
        os.kill(proc.pid, sig)     # a signal addressed to the CLI alone
    code = h.finish(proc, 60)
    time.sleep(0.5)
    expected = 128 + int(sig)
    left = [p for p in tree if alive(p)]
    after = lock_state(project)
    h.release()
    ok = code == expected and not left and after == before
    record(label, ok, 'exit %r (expected %d), compiler pids that were running %r, still alive %r, lock and binding unchanged %r'
           % (code, expected, sorted(started), left, after == before))
    if mode == 'first':
        written = sorted(str(p.relative_to(project)) for p in (project / 'out').rglob('*.o')) if (project / 'out').exists() else []
        record(label + ': no object file was written', not written, written)
    code, out, err = h.run('recover-%s-%s-%s' % (mode, sig_name, language), 'build', '--project', project, *sdk, *tools) if mode == 'first' \
        else h.run('recover-%s-%s-%s' % (mode, sig_name, language), 'build', '--project', project)
    record(label + ': the next build succeeds', code == 0, err[-200:])
    return ok


SLEEPER = r'''#include <stdio.h>
#include <unistd.h>
int main(void) {
    /* The CLI clears the environment, so the pid file path is substituted into the source by the probe. */
    FILE* f = fopen("PIDFILE_PLACEHOLDER", "w");
    if (f) { fprintf(f, "%d\n", (int)getpid()); fclose(f); }
    puts("sleeper started");
    fflush(stdout);
    for (;;) sleep(1);
}
'''


def run_cancellation_case(h, sig_name, sig):
    """`crt-cli run` of a program that never ends. The program records its pid, then the CLI is canceled.

    SIGINT is sent to the CLI's whole process group (what a terminal's Ctrl-C does); the others go to the CLI alone. SIGKILL cannot
    be handled: the documented limit is that the CLI dies and the program keeps running, which this case checks as a limit and then
    cleans up, so it is recorded as the expected outcome and not as a pass of the cancellation contract.
    """
    name = 'run-%s' % sig_name
    project = h.new(name, 'c')
    pidfile = project / 'child.pid'
    source = project / 'src' / 'main' / 'main.c'
    source.write_text(SLEEPER.replace('PIDFILE_PLACEHOLDER', str(pidfile)))
    code, _, err = h.run('build-' + name, 'build', '--project', project, '--sdk', h.sdk, *h.tool_flags(slow=False))
    if code != 0:
        return record('%s: the sleeper builds' % name, False, err[-200:])
    proc = h.start('run-' + name, 'run', '--project', project)
    end = time.time() + 30
    while time.time() < end and not (pidfile.exists() and pidfile.read_text().strip()):
        time.sleep(0.05)
    if not (pidfile.exists() and pidfile.read_text().strip()):
        os.killpg(proc.pid, signal.SIGKILL)
        h.finish(proc, 10)
        return record('%s: the program started before the signal' % name, False, 'no pid file')
    child = int(pidfile.read_text().split()[0])
    if not alive(child):
        h.finish(proc, 10)
        return record('%s: the program was alive before the signal' % name, False, 'pid %d' % child)
    if sig_name == 'SIGINT':
        os.killpg(proc.pid, sig)
    else:
        os.kill(proc.pid, sig)
    code = h.finish(proc, 60)
    time.sleep(0.5)
    still = alive(child)
    if sig_name == 'SIGKILL':
        # The documented limit: the CLI is killed and cannot forward anything, so the program is reparented and keeps running.
        ok = code == -int(sig) and still
        record('run canceled by SIGKILL: the CLI dies and the program keeps running (the documented limit)', ok,
               'CLI exit %r, program pid %d alive %r' % (code, child, still))
        if still:
            os.kill(child, signal.SIGKILL)
        return ok
    expected = 128 + int(sig)
    ok = code == expected and not still
    return record('run canceled by %s stops the program' % sig_name, ok,
                  'CLI exit %r (expected %d), program pid %d was alive before and alive after: %r' % (code, expected, child, still))


def sdk_list(h, home):
    """(ok, installed identities) read from the JSON listing; ok guards against a failed command looking like an empty store."""
    env = {'HOME': str(home), 'PATH': '/nonexistent', 'LC_ALL': 'C'}
    done = subprocess.run([str(h.cli), '--json', 'sdk', 'list'], capture_output=True, text=True, env=env, timeout=60)
    try:
        data = json.loads(done.stdout)
        return bool(data.get('ok')) and done.returncode == 0, [x.get('directory', x) if isinstance(x, dict) else x for x in data['data']['sdks']]
    except (ValueError, KeyError):
        return False, None


def staging_entries(home):
    root = Path(home) / '.crt' / 'sdks' / '.staging'
    return sorted(p.name for p in root.iterdir()) if root.is_dir() else None


def compile_error_case(h, language):
    ext = 'c' if language == 'c' else 'cpp'
    project = h.new('error-' + language, language)
    source = project / 'src' / 'main' / ('main.' + ext)
    good = source.read_text()
    code, _, err = h.run('bind-error-' + language, 'build', '--project', project, '--sdk', h.sdk, *h.tool_flags(slow=False))
    if code != 0:
        return record('compile error (%s): the project binds' % language, False, err[-200:])
    before = lock_state(project)
    source.write_text(good + '\nint this_is_not_valid( {\n')
    code, _, err = h.run('broken-' + language, 'build', '--project', project)
    failed = code != 0
    record('compile error (%s): the build fails' % language, failed, 'exit %r; %s' % (code, err[-160:].replace('\n', ' ')))
    record('compile error (%s): lock and binding are preserved' % language, lock_state(project) == before)
    code, out, err = h.run('doctor-error-' + language, '--json', 'doctor', '--scope', 'project', '--project', project)
    record('compile error (%s): project Doctor passes afterwards' % language, code == 0, err[-160:])
    source.write_text(good)
    code, _, err = h.run('fixed-' + language, 'build', '--project', project)
    record('compile error (%s): the restored source builds' % language, code == 0, err[-160:])


def interrupted_install_case(h, sig_name, sig, key, archive, manifest, manifest_sha, signature):
    """Interrupt `sdk install` after staging has begun. Nothing may be published and a rerun must succeed."""
    home = h.work / ('설치 home %s' % sig_name)
    shutil.rmtree(home, ignore_errors=True)
    home.mkdir(parents=True)
    ok_list, listed = sdk_list(h, home)
    if not (ok_list and listed == []):
        return record('install %s: the store starts empty' % sig_name, False, 'ok=%r listed=%r' % (ok_list, listed))
    env = {'HOME': str(home), 'PATH': '/nonexistent', 'LC_ALL': 'C'}
    base = h.log('install-' + sig_name)
    o, e = open(str(base) + '.out', 'w'), open(str(base) + '.err', 'w')
    proc = subprocess.Popen([str(h.cli), '--json', 'sdk', 'install', '--archive', str(archive), '--release-manifest', str(manifest),
                             '--release-manifest-sha256', manifest_sha, '--publisher-key', str(key), '--signature', str(signature)],
                            stdout=o, stderr=e, env=env, start_new_session=True)
    # Staging has begun when something appears inside .staging; interrupt then, not before.
    end = time.time() + 60
    began = None
    while time.time() < end and proc.poll() is None:
        entries = staging_entries(home)
        if entries:
            began = entries
            break
        time.sleep(0.005)
    if began is None:
        h.finish(proc, 60)
        return record('install %s: staging began before the signal' % sig_name, False, 'the install finished or never staged (exit %r)' % proc.poll())
    os.kill(proc.pid, sig)
    code = h.finish(proc, 60)
    ok_list, listed = sdk_list(h, home)
    leftover = staging_entries(home)
    record('install interrupted by %s: the CLI is ended by the signal' % sig_name, code == -int(sig) or code == 128 + int(sig),
           'exit %r (staging held %r when signaled)' % (code, began))
    record('install interrupted by %s: nothing is published' % sig_name, ok_list and listed == [], 'ok=%r listed=%r' % (ok_list, listed))
    code, out, err = h.run('install-rerun-' + sig_name, '--json', 'sdk', 'install', '--archive', str(archive), '--release-manifest', str(manifest),
                           '--release-manifest-sha256', manifest_sha, '--publisher-key', str(key), '--signature', str(signature), home=home)
    # A rerun against the same store must install now; "already_installed" would mean it ran against a different store.
    rerun = json.loads(out) if out.strip() else {}
    data = rerun.get('data', {})
    record('install interrupted by %s: a rerun installs into the same store' % sig_name,
           code == 0 and data.get('already_installed') is False and str(home) in data.get('path', ''),
           'exit %r already_installed %r path %r' % (code, data.get('already_installed'), data.get('path')))
    ok_list, listed = sdk_list(h, home)
    record('install interrupted by %s: exactly one SDK is installed' % sig_name, ok_list and listed is not None and len(listed) == 1, listed)
    finals = staging_entries(home)
    record('install interrupted by %s: .staging holds no entry afterwards' % sig_name, finals == [], finals)


def comm(pid):
    try:
        return Path('/proc/%d/comm' % pid).read_text().strip()
    except OSError:
        return None


def port_list(h, home):
    """(ok, items). `port list` takes no options: a usage error must not read as an empty store, so ok is required."""
    env = {'HOME': str(home), 'PATH': '/nonexistent', 'LC_ALL': 'C'}
    done = subprocess.run([str(h.cli), '--json', 'port', 'list'], capture_output=True, text=True, env=env, timeout=60)
    try:
        data = json.loads(done.stdout)
        return bool(data.get('ok')) and done.returncode == 0, data['data']['items']
    except (ValueError, KeyError):
        return False, None


def port_cancellation_case(h, phase, sig_name, sig, host_tools, host_tools_sha, zlib):
    """Cancel `port build zlib` while the named phase runs: `configure` is the mksh phase, `make` the phase with make and the compiler."""
    label = 'port build zlib canceled by %s during %s' % (sig_name, phase)
    home = h.work / ('포트 home %s %s' % (phase, sig_name))
    shutil.rmtree(home, ignore_errors=True)
    home.mkdir(parents=True)
    shutil.copytree(h.work / '시험 home' / '.crt' / 'sdks', home / '.crt' / 'sdks', symlinks=True)
    shutil.rmtree(home / '.crt' / 'ports', ignore_errors=True)
    project = h.new('port-%s-%s' % (phase, sig_name), 'c')
    code, _, err = h.run('bind-port-%s-%s' % (phase, sig_name), 'build', '--project', project, '--sdk', h.sdk, *h.tool_flags(slow=False), home=home)
    if code != 0:
        return record(label + ': the project binds', False, err[-200:])
    ok_list, items = port_list(h, home)
    if not (ok_list and items == []):
        return record(label + ': the port store starts empty', False, 'ok=%r items=%r' % (ok_list, items))
    before = lock_state(project)
    env = {'HOME': str(home), 'PATH': '/nonexistent', 'LC_ALL': 'C'}
    base = h.log('port-' + phase + '-' + sig_name)
    o, e = open(str(base) + '.out', 'w'), open(str(base) + '.err', 'w')
    proc = subprocess.Popen([str(h.cli), 'port', 'build', 'zlib', '--project', str(project), '--archive', str(zlib), '--host-tools', str(host_tools),
                             '--host-tools-sha256', host_tools_sha], stdout=o, stderr=e, env=env, start_new_session=True)
    wanted = {'configure': 'mksh', 'make': 'make', 'compile': 'clang'}[phase]
    seen, end = {}, time.time() + 60
    while time.time() < end and proc.poll() is None:
        tree = descendants(proc.pid)
        names = {pid: comm(pid) for pid in tree}
        if wanted in names.values():
            seen = {pid: n for pid, n in names.items() if n}
            break
        time.sleep(0.002)
    if not seen:
        h.finish(proc, 60)
        return record(label + ': the phase was running before the signal', False, 'phase %r never observed (exit %r)' % (wanted, proc.poll()))
    if sig_name == 'SIGINT':
        os.killpg(proc.pid, sig)
    else:
        os.kill(proc.pid, sig)
    code = h.finish(proc, 90)
    time.sleep(0.5)
    expected = 128 + int(sig)
    left = [pid for pid in seen if alive(pid)]
    ok_list, items = port_list(h, home)
    record(label, code == expected and not left, 'exit %r (expected %d); %d descendants observed (%s) before the signal, still alive %r'
           % (code, expected, len(seen), ','.join(sorted(set(seen.values()))), left))
    record(label + ': nothing is published', ok_list and items == [], 'ok=%r items=%r' % (ok_list, items))
    record(label + ': the project binding is unchanged', lock_state(project) == before)
    code, out, err = h.run('port-rerun-%s-%s' % (phase, sig_name), '--json', 'port', 'build', 'zlib', '--project', project, '--archive', zlib, '--host-tools', host_tools,
                           '--host-tools-sha256', host_tools_sha, home=home, timeout=600)
    try:
        data = json.loads(out)['data']
    except (ValueError, KeyError):
        data = {}
    item = data.get('item') or ''
    record(label + ': the rerun publishes into the same store',
           code == 0 and data.get('already_published') is False and item.startswith(str(home) + '/.crt/ports/store/') and item.endswith(data.get('build_key') or '!'),
           'exit %r already_published %r item %r' % (code, data.get('already_published'), item))
    key = data.get('build_key')
    ok_list, items = port_list(h, home)
    record(label + ': the store lists exactly that item', ok_list and key and len(items) == 1, 'items=%r key=%r' % (items, key))
    code, _, err = h.run('port-verify-%s-%s' % (phase, sig_name), 'port', 'verify', key or 'missing', '--project', project, home=home)
    record(label + ': port verify passes', code == 0, err[-160:])
    return True


def build_slow_compilers(tools, llvm_bin):
    """Compile tools/native/slow_compiler.c twice (a C and a C++ stand-in) and point each at the real compiler it hands over to.

    The CLI refuses a shell-script compiler, so the stand-in has to be a native program, built here with the host clang. The two copies keep
    separate .hold/.alive/.real files, which is how a C and a C++ case stay independent of each other.
    """
    tools.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parent / 'native' / 'slow_compiler.c'
    for name, real in (('slowcc', 'clang'), ('slowcxx', 'clang++')):
        binary = tools / name
        done = subprocess.run([str(Path(llvm_bin) / 'clang'), '-O1', '-o', str(binary), str(source)], capture_output=True, text=True)
        if done.returncode != 0:
            raise SystemExit('cannot build the slow compiler stand-in: ' + done.stderr[-300:])
        (tools / (name + '.real')).write_text(str(Path(llvm_bin) / real) + '\n')
        for suffix in ('.hold', '.alive'):
            (tools / (name + suffix)).unlink(missing_ok=True)


def main():
    global LLVM
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    prep = sub.add_parser('prepare', help='download, verify and install the published CLI, SDK, Host Tools and zlib source into --work')
    prep.add_argument('--work', required=True)
    prep.add_argument('--host', help='default: this machine (linux-x64 or linux-arm64)')
    prep.add_argument('--version', default='0.5.0')
    go = sub.add_parser('run', help='drive the cancellation cases against the prepared tree')
    go.add_argument('--work', required=True)
    go.add_argument('--llvm-bin', required=True, help='directory with clang, clang++, ld.lld and llvm-ar')
    go.add_argument('--out', required=True)
    go.add_argument('--groups', default='run,build,diag,install,port')
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import replay_lifecycle_common as common
    if args.command == 'prepare':
        try:
            result = common.prepare(args.host or common.host_key(), args.work, args.version)
        except common.ReplayError as error:
            print('PREPARE FAIL: %s' % error, file=sys.stderr)
            return 1
        print('prepared %s: CLI %s, SDK %s' % (result['host'], result['cli_archive_sha256'][:12], result['sdk_content'][:12]))
        return 0
    work = Path(args.work).resolve()
    prepared = json.loads((work / 'prepared.json').read_text(encoding='utf-8'))
    common.llvm_tools(args.llvm_bin)
    LLVM = Path(args.llvm_bin).resolve()
    build_slow_compilers(work / 'tools', LLVM)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    h = Harness(prepared['cli'], prepared['sdk_content'], out, work)
    groups = set(args.groups.split(','))
    if 'port' in groups:
        if 'host_tools' not in prepared:
            raise SystemExit('the port group needs Host Tools and the zlib source; this host has no integration pin for them')
        for phase, sig_name, sig in [('configure', 'SIGINT', signal.SIGINT), ('make', 'SIGTERM', signal.SIGTERM),
                                     ('make', 'SIGHUP', signal.SIGHUP), ('make', 'SIGINT', signal.SIGINT),
                                     ('compile', 'SIGINT', signal.SIGINT), ('compile', 'SIGTERM', signal.SIGTERM),
                                     ('compile', 'SIGHUP', signal.SIGHUP)]:
            port_cancellation_case(h, phase, sig_name, sig, Path(prepared['host_tools']), prepared['host_tools_manifest_sha256'], Path(prepared['zlib']))
    if 'diag' in groups:
        for language in ('c', 'cxx'):
            compile_error_case(h, language)
    if 'install' in groups:
        ci, _, _, key, _ = common.pins(prepared['host'])
        sdk = Path(prepared['sdk_dir'])
        manifest = sdk / ci['sdk']['manifest']['name']
        archive = sdk / ci['sdk']['archive']
        for sig_name, sig in [('SIGINT', signal.SIGINT), ('SIGTERM', signal.SIGTERM), ('SIGKILL', signal.SIGKILL)]:
            interrupted_install_case(h, sig_name, sig, key, archive, manifest, ci['sdk']['manifest']['sha256'], Path(str(archive) + '.sig'))
    if 'run' in groups:
        for sig_name, sig in [('SIGINT', signal.SIGINT), ('SIGTERM', signal.SIGTERM), ('SIGHUP', signal.SIGHUP), ('SIGKILL', signal.SIGKILL)]:
            run_cancellation_case(h, sig_name, sig)
    if 'build' in groups:
        for sig_name, sig, language, mode in [('SIGINT', signal.SIGINT, 'c', 'first'), ('SIGTERM', signal.SIGTERM, 'cxx', 'first'),
                                              ('SIGHUP', signal.SIGHUP, 'c', 'first'), ('SIGINT', signal.SIGINT, 'c', 'rebuild')]:
            cancellation_case(h, sig_name, sig, language, mode)
    (out / 'results.json').write_text(json.dumps({'passed': all(r['ok'] for r in results), 'cases': results}, indent=2, ensure_ascii=False))
    print('%d/%d cases passed' % (sum(r['ok'] for r in results), len(results)))
    return 0 if all(r['ok'] for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
