#!/usr/bin/env python3
"""Missing-input diagnostics for the exact published crt-cli archive on Linux: first build and project Doctor.

Test-host tooling, never a CLI runtime dependency; run `replay_cancellation_linux.py prepare` first. Every case uses a cleared environment, an empty PATH and a private HOME. A diagnosis must name
the missing input or the corrective step and must write nothing: each case snapshots the project tree (every file, its size and its
content digest) before and after, so "writes nothing" is measured, not assumed. Network-free behaviour is proved by running the
command inside a network namespace with no interfaces (bwrap --unshare-net): a command that tried to reach a server would fail there.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_lifecycle_common as common

LLVM = None  # set from --llvm-bin before any case runs
BWRAP = None
results = []
skipped = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': str(detail)[:700]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  :: ' + str(detail)[:300]), flush=True)
    return ok


def snapshot(root):
    """Every regular file and symlink under root with its size and SHA-256: any write, even a changed timestamp-free byte, shows."""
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


class H:
    def __init__(self, cli, home, work, sdk):
        self.cli, self.home, self.work, self.sdk = Path(cli), Path(home), Path(work), sdk
        self.n = 0

    def cmd(self, *args, offline=False, home=None):
        env = {'HOME': str(home or self.home), 'PATH': '/nonexistent', 'LC_ALL': 'C'}
        argv = [str(self.cli), '--json', *map(str, args)]
        if offline:
            argv = [str(BWRAP), '--unshare-net', '--ro-bind', '/', '/', '--dev', '/dev', '--proc', '/proc', '--bind', str(self.work), str(self.work)] + argv
        done = subprocess.run(argv, capture_output=True, text=True, env=env if not offline else {**env}, timeout=300)
        self.n += 1
        (self.work / 'diag').mkdir(exist_ok=True)
        (self.work / 'diag' / ('%03d.json' % self.n)).write_text(done.stdout)
        try:
            data = json.loads(done.stdout)
        except ValueError:
            data = {'ok': False, 'data': {'message': 'NOT JSON: ' + done.stdout[:200] + done.stderr[:200]}}
        return done.returncode, data

    def new(self, name, language='c'):
        p = self.work / '프로젝트 공간' / name
        shutil.rmtree(p, ignore_errors=True)
        subprocess.run([str(self.cli), 'new', str(p), '--language', language], env={'HOME': str(self.home), 'PATH': '/nonexistent'}, check=True, capture_output=True)
        return p


def sdkjson(project, **keys):
    base = {'format': 0, 'cc': str(LLVM / 'clang'), 'cxx': str(LLVM / 'clang++'), 'linker': str(LLVM / 'ld.lld'), 'ar': str(LLVM / 'llvm-ar')}
    base.update(keys)
    base = {k: v for k, v in base.items() if v is not None}
    (project / '.sdk.json').write_text(json.dumps(base))


def namespace_blocks_network():
    """Control for the offline cases: inside the same bwrap --unshare-net, a direct connection must fail."""
    code = ('import socket\ns=socket.socket();s.settimeout(3)\n'
            'try:\n s.connect(("%s",%d)); print("connected")\nexcept OSError:\n print("blocked")\n' % common.NETWORK_CONTROL_ADDRESS)
    done = subprocess.run([str(BWRAP), '--unshare-net', '--ro-bind', '/', '/', '--dev', '/dev', '--proc', '/proc', sys.executable, '-c', code],
                          capture_output=True, text=True, env={'PATH': '/usr/bin:/bin'}, timeout=30)
    return done.stdout.strip() == 'blocked'


def message(data):
    return (data.get('data', {}).get('message') or '')


def installed_sdks(cli, home):
    """The directory names `sdk list` reports for a store; ok is required so a failing command cannot look like an empty store."""
    env = {'HOME': str(home), 'PATH': '/nonexistent', 'LC_ALL': 'C'}
    done = subprocess.run([str(cli), '--json', 'sdk', 'list'], capture_output=True, text=True, env=env, timeout=60)
    data = json.loads(done.stdout)
    if not data.get('ok') or done.returncode != 0:
        raise SystemExit('sdk list failed for %s' % home)
    return [x['directory'] if isinstance(x, dict) else x for x in data['data']['sdks']]


def main():
    global LLVM, BWRAP
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--work', required=True, help='a work tree made by replay_cancellation_linux.py prepare')
    ap.add_argument('--llvm-bin', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--bwrap', help='default: bwrap on PATH')
    ap.add_argument('--extra-home', help='a home whose store holds two or more SDKs (optional; without it the several-SDK cases are reported as skipped)')
    args = ap.parse_args()
    work = Path(args.work).resolve()
    prepared = json.loads((work / 'prepared.json').read_text(encoding='utf-8'))
    common.llvm_tools(args.llvm_bin)
    LLVM = Path(args.llvm_bin).resolve()
    BWRAP = common.find_tool('bwrap', args.bwrap)

    import types
    a = types.SimpleNamespace(cli=prepared['cli'], home=prepared['home'], sdk=prepared['sdk_content'], out=args.out, extra_home=args.extra_home, work=str(work))
    h = H(a.cli, a.home, a.work, a.sdk)
    Path(a.out).mkdir(parents=True, exist_ok=True)

    # a: Doctor with an installed SDK and valid tools, before any binding
    p = h.new('doc-a'); sdkjson(p, sdk=a.sdk); before = snapshot(p)
    code, d = h.cmd('doctor', '--scope', 'project', '--project', p)
    c = d['data'].get('checks', {})
    record('Doctor, installed SDK and valid tools: first-build inputs pass and the binding is not bound',
           code == 0 and c.get('first_build_inputs') == 'pass' and c.get('manifest_sdk_tool_binding') == 'not_bound' and c.get('compile_link_run') == 'not_run' and 'build' in d['data'].get('next_step', ''),
           '%r next_step=%r' % (c, d['data'].get('next_step')))
    record('Doctor, installed SDK and valid tools: writes nothing to the project', snapshot(p) == before)
    record('Doctor reports the SDK it selected (content, source commit) ', d['data'].get('selection', {}).get('sdk_content_sha256') == a.sdk and bool(d['data']['selection'].get('producer_source_commit')))

    # b: sdk_source only, SDK not installed, network namespace without interfaces
    empty = Path(a.work) / '빈 home b'; shutil.rmtree(empty, ignore_errors=True); empty.mkdir()
    p = h.new('doc-b'); sdkjson(p, sdk_source='/nonexistent/sdk-source.json'); before = snapshot(p)
    code, d = h.cmd('doctor', '--scope', 'project', '--project', p, offline=True, home=empty)
    msg = message(d)
    record('control: the offline namespace really blocks a direct connection', namespace_blocks_network())
    record('Doctor with sdk_source and no network does not acquire and names both explicit commands',
           code != 0 and 'crt-cli build' in msg and 'crt-cli sdk acquire' in msg and 'connect' not in msg.lower() and 'resolve' not in msg.lower()
           and 'No such file' not in msg,
           'exit %r ok=%r %s' % (code, d.get('ok'), msg[:300]))
    record('Doctor with sdk_source writes nothing to the project and no download directory', snapshot(p) == before and not any(Path(empty).rglob('*.tar*')))

    # c..e: missing or invalid tool declarations
    cases = [
        ('no tool declarations', dict(sdk=a.sdk, cc=None, cxx=None, linker=None, ar=None), ['--cc', 'declar']),
        ('a relative --cc', dict(sdk=a.sdk, cc='clang'), ['absolute', 'cc']),
        ('a --cc that does not exist', dict(sdk=a.sdk, cc='/nonexistent/clang'), ['cc', 'tool']),
        ('a --cc that is a directory', dict(sdk=a.sdk, cc=str(LLVM)), ['cc', 'absolute native executable']),
    ]
    for label, keys, words in cases:
        slug = label.replace(' ', '-').replace('--', '')
        p = h.new('doc-' + slug); sdkjson(p, **keys); before = snapshot(p)
        code, d = h.cmd('doctor', '--scope', 'project', '--project', p)
        m = message(d).lower()
        named = all(w.lower() in m for w in words)
        # Two separate facts: the message names the wrong input, and the message says how to correct it. A message may do the first
        # without the second; recording them apart keeps that visible instead of letting one loose condition hide it.
        record('Doctor, %s: fails and names the input' % label, code != 0 and named, 'exit %r: %s' % (code, message(d)[:260]))
        record('Doctor, %s: says how to correct it' % label, code != 0 and ('correct' in m or 'install' in m or 'specify' in m or 'declaration' in m), 'exit %r: %s' % (code, message(d)[:260]))
        record('Doctor, %s: writes nothing' % label, snapshot(p) == before)
        # the same input given to `build` must be refused the same way and leave the first-build state unchanged
        p2 = h.new('build-' + label.replace(' ', '-').replace('--', '')); sdkjson(p2, **keys); before2 = snapshot(p2)
        code2, d2 = h.cmd('build', '--project', p2)
        record('build, %s: refused and nothing is written' % label, code2 != 0 and snapshot(p2) == before2, 'exit %r: %s' % (code2, message(d2)[:200]))

    # d: two installed SDKs, no selection
    if a.extra_home:
        names = installed_sdks(a.cli, a.extra_home)
        record('control: the extra home holds two or more installed SDKs', len(names) >= 2, names)
        p = h.new('doc-multi'); sdkjson(p, sdk=None); before = snapshot(p)
        code, d = h.cmd('doctor', '--scope', 'project', '--project', p, home=a.extra_home)
        m = message(d)
        record('Doctor with several installed SDKs and no selection lists the candidates', code != 0 and '--sdk' in m and all(n in m for n in names), 'exit %r: %s' % (code, m[:300]))
        record('Doctor with several installed SDKs writes nothing', snapshot(p) == before)
    else:
        skipped.append('Doctor with several installed SDKs (needs --extra-home with two or more installed SDKs)')
        print('SKIP Doctor with several installed SDKs: no --extra-home was given', flush=True)

    # f: no SDK installed, an explicit selection of an id that does not exist
    p = h.new('doc-none'); sdkjson(p, sdk='f' * 64); before = snapshot(p)
    code, d = h.cmd('doctor', '--scope', 'project', '--project', p, home=empty)
    m = message(d)
    record('Doctor naming an SDK that is not installed says how to install or list', code != 0 and 'install' in m.lower() and 'sdk list' in m, 'exit %r: %s' % (code, m[:300]))
    record('Doctor naming an SDK that is not installed writes nothing', snapshot(p) == before)

    Path(a.out, 'results.json').write_text(json.dumps({'passed': all(r['ok'] for r in results), 'cases': results, 'skipped': skipped}, ensure_ascii=False, indent=1))
    print('%d/%d cases passed%s' % (sum(r['ok'] for r in results), len(results), ', %d skipped' % len(skipped) if skipped else ''))
    return 0 if all(r['ok'] for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
