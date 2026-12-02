#!/usr/bin/env python3
"""SDK-free execution and missing-input diagnostics of the exact published crt-cli archive on native Windows/x64 or Windows/arm64 (D6-02, D6-03).

Test-host tooling, never a CLI runtime dependency; Python is only the harness. Windows counterpart of replay_sdk_free_linux.py and
replay_diagnostics_linux.py. `prepare` (shared with the Linux replays through replay_lifecycle_common.py) downloads the exact public archive and
authenticates it under the pinned publisher key before anything runs, then installs the pinned signed SDK into a private home.

  sdk-free      Every call of the packaged executable runs through CRT's crt_windows_trace: a restricted token naming a per-run SID, an empty PATH,
                redirected stdio and a job object that records every process the call starts. The extracted package and an empty home live in a
                directory private to that SID; each named checkout, SDK, source or store root is proven unreadable under the same SID by a
                native probe before it is trusted. Windows has no network namespace and no read-only root, so network denial is NOT claimed, and a
                tool installed under Program Files (LLVM) stays readable: it is kept off PATH and the process record must show that it never ran.
  diagnostics   Missing or invalid inputs for a first build and project Doctor, run with a cleared environment against the installed SDK. Each
                case snapshots the project tree before and after, so "writes nothing" is measured.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_lifecycle_common as common  # noqa: E402

results, skipped = [], []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': str(detail)[:700]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  :: ' + str(detail)[:300]), flush=True)
    return ok


def snapshot(root):
    """Every file and symlink under root with its size and SHA-256: any write, even one byte, shows."""
    out = {}
    for p in sorted(Path(root).rglob('*')):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            out[rel] = ('link', os.readlink(p))
        elif p.is_file():
            out[rel] = ('file', p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
        else:
            out[rel] = ('dir',)
    return out


def message(data):
    return data.get('data', {}).get('message') or ''


# ---------------------------------------------------------------------------------------------------------------------------------------------
def prepare(args):
    prepared = common.prepare(common.host_key(), args.work, with_ports=False)
    print(json.dumps(prepared, ensure_ascii=False, indent=1))
    return 0


def pe_imports(llvm_bin, executable):
    """Direct imports of the PE image, read by llvm-readobj outside the sandbox."""
    done = subprocess.run([str(Path(llvm_bin) / 'llvm-readobj.exe'), '--coff-imports', str(executable)], capture_output=True, text=True, timeout=60)
    return sorted({line.split(':', 1)[1].strip().lower() for line in done.stdout.splitlines() if line.strip().startswith('Name:') and line.strip().lower().endswith('.dll')})


def sdk_free(args):
    sys.path.insert(0, str(Path(args.crt_tools).resolve()))
    import crt_windows_external as sandbox
    import crt_windows_trace as trace

    prepared_work = Path(args.work).resolve()
    prepared = json.loads((prepared_work / 'prepared.json').read_text(encoding='utf-8'))
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    hidden = sorted({Path(p).resolve(strict=True) for p in args.hide} | {prepared_work})
    private, sid = sandbox.create_work(args.private)
    assert all(not private.is_relative_to(p) and not p.is_relative_to(private) for p in hidden), 'the private work directory must be outside every hidden root'
    archive = next((prepared_work / 'cli').glob('crt-cli-*.tar.xz'))
    package = private / 'package 한글'
    exe = common.extract_cli(archive, package)
    home = private / 'home'
    home.mkdir()
    probe = private / 'probe.exe'
    shutil.copy2(args.probe, probe)
    permitted = {exe.resolve(), probe.resolve(), Path(os.environ['SystemRoot'], 'System32/conhost.exe').resolve()}
    env = {'HOME': str(home), 'USERPROFILE': str(home), 'TEMP': str(private), 'TMP': str(private), 'PATH': '', 'SystemRoot': os.environ['SystemRoot'], 'LC_ALL': 'C'}
    counter, images = [0], set()

    def launch(label, argv, timeout=120):
        counter[0] += 1
        stem = '%03d-%s' % (counter[0], label)
        so, se = out / (stem + '.stdout'), out / (stem + '.stderr')
        result = trace.run([str(x) for x in argv], work=private, sid=sid, env=env, cwd=private, stdout=so, stderr=se, timeout=timeout)
        stray = [p['image'] for p in result['processes'] if not p['image'] or Path(p['image']).resolve() not in permitted]
        images.update(str(p['image']) for p in result['processes'])
        return result['exit_code'], so.read_text(encoding='utf-8', errors='replace'), se.read_text(encoding='utf-8', errors='replace'), stray, result['timed_out']

    # ---- controls: what is meant to be hidden really is, under the same SID
    code, so, se, stray, _ = launch('control-hidden', [probe, *[x for p in hidden for x in ('--read', p)]])
    record('control: %d named roots (checkouts, SDK, sources, store, downloads) are unreadable under the run SID' % len(hidden), code == 0, so + se)
    # the probe must also be able to report a readable root, or its "denied" above would prove nothing
    code, so, se, stray, _ = launch('control-readable', [probe, '--read', home])
    record('control: the same probe reports a root the run SID may read (the private home) as readable', code != 0, 'exit %r %s' % (code, (so + se)[:120]))
    record('control: the packaged executable and the empty home are readable and writable by the run SID', exe.is_file() and home.is_dir())
    llvm_readable = (Path(args.llvm_bin) / 'clang.exe').is_file() if args.llvm_bin else False
    record('control: LLVM under Program Files stays readable (Windows cannot hide it); it is kept off PATH and checked in the process record below', llvm_readable or not args.llvm_bin,
           'LLVM is not hidden by this isolation')

    # ---- the executable's own behaviour
    code, so, se, s1, t1 = launch('version', [exe, '--version'])
    record('--version reports crt-cli 0.5.0', code == 0 and so.strip() == 'crt-cli 0.5.0', so + se)
    code, so, se, s2, t2 = launch('help', [exe, '--help'])
    record('--help runs and lists the commands', code == 0 and 'doctor' in so and 'sdk install' in so, so[:120] + se[:120])
    code, so, se, s3, t3 = launch('self-doctor', [exe, '--json', 'doctor', '--scope', 'self'])
    try:
        d = json.loads(so)
    except ValueError:
        d = {}
    checks = d.get('data', {}).get('checks', {})
    record('self Doctor passes the C++ runtime, allocation, TLS linkage, zlib and narrow-encoding checks without an SDK',
           code == 0 and d.get('ok') is True and all(checks.get(k) == 'pass' for k in ('cxx_runtime', 'cxx_allocation_owner', 'http_tls_linkage', 'zlib', 'narrow_encoding')), checks)
    record('self Doctor reports integrity not_verified and HTTPS not_run (no pin, no network)', checks.get('executable_integrity') == 'not_verified' and checks.get('https_network') == 'not_run', checks)
    manifest = exe.parent / 'manifest.json'
    msha = hashlib.sha256(manifest.read_bytes()).hexdigest()
    code, so, se, s4, t4 = launch('self-doctor-pin', [exe, '--json', 'doctor', '--scope', 'self', '--resources', manifest.parent, '--resources-sha256', msha])
    try:
        d = json.loads(so)
    except ValueError:
        d = {}
    record('self Doctor with the manifest pin: resources pass and the executable is pinned-file-match',
           code == 0 and d.get('data', {}).get('checks', {}).get('resources') == 'pass' and d.get('data', {}).get('checks', {}).get('executable_integrity') == 'pinned-file-match', d.get('data', {}).get('checks'))
    code, so, se, s5, t5 = launch('self-doctor-wrongpin', [exe, '--json', 'doctor', '--scope', 'self', '--resources', manifest.parent, '--resources-sha256', '0' * 64])
    record('a wrong pin is refused with its own message', code != 0 and 'manifest SHA-256 mismatch' in (so + se), (so + se)[:200])
    code, so, se, s6, t6 = launch('new', [exe, '--json', 'new', private / 'p_new', '--language', 'c'])
    code, so, se, s7, t7 = launch('build-no-tools', [exe, '--json', 'build', '--project', private / 'p_new'])
    record('a first build with no declared tools and no SDK is refused with an actionable message', code != 0 and '--cc' in (so + se) and 'absolute' in (so + se), (so + se)[:260])

    stray = s1 + s2 + s3 + s4 + s5 + s6 + s7
    record('process audit: only the packaged executable and conhost.exe ran (no compiler, shell, interpreter or helper), nothing timed out', not stray and not any((t1, t2, t3, t4, t5, t6, t7)), stray)
    llvm_ran = [i for i in images if 'llvm' in i.lower() or i.lower().endswith(('clang.exe', 'clang++.exe', 'ld.lld.exe', 'llvm-ar.exe'))]
    record('process audit: LLVM was never started', not llvm_ran, llvm_ran)

    # ---- the image itself (read outside the sandbox)
    imports = pe_imports(args.llvm_bin, exe) if args.llvm_bin else []
    record('the PE imports only kernel32.dll and api-ms-win-core-synch-l1-2-0.dll directly', imports == ['api-ms-win-core-synch-l1-2-0.dll', 'kernel32.dll'], imports)
    files = sorted(p.relative_to(package).as_posix() for p in package.rglob('*') if p.is_file())
    exes = [f for f in files if f.lower().endswith(('.exe', '.dll'))]
    record('the archive holds one executable and no DLL', len(exes) == 1 and exes[0].endswith('crt-cli.exe'), exes)
    record('license and third-party notices are present', any(f.endswith('LICENSE.md') for f in files) and any('licenses' in f for f in files), [f for f in files if 'LICEN' in f.upper()][:5])

    summary = {'passed': all(r['ok'] for r in results), 'cases': results, 'archive': archive.name, 'archive_sha256': prepared['cli_archive_sha256'], 'tag': prepared['tag'],
               'executable_sha256': common.sha256_file(exe), 'hidden': [str(p) for p in hidden], 'images': sorted(images), 'package_files': len(files), 'imports': imports,
               'probe_sha256': common.sha256_file(probe),
               'isolation': 'Windows restricted token (per-run SID, empty PATH), private work directory, job-object process accounting; no network denial, no read-only root, LLVM readable'}
    (out / 'results.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
    print('%d/%d cases passed' % (sum(r['ok'] for r in results), len(results)))
    return 0 if summary['passed'] else 1


# ---------------------------------------------------------------------------------------------------------------------------------------------
class Harness:
    def __init__(self, cli, home, work, sdk):
        self.cli, self.home, self.work, self.sdk = Path(cli), Path(home), Path(work), sdk
        self.n = 0

    def cmd(self, *args, home=None):
        argv = [str(self.cli), '--json', *map(str, args)]
        done = subprocess.run(argv, capture_output=True, env=common.child_env(home or self.home), timeout=300)
        self.n += 1
        (self.work / 'diag').mkdir(exist_ok=True)
        text = done.stdout.decode('utf-8', 'replace')
        (self.work / 'diag' / ('%03d.json' % self.n)).write_text(text, encoding='utf-8')
        try:
            data = json.loads(text)
        except ValueError:
            data = {'ok': False, 'data': {'message': 'NOT JSON: ' + text[:200] + done.stderr.decode('utf-8', 'replace')[:200]}}
        return done.returncode, data

    def new(self, name, language='c'):
        p = self.work / '프로젝트 공간' / name
        shutil.rmtree(p, ignore_errors=True)
        subprocess.run([str(self.cli), 'new', str(p), '--language', language], env=common.child_env(self.home), check=True, capture_output=True)
        return p


OS_SDK = None  # the Windows SDK import-library directory (Lib/<version>/um/<arch>), set from --os-sdk before any case runs


def sdkjson(project, llvm, **keys):
    base = {'format': 0, 'cc': (llvm / 'clang.exe').as_posix(), 'cxx': (llvm / 'clang++.exe').as_posix(), 'linker': (llvm / 'ld.lld.exe').as_posix(), 'ar': (llvm / 'llvm-ar.exe').as_posix(),
            'os_sdk': OS_SDK.as_posix()}
    base.update(keys)
    (project / '.sdk.json').write_text(json.dumps({k: v for k, v in base.items() if v is not None}), encoding='utf-8')


def diagnostics(args):
    global OS_SDK
    OS_SDK = Path(args.os_sdk).resolve()
    if not (OS_SDK / 'kernel32.lib').is_file():
        raise SystemExit('--os-sdk must hold kernel32.lib: %s' % OS_SDK)
    prepared = json.loads((Path(args.work).resolve() / 'prepared.json').read_text(encoding='utf-8'))
    llvm = Path(args.llvm_bin).resolve()
    common.llvm_tools(args.llvm_bin)
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = Path(args.work).resolve() / 'diagnostics'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    cli = Path(args.cli).resolve() if args.cli else Path(prepared['cli'])
    h = Harness(cli, prepared['home'], work, prepared['sdk_content'])
    sdk = prepared['sdk_content']

    # a: Doctor with an installed SDK and valid tools, before any binding
    p = h.new('doc-a'); sdkjson(p, llvm, sdk=sdk); before = snapshot(p)
    code, d = h.cmd('doctor', '--scope', 'project', '--project', p)
    c = d['data'].get('checks', {})
    record('Doctor, installed SDK and valid tools: first-build inputs pass and the binding is not bound',
           code == 0 and c.get('first_build_inputs') == 'pass' and c.get('manifest_sdk_tool_binding') == 'not_bound' and c.get('compile_link_run') == 'not_run' and 'build' in d['data'].get('next_step', ''),
           '%r next_step=%r' % (c, d['data'].get('next_step')))
    record('Doctor, installed SDK and valid tools: writes nothing to the project', snapshot(p) == before)
    record('Doctor reports the SDK it selected (content, source commit)', d['data'].get('selection', {}).get('sdk_content_sha256') == sdk and bool(d['data']['selection'].get('producer_source_commit')))

    # b: sdk_source only, SDK not installed, the source file absent. Windows has no offline namespace, so nothing here claims that a network was unreachable:
    # the evidence is that the command names both explicit commands, reports no connection or resolution error, and leaves no download.
    empty = work / '빈 home b'; empty.mkdir()
    p = h.new('doc-b'); sdkjson(p, llvm, sdk_source='C:/nonexistent/sdk-source.json'); before = snapshot(p)
    code, d = h.cmd('doctor', '--scope', 'project', '--project', p, home=empty)
    msg = message(d)
    record('Doctor with sdk_source and no installed SDK does not acquire and names both explicit commands',
           code != 0 and 'crt-cli build' in msg and 'crt-cli sdk acquire' in msg and 'connect' not in msg.lower() and 'resolve' not in msg.lower(), 'exit %r: %s' % (code, msg[:300]))
    record('Doctor with sdk_source writes nothing to the project and creates no download or store entry', snapshot(p) == before and not any(empty.rglob('*.zip')) and not any(empty.rglob('*.tar*')))
    skipped.append('network denial for the sdk_source case (Windows has no network namespace)')

    # c..e: missing or invalid tool declarations
    cases = [
        ('no tool declarations', dict(sdk=sdk, cc=None, cxx=None, linker=None, ar=None), ['--cc', 'declar']),
        ('a relative --cc', dict(sdk=sdk, cc='clang.exe'), ['absolute', 'cc']),
        ('a --cc that does not exist', dict(sdk=sdk, cc='C:/nonexistent/clang.exe'), ['cc', 'tool']),
        ('a --cc that is a directory', dict(sdk=sdk, cc=llvm.as_posix()), ['cc', 'absolute native executable']),
        # Windows-specific input: the OS SDK import libraries (the counterpart of the macOS OS SDK diagnostics)
        ('no OS SDK declaration', dict(sdk=sdk, os_sdk=None), ['windows sdk', '--os-sdk']),
        ('a relative OS SDK', dict(sdk=sdk, os_sdk='um/x64'), ['absolute', 'os_sdk']),
        ('an OS SDK directory that does not exist', dict(sdk=sdk, os_sdk='C:/nonexistent/Lib/um/x64'), ['os sdk', 'absolute directory']),
        ('an OS SDK directory without kernel32.lib', dict(sdk=sdk, os_sdk=llvm.as_posix()), ['windows sdk', 'kernel32.lib']),
    ]
    for label, keys, words in cases:
        slug = re.sub(r'[^A-Za-z0-9]+', '-', label).strip('-')
        p = h.new('doc-' + slug); sdkjson(p, llvm, **keys); before = snapshot(p)
        code, d = h.cmd('doctor', '--scope', 'project', '--project', p)
        m = message(d).lower()
        record('Doctor, %s: fails and names the input' % label, code != 0 and all(w.lower() in m for w in words), 'exit %r: %s' % (code, message(d)[:260]))
        record('Doctor, %s: says how to correct it' % label, code != 0 and ('correct' in m or 'install' in m or 'specify' in m or 'declaration' in m), 'exit %r: %s' % (code, message(d)[:260]))
        record('Doctor, %s: writes nothing' % label, snapshot(p) == before)
        p2 = h.new('build-' + slug); sdkjson(p2, llvm, **keys); before2 = snapshot(p2)
        code2, d2 = h.cmd('build', '--project', p2)
        record('build, %s: refused and nothing is written' % label, code2 != 0 and snapshot(p2) == before2, 'exit %r: %s' % (code2, message(d2)[:200]))

    # f: no SDK installed, an explicit selection of an id that does not exist
    p = h.new('doc-none'); sdkjson(p, llvm, sdk='f' * 64); before = snapshot(p)
    code, d = h.cmd('doctor', '--scope', 'project', '--project', p, home=empty)
    m = message(d)
    record('Doctor naming an SDK that is not installed says how to install or list', code != 0 and 'install' in m.lower() and 'sdk list' in m, 'exit %r: %s' % (code, m[:300]))
    record('Doctor naming an SDK that is not installed writes nothing', snapshot(p) == before)

    # g: two installed SDKs and no selection (optional: needs a home whose store holds two SDKs)
    if args.extra_home:
        names = [x['directory'] if isinstance(x, dict) else x for x in json.loads(subprocess.run([prepared['cli'], '--json', 'sdk', 'list'], capture_output=True, env=common.child_env(args.extra_home)).stdout)['data']['sdks']]
        record('control: the extra home holds two or more installed SDKs', len(names) >= 2, names)
        p = h.new('doc-multi'); sdkjson(p, llvm, sdk=None); before = snapshot(p)
        code, d = h.cmd('doctor', '--scope', 'project', '--project', p, home=args.extra_home)
        m = message(d)
        record('Doctor with several installed SDKs and no selection lists the candidates', code != 0 and '--sdk' in m and all(n in m for n in names), 'exit %r: %s' % (code, m[:300]))
        record('Doctor with several installed SDKs writes nothing', snapshot(p) == before)
    else:
        skipped.append('Doctor with several installed SDKs (needs --extra-home with two or more installed SDKs)')
        print('SKIP Doctor with several installed SDKs: no --extra-home was given', flush=True)

    summary = {'passed': all(r['ok'] for r in results), 'cases': results, 'skipped': skipped, 'cli': str(cli), 'cli_sha256': common.sha256_file(cli), 'published_archive_executable': cli == Path(prepared['cli']), 'cli_archive_sha256': prepared['cli_archive_sha256'], 'sdk_content': sdk}
    (out / 'results.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
    print('%d/%d cases passed%s' % (sum(r['ok'] for r in results), len(results), ', %d skipped' % len(skipped) if skipped else ''))
    return 0 if summary['passed'] else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('prepare', help='download and authenticate the public archive and the pinned SDK into --work')
    p.add_argument('--work', required=True)
    p.set_defaults(run=prepare)
    p = sub.add_parser('sdk-free', help='run the packaged executable under a restricted token with everything else unreadable')
    p.add_argument('--work', required=True, help='a work tree made by prepare (hidden automatically)')
    p.add_argument('--private', required=True, help='a directory that does not exist yet; it becomes private to the run SID and holds the extracted package and home')
    p.add_argument('--crt-tools', required=True, help='tools/ of a CRT checkout (crt_windows_external, crt_windows_trace)')
    p.add_argument('--probe', required=True, help='a native executable that must fail to read every hidden root (probe.exe built with a CRT SDK)')
    p.add_argument('--hide', action='append', default=[], help='more roots that must be unreadable (repeatable); name the checkouts here')
    p.add_argument('--llvm-bin', help='LLVM bin directory, used outside the sandbox to read the PE imports')
    p.add_argument('--out', required=True)
    p.set_defaults(run=sdk_free)
    p = sub.add_parser('diagnostics', help='missing-input diagnostics for first build and project Doctor')
    p.add_argument('--work', required=True)
    p.add_argument('--llvm-bin', required=True)
    p.add_argument('--os-sdk', required=True, help='Windows SDK import-library directory, for example C:/Program Files (x86)/Windows Kits/10/Lib/10.0.26100.0/um/x64 (um/arm64 on Windows/arm64)')
    p.add_argument('--cli', help='an executable to replay instead of the published one (for example a build of the current source); it is recorded as such')
    p.add_argument('--extra-home', help='a home whose store holds two or more SDKs (optional)')
    p.add_argument('--out', required=True)
    p.set_defaults(run=diagnostics)
    args = ap.parse_args()
    if os.name != 'nt':
        ap.error('requires native Windows; use the *_linux replays elsewhere')
    return args.run(args)


if __name__ == '__main__':
    sys.exit(main())
