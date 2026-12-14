#!/usr/bin/env python3
"""Cancellation of a running crt-cli job on native Windows (CRT SDK-04), with the crt-cli.exe built by the signed Dev SDK under test.

Test-host tooling, never a CLI runtime dependency. Windows has one way to signal another process: a CRT process may kill() its own
unreaped CRT child. The sender (tools/native/windows_signal_sender.c, built with the same SDK) starts crt-cli.exe, waits until the
job is demonstrably running, sends SIGTERM and waits. A case passes only if crt-cli exits 128+SIGTERM, no process of the job is left
(and some were seen before the signal, so "none left" is not vacuous), and the project state is as it was.

The console group requires a real CTRL_C_EVENT to cancel an active job and its descendants, then verifies recovery.

Liveness is decided from process image paths under directories this run owns (the job's tools, the built programs, the CLI), not
from command-line text, and only processes found that way are ever terminated by this harness.
"""
import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from ctypes import wintypes as w
from pathlib import Path

results, observations = [], []
GRACE_MS = 2000  # crt-cli's grace period before SIGKILL (src/main/process.cpp)


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': str(detail)[:700]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  :: ' + str(detail)[:300]), flush=True)
    return ok


def observe(name, detail):
    observations.append({'observation': name, 'detail': str(detail)[:700]})
    print('NOTE ' + name + ': ' + str(detail)[:300], flush=True)


# --- processes -----------------------------------------------------------------------------------------------------------------------------
class ProcessEntry(ctypes.Structure):
    _fields_ = [('size', w.DWORD), ('usage', w.DWORD), ('pid', w.DWORD), ('heap', ctypes.c_size_t), ('module', w.DWORD), ('threads', w.DWORD),
                ('parent', w.DWORD), ('priority', w.LONG), ('flags', w.DWORD), ('exe', w.WCHAR * 260)]


KERNEL = ctypes.WinDLL('kernel32', use_last_error=True)
KERNEL.CreateToolhelp32Snapshot.restype = w.HANDLE
KERNEL.OpenProcess.restype = w.HANDLE
KERNEL.CloseHandle.argtypes = [w.HANDLE]
KERNEL.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]
KERNEL.TerminateProcess.argtypes = [w.HANDLE, w.UINT]


def processes():
    snapshot = KERNEL.CreateToolhelp32Snapshot(2, 0)
    entry = ProcessEntry()
    entry.size = ctypes.sizeof(entry)
    found = []
    more = KERNEL.Process32FirstW(w.HANDLE(snapshot), ctypes.byref(entry))
    while more:
        handle = KERNEL.OpenProcess(0x1000, False, entry.pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if handle:
            buffer, size = ctypes.create_unicode_buffer(32768), w.DWORD(32768)
            if KERNEL.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                found.append((entry.pid, entry.parent, Path(buffer.value)))
            KERNEL.CloseHandle(handle)
        more = KERNEL.Process32NextW(w.HANDLE(snapshot), ctypes.byref(entry))
    KERNEL.CloseHandle(w.HANDLE(snapshot))
    return found


def terminate(pid):
    handle = KERNEL.OpenProcess(0x0001, False, pid)
    if handle:
        KERNEL.TerminateProcess(handle, 1)
        KERNEL.CloseHandle(handle)


class Watch:
    """The processes of the job: image path under an owned directory, or equal to an owned file. The sender is excluded."""

    def __init__(self, roots, files):
        self.roots = [str(Path(r).resolve()).lower() + os.sep for r in roots]
        self.files = {str(Path(f).resolve()).lower() for f in files}

    def snapshot(self):
        out = []
        for pid, parent, image in processes():
            text = str(image).lower()
            if text in self.files or any(text.startswith(r) for r in self.roots):
                out.append((pid, parent, image.name))
        return out

    def running(self):
        return [(pid, image) for pid, _, image in self.snapshot()]

    def sweep(self):
        for pid, _ in self.running():
            terminate(pid)


def descendants(root, table):
    found, parents = [], {root}
    while parents:
        step = [(pid, parent, image.name) for pid, parent, image in table if parent in parents and pid != root and pid not in {x[0] for x in found}]
        found += step
        parents = {pid for pid, _, _ in step}
    return found


def process_state(pid):
    """Command line and consumed CPU time of one process: a waiting chain and a spinning one look the same by name."""
    handle = KERNEL.OpenProcess(0x1000, False, pid)
    if not handle:
        return {}
    state = {}
    ntdll = ctypes.WinDLL('ntdll')
    ntdll.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.POINTER(w.ULONG)]
    buffer, needed = ctypes.create_string_buffer(65536 + 16), w.ULONG()
    if ntdll.NtQueryInformationProcess(handle, 60, buffer, len(buffer), ctypes.byref(needed)) == 0:  # ProcessCommandLineInformation
        length = ctypes.c_ushort.from_buffer(buffer, 0).value
        address = ctypes.c_void_p.from_buffer(buffer, ctypes.sizeof(ctypes.c_void_p)).value
        if address:
            state['command_line'] = ctypes.wstring_at(address, length // 2)
    created, ended, kernel, user = w.FILETIME(), w.FILETIME(), w.FILETIME(), w.FILETIME()
    if KERNEL.GetProcessTimes(w.HANDLE(handle), ctypes.byref(created), ctypes.byref(ended), ctypes.byref(kernel), ctypes.byref(user)):
        state['cpu_ms'] = sum((t.dwHighDateTime << 32 | t.dwLowDateTime) for t in (kernel, user)) // 10000
    KERNEL.CloseHandle(handle)
    return state


def port_job_logs(home):
    """The ends of the logs of unfinished port jobs: where configure or make stopped."""
    found = {}
    work = Path(home) / '.crt/ports/work'
    for path in sorted(work.glob('*/job/**/*.log')):
        found[path.relative_to(work).as_posix()] = path.read_bytes()[-4000:].decode('utf-8', 'replace')
    return found


def run_to_files(argv, base, env, cwd, timeout, watch):
    """Run to completion with stdout and stderr in files; returns (exit code, None), or (None, running processes) after a timeout.

    Not pipes: after a timeout subprocess.run() waits for them as long as any grandchild holds a handle, so a hung job would
    hang the harness and lose every result. The processes still running are written next to the output before they are ended."""
    with base.with_suffix('.out').open('wb') as so, base.with_suffix('.err').open('wb') as se:
        proc = subprocess.Popen(argv, stdout=so, stderr=se, env=env, cwd=cwd)
        try:
            return proc.wait(timeout=timeout), None
        except subprocess.TimeoutExpired:
            running = {pid: (pid, parent, name) for pid, parent, name in descendants(proc.pid, processes()) + watch.snapshot()}
            first = {pid: process_state(pid) for pid in running}
            time.sleep(5)  # CPU time that does not move means the chain is waiting, not working
            base.with_suffix('.hung.json').write_text(
                json.dumps({'processes': [{'pid': pid, 'parent': parent, 'image': name, **first[pid],
                                           'cpu_ms_5s_later': process_state(pid).get('cpu_ms')}
                                          for pid, parent, name in sorted(running.values())],
                            'port_job_logs': port_job_logs(env.get('HOME', cwd))}, indent=1, ensure_ascii=False),
                encoding='utf-8')
            proc.kill()
            watch.sweep()  # only processes of the owned directories are ended
            proc.wait(timeout=30)
            return None, sorted(set(name for _, _, name in running.values()))


# --- the harness ----------------------------------------------------------------------------------------------------------------------------
class Harness:
    def __init__(self, a):
        self.cli = Path(a.cli).resolve()
        self.sender = Path(a.sender).resolve()
        self.slow = Path(a.slowcc).resolve()
        self.tools = Path(a.host_tools).resolve()
        self.tools_sha = a.host_tools_sha256
        self.zlib = Path(a.zlib).resolve()
        self.zlib_version = a.zlib_version
        self.sdk = a.sdk
        self.home = Path(a.home).resolve()
        self.llvm = Path(a.llvm_bin).resolve()
        self.os_sdk = Path(a.os_sdk).resolve()
        self.work = Path(a.work).resolve()
        self.out = Path(a.out).resolve()
        self.work.mkdir(parents=True, exist_ok=False)
        self.out.mkdir(parents=True, exist_ok=False)
        (self.work / 'tmp').mkdir()
        self.watch = Watch([self.work, self.tools, self.slow.parent], [self.cli])
        self.counter = 0
        self.port_phases, self.repeat = a.port_phases, a.repeat
        self.env = {'HOME': str(self.home), 'USERPROFILE': str(self.home), 'TEMP': str(self.work / 'tmp'), 'TMP': str(self.work / 'tmp'),
                    'PATH': '', 'SystemRoot': os.environ['SystemRoot'], 'LC_ALL': 'C'}

    def stem(self, label):
        self.counter += 1
        return self.out / ('%03d-%s' % (self.counter, ''.join(c if c.isalnum() else '-' for c in label)[:60]))

    def cli_run(self, label, *args, timeout=900):
        base = self.stem(label)
        code, hung = run_to_files([str(self.cli), '--json', *map(str, args)], base, self.env, self.work, timeout, self.watch)
        if hung is not None:
            return code, {'ok': False, 'data': {'message': 'did not finish within %s s; running: %s' % (timeout, hung)}}
        stdout = base.with_suffix('.out').read_bytes()
        try:
            data = json.loads(stdout.decode('utf-8', 'replace'))
        except ValueError:
            stderr = base.with_suffix('.err').read_bytes()
            data = {'ok': False, 'data': {'message': stdout.decode('utf-8', 'replace')[:300] + stderr.decode('utf-8', 'replace')[-300:]}}
        return code, data

    def signal_run(self, label, ready, args, signal='TERM', delay_ms=300, limit=30, make_ready=None):
        """Start crt-cli under the sender. Returns the sender's record, the processes seen before the signal and the survivors."""
        base = self.stem(label)
        result = base.with_suffix('.signal.json')
        Path(ready).unlink(missing_ok=True)
        argv = [str(self.sender), str(result), str(ready), signal, str(delay_ms), str(limit), str(self.cli), '--json', *map(str, args)]
        seen = {}
        with base.with_suffix('.out').open('wb') as so, base.with_suffix('.err').open('wb') as se:
            proc = subprocess.Popen(argv, stdout=so, stderr=se, env=self.env, cwd=self.work)
            stop = threading.Event()

            def sample():
                while not stop.is_set():
                    for pid, name in self.watch.running():
                        seen[pid] = name
                    if make_ready is not None and not Path(ready).exists() and make_ready(seen, self.watch.running()):
                        Path(ready).write_text('ready', encoding='utf-8')
                    time.sleep(0.05)

            thread = threading.Thread(target=sample)
            thread.start()
            try:
                proc.wait(timeout=1200)
            finally:
                stop.set()
                thread.join()
                if proc.poll() is None:
                    proc.kill()
        time.sleep(1.5)
        left = self.watch.running()
        data = json.loads(result.read_text(encoding='utf-8')) if result.is_file() else {'exited': False, 'signal_sent': 0, 'ready_seen': False}
        data['during'] = sorted(set(seen.values()))
        data['left'] = sorted(set(name for _, name in left))
        result.write_text(json.dumps(data, indent=1), encoding='utf-8')
        if left:
            self.watch.sweep()
        return data

    def new_project(self, name, language, cc=None, cxx=None):
        project = self.work / 'projects 한글' / name
        project.parent.mkdir(exist_ok=True)
        code, data = self.cli_run('new-' + name, 'new', project, '--language', language)
        assert code == 0, data
        config = {'format': 0, 'sdk': self.sdk, 'cc': (cc or self.llvm / 'clang.exe').as_posix(), 'cxx': (cxx or self.llvm / 'clang++.exe').as_posix(),
                  'linker': (self.llvm / 'ld.lld.exe').as_posix(), 'ar': (self.llvm / 'llvm-ar.exe').as_posix(), 'os_sdk': self.os_sdk.as_posix()}
        (project / '.sdk.json').write_text(json.dumps(config), encoding='utf-8')
        return project


def state(project):
    out = []
    for name in ('crt.lock', '.crt/local.json'):
        path = project / name
        out.append(path.read_bytes() if path.is_file() else None)
    return out


def verdict(data, extra=True, fast=None):
    """The common conditions of a cancellation case; `fast` also bounds the time from the signal to the exit."""
    ok = (data.get('ready_seen') and data.get('signal_sent') == 15 and data.get('send_errno') == 0 and data.get('exited')
          and data.get('exit_status') == 143 and data.get('during') and not data.get('left') and extra)
    if fast is True:
        ok = ok and data.get('ms_after_signal', 10 ** 9) < GRACE_MS
    if fast is False:
        ok = ok and GRACE_MS <= data.get('ms_after_signal', 0) < GRACE_MS + 8000
    return ok


def detail(data):
    return {k: data.get(k) for k in ('exit_status', 'send_errno', 'ms_after_signal', 'during', 'left', 'ready_seen')}


# --- cases ---------------------------------------------------------------------------------------------------------------------------------
def shell_cases(h):
    sources = h.work / 'shell scripts 한글'
    sources.mkdir()
    handled = sources / 'handled'
    cases = [
        ('a shell command that takes the default SIGTERM', "/system/bin/sleep 60\n"),
        ('nested shells', "/system/bin/sh -c '/system/bin/sleep 60; :'\n"),
        ('a shell that traps SIGTERM', "trap 'printf handled > \"%s\"; exit 0' TERM\n/system/bin/sleep 60\n:\n" % handled.as_posix()),
        ('a shell tree that ignores SIGTERM', "trap '' TERM\n/system/bin/sleep 60\n:\n"),
    ]
    for index, (label, body) in enumerate(cases):
        ready = sources / ('ready%d' % index)
        script = sources / ('job%d.sh' % index)
        script.write_text("printf ready > '%s'\n%s" % (ready.as_posix(), body), encoding='utf-8', newline='\n')
        handled.unlink(missing_ok=True)
        data = h.signal_run('shell-%d' % index, ready, ['shell', '--host-tools', h.tools, '--host-tools-sha256', h.tools_sha, '--work-root',
                                                        h.work / ('shell job %d' % index), '--script', script, '--directory', sources, '--timeout', '120'])
        record('shell, %s: exit 143 and nothing left' % label, verdict(data), detail(data))
        observe('shell, %s: time to exit and handler' % label, {'ms_after_signal': data.get('ms_after_signal'), 'handler_ran': handled.is_file()})


APPS = {
    'c': ('#include <signal.h>\n#include <stdio.h>\n#include <unistd.h>\nint main(void) {\n  %s'
          'FILE* f = fopen("%s", "w"); if (f) { fputs("ready", f); fclose(f); }\n  for (;;) sleep(1);\n}\n'),
    'cxx': ('#include <csignal>\n#include <cstdio>\n#include <string>\n#include <unistd.h>\nint main() {\n  %s'
            'std::string path = "%s";\n  std::FILE* f = std::fopen(path.c_str(), "w"); if (f) { std::fputs("ready", f); std::fclose(f); }\n  for (;;) sleep(1);\n}\n'),
}


def run_cases(h):
    for language in ('c', 'cxx'):
        for label, ignores in (('takes the default action', False), ('ignores SIGTERM', True)):
            if language == 'cxx' and ignores:
                continue
            name = 'run_%s_%s' % (language, 'ignore' if ignores else 'default')
            project = h.new_project(name, language)
            ready = h.work / (name + '.ready')
            source = project / 'src' / 'main' / ('main.c' if language == 'c' else 'main.cpp')
            ignore = ('signal(SIGTERM, SIG_IGN);\n  ' if language == 'c' else 'std::signal(SIGTERM, SIG_IGN);\n  ') if ignores else ''
            source.write_text(APPS[language] % (ignore, ready.as_posix()), encoding='utf-8')
            code, data = h.cli_run('build-' + name, 'build', '--project', project)
            if not record('run, %s %s program: preparation build' % (language, label), code == 0, data.get('data', {}).get('message', '')):
                continue
            before = state(project)
            data = h.signal_run(name, ready, ['run', '--project', project])
            record('run, a %s program that %s: exit 143, %s, nothing left' % (language, label, 'only after the grace period' if ignores else 'before the grace period'),
                   verdict(data, state(project) == before, fast=not ignores), detail(data))


def slow_compiler(h, directory, name):
    wrapper = directory / name
    shutil.copy2(h.slow, wrapper)
    Path(str(wrapper) + '.real').write_text((h.llvm / name).as_posix() + '\n', encoding='utf-8')
    return wrapper


def build_cases(h):
    for language in ('c', 'cxx'):
        for mode in ('first', 'rebuild'):
            label = '%s build canceled while compiling (%s)' % (mode, language)
            slow = h.work / ('slow %s %s' % (language, mode))
            slow.mkdir()
            for name in ('clang.exe', 'clang++.exe'):
                slow_compiler(h, slow, name)
            wrapper = slow / ('clang.exe' if language == 'c' else 'clang++.exe')
            hold, alive = Path(str(wrapper) + '.hold'), Path(str(wrapper) + '.alive')
            h.watch.roots.append(str(slow.resolve()).lower() + os.sep)
            project = h.new_project('build_%s_%s' % (language, mode), language, cc=slow / 'clang.exe', cxx=slow / 'clang++.exe')
            if mode == 'rebuild':
                code, data = h.cli_run('prepare-' + label, 'build', '--project', project)
                if not record(label + ': preparation build', code == 0, data.get('data', {}).get('message', '')):
                    continue
                source = project / 'src' / 'main' / ('main.c' if language == 'c' else 'main.cpp')
                source.write_text(source.read_text(encoding='utf-8') + '\n/* changed for the rebuild */\n', encoding='utf-8')
            before = state(project)
            hold.write_text('hold', encoding='utf-8')
            data = h.signal_run(label, alive, ['build', '--project', project], delay_ms=500)
            hold.unlink(missing_ok=True)
            record(label + ': exit 143 after the grace period (a native compiler takes no SIGTERM), compiler gone, state unchanged',
                   verdict(data, state(project) == before, fast=False) and wrapper.name in data.get('during', []), detail(data))
            if mode == 'first':
                objects = sorted(str(p.relative_to(project)) for p in (project / 'out').rglob('*.o')) if (project / 'out').exists() else []
                record(label + ': no object file was written', not objects, objects)
            code, data2 = h.cli_run('recover-' + label, 'build', '--project', project)
            record(label + ': the next build succeeds', code == 0, data2.get('data', {}).get('message', ''))


def port_cases(h):
    base_home = h.home
    for phase, round_number in ((phase, n) for n in range(1, h.repeat + 1) for phase in h.port_phases):
        if not all(r['ok'] for r in results) and round_number > 1:
            break  # keep the state and evidence of the first failing round
        suffix = '' if h.repeat == 1 else ' %d' % round_number
        label = 'port build zlib canceled during %s%s' % (phase, suffix)
        # Each phase gets a port store of its own: a published item with the same key would be reused without building anything.
        h.home = h.work / ('home ' + phase + suffix)
        shutil.copytree(base_home / '.crt', h.home / '.crt', symlinks=True, ignore=shutil.ignore_patterns('ports'))
        h.env.update(HOME=str(h.home), USERPROFILE=str(h.home))
        cc = None
        if phase == 'configure':
            directory = h.work / ('port-configure-compiler' + suffix)
            directory.mkdir()
            cc = slow_compiler(h, directory, 'clang.exe')
        project = h.new_project('port_' + phase + suffix.replace(' ', '_'), 'c', cc=cc)
        code, data = h.cli_run('prepare-' + label, 'build', '--project', project)
        if not record(label + ': the project binds', code == 0, data.get('data', {}).get('message', '')):
            continue
        before = state(project)
        code, listed = h.cli_run('list-before-' + label, 'port', 'list')
        before_items = listed.get('data', {}).get('items')
        build_args = ('port', 'build', 'zlib', '--archive', h.zlib, '--host-tools', h.tools,
                      '--host-tools-sha256', h.tools_sha, '--project', project)
        if phase == 'configure':
            # Hold a real compiler probe inside configure. Sampling mksh alone can
            # pick up a later shell or the interval between two owned jobs.
            ready, hold = Path(str(cc) + '.alive'), Path(str(cc) + '.hold')
            hold.touch()
            try:
                data = h.signal_run(label, ready, build_args, delay_ms=500, limit=60)
            finally:
                hold.unlink()
            work = h.home / '.crt/ports/work'
            observed = {name.lower() for name in data.get('during', [])}
            phase_seen = (ready.is_file() and {cc.name, 'mksh.exe'} <= observed and 'make.exe' not in observed
                          and any(work.glob('*/job/work/zlib-*/configure.log'))
                          and not any(work.glob('*/job/logs/1-configure.log')))
        else:
            ready = h.work / 'port-make.ready'
            first = {}

            def make_ready(seen, running):
                if any(name.lower() == 'make.exe' for _, name in running):
                    first.setdefault('t', time.monotonic())
                    return time.monotonic() - first['t'] > 2
                return False

            data = h.signal_run(label, ready, build_args, delay_ms=0, limit=60, make_ready=make_ready)
            phase_seen = any(name.lower() == 'make.exe' for name in data.get('during', []))
        record(label + ': exit 143, nothing left', verdict(data) and phase_seen, {**detail(data), 'phase_confirmed': phase_seen})
        record(label + ': the project binding is unchanged', state(project) == before)
        code, listed = h.cli_run('list-after-' + label, 'port', 'list')
        items = listed.get('data', {}).get('items')
        record(label + ': nothing new is published', code == 0 and items == before_items, {'before': before_items, 'after': items})
        code, built = h.cli_run('rerun-' + label, *build_args)
        data = built.get('data', {})
        passed = code == 0 and built.get('ok') is True
        if h.zlib_version and passed:
            tests = data.get('tests', [])
            passed = (data.get('port') == 'zlib' and data.get('version') == h.zlib_version
                      and data.get('sdk', {}).get('sdk_content_sha256') == h.sdk
                      and data.get('already_published') is False
                      and len(tests) == 2 and {test['name'] for test in tests} == {'roundtrip-static', 'roundtrip-shared'}
                      and all(test['passed'] is True and test['actual'].endswith('version=' + h.zlib_version) for test in tests)
                      and any(lib.get('dll_name') == 'libz.so.' + h.zlib_version for lib in data.get('libraries', [])))
        record(label + ': the rerun publishes into the store', passed,
               data.get('message', {k: data.get(k) for k in ('version', 'build_key', 'tests')}))
        code, listed = h.cli_run('list-final-' + label, 'port', 'list')
        keys = [x if isinstance(x, str) else x.get('key') or x.get('build_key') for x in listed.get('data', {}).get('items', [])]
        record(label + ': the store lists the published item', code == 0 and bool(keys), keys)
        if keys:
            code, verified = h.cli_run('verify-' + label, 'port', 'verify', keys[-1], '--project', project)
            record(label + ': port verify passes', code == 0, verified.get('data', {}).get('message', ''))
        if h.zlib_version:
            code, warm = h.cli_run('warm-' + label, *build_args)
            cached = warm.get('data', {})
            record(label + ': the warm build verifies and reuses the same item',
                   code == 0 and warm.get('ok') is True and cached.get('already_published') is True
                   and bool(data.get('build_key')) and cached.get('build_key') == data['build_key']
                   and cached.get('version') == h.zlib_version, cached)
    h.home = base_home
    h.env.update(HOME=str(base_home), USERPROFILE=str(base_home))


def unsupported_signal_observations(h):
    sources = h.work / 'unsupported'
    sources.mkdir()
    for name in ('INT', 'HUP', 'QUIT'):
        ready = sources / (name + '.ready')
        script = sources / (name + '.sh')
        script.write_text("printf ready > '%s'\n/system/bin/sleep 6\n" % ready.as_posix(), encoding='utf-8', newline='\n')
        data = h.signal_run('unsupported-' + name, ready, ['shell', '--host-tools', h.tools, '--host-tools-sha256', h.tools_sha, '--work-root',
                                                          h.work / ('unsupported job ' + name), '--script', script, '--directory', sources], signal=name, limit=40)
        observe('SIG%s from another process' % name, detail(data))


# The console helper and CLI share a private hidden console. The helper ignores Ctrl-C after starting the CLI.
CONSOLE_HELPER = '''
import ctypes, json, os, subprocess, sys, time
config = json.load(open(sys.argv[1], encoding='utf-8'))
kernel = ctypes.WinDLL('kernel32')
# Ctrl-C handling may be switched off by whatever started this harness, and children inherit that. Switch it on before starting anything.
if not kernel.SetConsoleCtrlHandler(None, False):
    raise OSError('could not enable console Ctrl-C')
# Positive control: an ordinary native console program of the same console, which Ctrl-C must end.
ping = [os.path.join(os.environ['SystemRoot'], 'System32', 'ping.exe'), '-n', '180', '127.0.0.1']
control = subprocess.Popen(ping, stdout=subprocess.DEVNULL)
sibling = subprocess.Popen(ping, stdout=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
proc = subprocess.Popen(config['argv'], env=config['env'], cwd=config['cwd'], stdout=open(config['out'], 'wb'), stderr=open(config['err'], 'wb'))
deadline = time.time() + 120
while proc.poll() is None and time.time() < deadline and not os.path.exists(config['ready']):
    time.sleep(0.05)
if not kernel.SetConsoleCtrlHandler(None, True):
    raise OSError('could not protect the console sender')
sent = os.path.exists(config['ready']) and bool(kernel.GenerateConsoleCtrlEvent(0, 0))
if not sent:
    control.terminate()
try:
    code = proc.wait(timeout=20)
except subprocess.TimeoutExpired:
    code = None
try:
    control_code = control.wait(timeout=10)
except subprocess.TimeoutExpired:
    control_code = None
    control.kill()
unrelated_alive = sibling.poll() is None
if unrelated_alive:
    sibling.terminate()
    sibling.wait(timeout=10)
json.dump({'ready': os.path.exists(config['ready']), 'sent': sent, 'exit': code, 'control_exit': control_code,
           'unrelated_alive': unrelated_alive},
          open(config['result'], 'w', encoding='utf-8'))
'''


def console_cases(h):
    sources = h.work / 'console'
    sources.mkdir()
    helper = sources / 'helper.py'
    helper.write_text(CONSOLE_HELPER, encoding='utf-8')
    script = sources / 'job.sh'
    ready = sources / 'ready'
    finish = sources / 'finish'
    script.write_text("if [ -f '%s' ]; then /system/bin/sh -c 'printf rerun'; exit $?; fi\n"
                      "trap '' TERM\n/system/bin/sh -c '/system/bin/sleep 60; :'\n:\n" % finish.as_posix(),
                      encoding='utf-8', newline='\n')
    app = h.new_project('console_app', 'c')
    app_ready = sources / 'app.ready'
    short_run = 'FILE* done = fopen("%s", "r"); if (done) { fclose(done); return 0; }\n  ' % finish.as_posix()
    (app / 'src' / 'main' / 'main.c').write_text(APPS['c'] % (short_run, app_ready.as_posix()), encoding='utf-8')
    code, data = h.cli_run('build-console-app', 'build', '--project', app)
    assert code == 0, data
    shell = ['shell', '--host-tools', str(h.tools), '--host-tools-sha256', h.tools_sha,
             '--script', str(script), '--directory', str(sources), '--timeout', '90']
    before = state(app)
    jobs = [('nested shell job', ready, [*shell, '--work-root', str(h.work / 'console job')], True),
            ('C application', app_ready, ['run', '--project', str(app)], False)]
    for index, (label, marker, args, shell_tree) in enumerate(jobs):
        marker.unlink(missing_ok=True)
        trigger = sources / ('observed-%d' % index)
        config = {'argv': [str(h.cli), '--json', *args], 'env': h.env, 'cwd': str(h.work), 'out': str(h.out / ('console-%d.out' % index)), 'ready': str(trigger),
                  'err': str(h.out / ('console-%d.err' % index)), 'result': str(h.out / ('console-%d.json' % index))}
        path = sources / ('config-%d.json' % index)
        path.write_text(json.dumps(config), encoding='utf-8')
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        proc = subprocess.Popen([sys.executable, str(helper), str(path)], creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup)
        seen = []
        try:
            deadline = time.monotonic() + 160
            while proc.poll() is None and time.monotonic() < deadline:
                running = h.watch.snapshot()
                roots = {pid for pid, _, name in running if name.lower() == h.cli.name.lower()}
                children = {pid for pid, parent, _ in running if parent in roots}
                grandchildren = {pid for pid, parent, _ in running if parent in children}
                names = {name.lower().removesuffix('.exe') for _, _, name in running}
                if shell_tree and children and grandchildren and 'sleep' in names:
                    seen = running
                    trigger.touch()
                    break
                if not shell_tree and marker.exists() and 'console_app' in names:
                    seen = running
                    trigger.touch()
                    break
                time.sleep(0.05)
            proc.wait(timeout=max(1, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            pass
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)
        left = h.watch.running()
        result = json.loads(Path(config['result']).read_text(encoding='utf-8')) if Path(config['result']).is_file() else {}
        result.update({'during': seen, 'left': left})
        Path(config['result']).write_text(json.dumps(result, indent=2), encoding='utf-8')
        record('console Ctrl-C: ' + label, result.get('ready') and result.get('sent') and
               result.get('control_exit') == 0xC000013A and result.get('unrelated_alive') and
               result.get('exit') == 130 and seen and not left and
               not Path(config['out']).read_bytes() and state(app) == before, result)
        if left:
            h.watch.sweep()

    finish.touch()
    code, data = h.cli_run('console-shell-rerun', *shell, '--work-root', h.work / 'console job rerun')
    record('console Ctrl-C: shell reruns', code == 0 and data.get('ok') and data['data'].get('stdout') == 'rerun', data)
    code, data = h.cli_run('console-app-rerun', 'run', '--project', app)
    record('console Ctrl-C: application reruns with the same lock', code == 0 and data.get('ok') and state(app) == before, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('cli', 'sender', 'slowcc', 'host-tools', 'host-tools-sha256', 'zlib', 'sdk', 'home', 'llvm-bin', 'os-sdk', 'work', 'out'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--groups', nargs='+', choices=('shell', 'run', 'build', 'port', 'unsupported', 'console'),
                        default=['shell', 'run', 'build', 'port', 'unsupported', 'console'])
    parser.add_argument('--port-phases', nargs='+', choices=('configure', 'make'), default=['configure', 'make'])
    parser.add_argument('--repeat', type=int, default=1, help='rounds of the port group; stops after the first failing round')
    parser.add_argument('--zlib-version', help='require both runtime variants and warm reuse of this zlib version')
    a = parser.parse_args()
    if os.name != 'nt':
        parser.error('requires native Windows')
    h = Harness(a)
    try:
        if h.watch.running():
            raise SystemExit('processes of the owned directories are already running; use fresh directories')
        groups = {'shell': shell_cases, 'run': run_cases, 'build': build_cases, 'port': port_cases,
                  'unsupported': unsupported_signal_observations, 'console': console_cases}
        for name in a.groups:
            groups[name](h)
    finally:
        h.watch.sweep()
    summary = {'passed': bool(results) and all(r['ok'] for r in results), 'cases': results, 'observations': observations,
               'cli': str(h.cli), 'sender': str(h.sender), 'sdk': h.sdk, 'host_tools_manifest_sha256': h.tools_sha,
               'groups': a.groups, 'zlib_version': h.zlib_version}
    (h.out / 'results.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding='utf-8')
    print('%d/%d cases passed, %d observations' % (sum(r['ok'] for r in results), len(results), len(observations)))
    return 0 if summary['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
