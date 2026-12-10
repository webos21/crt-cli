#!/usr/bin/env python3
"""D3 native macOS replay; Python, Seatbelt and the oracle are test-host tools only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from ci_integration import replay_build_cache
from replay_macos_sandbox import MacSandbox, linker_helpers
from replay_port_linux import suite_outcome


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def oracle_input(path, pin):
    """An explicitly selected interpreter is authenticated before any work or launch."""
    if (path is None) != (pin is None):
        raise ValueError('oracle Python requires both its path and SHA-256')
    executable = Path(path) if path is not None else Path(sys.executable).resolve()
    if (not executable.is_absolute() or not executable.is_file() or not os.access(executable, os.X_OK) or
            (pin is not None and (re.fullmatch(r'[0-9a-f]{64}', pin) is None or digest(executable) != pin))):
        raise ValueError('oracle Python executable does not match its explicit SHA-256')
    return {'path': str(executable), 'sha256': digest(executable), 'scope': 'port-oracle-test only'}


def inventory(root):
    rows = []
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            rows.append([str(path.relative_to(root)), 'symlink', os.readlink(path)])
        elif path.is_file():
            rows.append([str(path.relative_to(root)), 'file', digest(path)])
    return rows


def source_inputs(root):
    paths = sorted([*root.joinpath('src').rglob('*'), *root.joinpath('include').rglob('*'), root / 'crt.json'])
    return [[path.relative_to(root).as_posix(), hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()]
            for path in paths if path.is_file()]


def deny_inputs(text, paths):
    for path in paths:
        text += '(deny file-read* file-write* (subpath ' + json.dumps(str(path), ensure_ascii=False) + '))\n'
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'sdk-root', 'contract', 'host-tools', 'archive', 'seed', 'output', 'work-parent',
                 'cc', 'cxx', 'linker', 'ar'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--contract-sha256', required=True)
    parser.add_argument('--host-tools-sha256', required=True)
    parser.add_argument('--hide', type=Path, action='append', default=[])
    parser.add_argument('--resume-from', type=Path, help='reuse a retained workspace with identical product and SDK inputs')
    parser.add_argument('--oracle-python', type=Path, help='explicit test-host interpreter for the packaged oracle only')
    parser.add_argument('--oracle-python-sha256', help='required with --oracle-python')
    suites = ('port-recipe-test', 'archive-test', 'sdk-store-test', 'port-build-test', 'port-store-test',
              'port-project-test', 'port-command-test', 'port-oracle-test', 'native-test')
    parser.add_argument('--cases', nargs='+', choices=suites, help='run only these suites; omitted means all nine')
    args = parser.parse_args()
    assert sys.platform == 'darwin'
    try:
        oracle_python = oracle_input(args.oracle_python, args.oracle_python_sha256)
    except ValueError as error:
        parser.error(str(error))
    oracle_prefix = Path(subprocess.check_output([oracle_python['path'], '-I', '-c', 'import sys; print(sys.prefix)'], text=True).strip())
    assert digest(args.contract) == args.contract_sha256
    assert digest(args.host_tools / 'manifest.json') == args.host_tools_sha256
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    args.work_parent.mkdir(parents=True, exist_ok=True)
    # SDKROOT/archiver strings in zlib's Makefile still require a single shell word. Jobs and projects exercise spaces.
    previous = json.loads(args.resume_from.read_bytes()) if args.resume_from else None
    work = Path(previous['work']) if previous else Path(tempfile.mkdtemp(prefix='d3-macos-', dir=args.work_parent.resolve()))
    assert work.parent == args.work_parent.resolve() and work.name.startswith('d3-macos-')
    assert not any(c.isspace() for c in str(work))
    sdk, bundle, contract = work / 'sdk', work / 'host-tools', work / 'provider.json'
    archive, seed, scratch = work / args.archive.name, work / 'seed-cli', work / 'scratch'
    project = scratch / 'cli source 한글'
    if previous:
        old_inputs = json.loads((args.resume_from.parent / 'inputs.json').read_bytes())
        product = lambda rows: [row for row in rows if row[0] == 'crt.json' or row[0].startswith(('include/', 'src/main/'))]
        assert product(inventory(args.source)) == product(old_inputs['cli_source']) == product(inventory(project))
        assert inventory(sdk) == old_inputs['sdk'] == inventory(args.sdk_root)
        assert inventory(bundle) == old_inputs['host_tools'] == inventory(args.host_tools)
        assert digest(contract) == args.contract_sha256 == previous['contract_sha256']
        assert digest(seed) == digest(args.seed) == old_inputs['seed_sha256']
        assert digest(archive) == digest(args.archive) == previous['archive_sha256']
        # Synchronize only test fixtures, never product files or their pinned SDK.
        shutil.copytree(args.source / 'src/test', project / 'src/test', dirs_exist_ok=True)
    else:
        shutil.copytree(args.sdk_root, sdk, symlinks=True)
        shutil.copytree(args.host_tools, bundle, symlinks=True)
        shutil.copy2(args.contract, contract); shutil.copy2(args.archive, archive); shutil.copy2(args.seed, seed)
        scratch.mkdir()
        project.mkdir()
        for name in ('src', 'include'): shutil.copytree(args.source / name, project / name)
        shutil.copy2(args.source / 'crt.json', project / 'crt.json')
    before = inventory(sdk)
    source_rows = source_inputs(project)
    tools = {name: getattr(args, name).absolute() for name in ('cc', 'cxx', 'linker', 'ar')}
    inputs = {'cli_source': inventory(project), 'sdk': before, 'host_tools': inventory(bundle),
              'contract_sha256': digest(contract), 'archive_sha256': digest(archive), 'seed_sha256': digest(seed),
              'source': source_rows, 'source_sha256': hashlib.sha256(json.dumps(source_rows, separators=(',', ':')).encode()).hexdigest(),
              'external_tools': {name: {'path': str(path), 'sha256': digest(path)} for name, path in tools.items()},
              'external_linker_helpers': {name: {'path': str(path), 'sha256': digest(path)}
                                          for name, path in linker_helpers(tools['linker']).items()},
              'driver_sha256': digest(Path(__file__)), 'oracle_python': oracle_python}
    (output / 'inputs.json').write_text(json.dumps(inputs, ensure_ascii=False, indent=2) + '\n')
    home = scratch / 'home'; home.mkdir(exist_ok=True)
    setuid_item = scratch / 'setuid-item'
    (setuid_item / 'lib').mkdir(parents=True, exist_ok=True)
    # The SDK's versioned dylib name follows its zlib release.
    [versioned] = [p.name for p in (sdk / 'lib').glob('libz.1.*.dylib') if not p.is_symlink()]
    setuid_file = setuid_item / 'lib' / versioned
    shutil.copy2(sdk / 'lib' / versioned, setuid_file)
    setuid_file.chmod(0o4755)
    for name, target in [('libz.1.dylib', versioned), ('libz.dylib', 'libz.1.dylib')]:
        alias = setuid_file.parent / name
        if not alias.is_symlink(): alias.symlink_to(target)
    assert setuid_file.stat().st_mode & 0o4000
    hidden = [args.source.resolve(), args.sdk_root.resolve(), args.host_tools.resolve(), *[p.resolve() for p in args.hide]]
    assert all(not work.is_relative_to(p) and not p.is_relative_to(work) for p in hidden)
    sandbox = MacSandbox(); sandbox.prepare(work, scratch, seed, tools, hidden)
    # These suites create native test executables below TMPDIR, unlike selection's data-only temp use. Keep them inside
    # the same bounded executable scratch subtree; do not grant execution from arbitrary /tmp or from the SDK.
    sandbox.temp.rmdir()
    sandbox.temp = scratch / 'tmp'; sandbox.temp.mkdir(exist_ok=True)
    sandbox.counter = max((int(p.stem.split('-')[-1]) for p in work.glob('policy-*.sb')), default=0)
    # The selected CRT roles and their canonical aliases are the only external build executables. Job copies and
    # resulting consumers are confined to scratch. ar/ranlib can resolve to Xcode's libtool and are pinned separately.
    host_manifest = json.loads((bundle / 'manifest.json').read_bytes())
    sandbox.allowed += [bundle / value for value in host_manifest['executable_files']]
    sandbox.allowed += [(tools['ar'].parent / 'ranlib').resolve()]
    results, commands, outcomes = [], [], {}

    def record(case, passed, detail=''):
        results.append({'case': case, 'passed': bool(passed), 'detail': str(detail)[:2000]})
        print(('PASS ' if passed else 'FAIL ') + case, flush=True)

    def run(label, argv, *, environment=None, oracle=False, hidden_extra=(), timeout=1800):
        base = sandbox.command([], home)
        policy = Path(base[2])
        if oracle:
            # The reference driver needs host Python/interpreters and SDK tools (including SDK make on macOS). Its result is a
            # differential oracle, not proof of the native executor's executable isolation.
            extra = [Path('/bin'), Path('/usr/bin'), Path(oracle_python['path']).resolve().parent,
                     sdk / 'tools', sdk / 'bin', sdk / 'system/bin']
            # A framework Python's bin/python launcher posix_spawns this executable, outside the launcher's bin/.
            framework_python = oracle_prefix / 'Resources/Python.app/Contents/MacOS/Python'
            if framework_python.is_file(): extra.append(framework_python.resolve().parent)
            text = policy.read_text()
            at = text.index('(deny process-exec')
            text = text[:at] + '(deny process-exec (require-not (require-any ' + ' '.join(
                '(subpath ' + json.dumps(str(p)) + ')' for p in [scratch, *extra]) + ' ' + ' '.join(
                '(literal ' + json.dumps(str(p)) + ')' for p in sandbox.allowed) + ')))\n'
            policy.write_text(text)
        if hidden_extra:
            policy.write_text(deny_inputs(policy.read_text(), hidden_extra))
        options = sandbox.process_options(home)
        options['env'].update(environment or {})
        command = base[:3] + list(map(str, argv))
        proc = subprocess.run(command, capture_output=True, text=True, timeout=timeout, **options)
        (output / (label + '.stdout')).write_text(proc.stdout)
        (output / (label + '.stderr')).write_text(proc.stderr)
        commands.append({'case': label, 'argv': command, 'exit': proc.returncode, 'oracle_host_tools_allowed': oracle})
        return proc

    completed = False
    cache = {}
    try:
        argv = [seed, '--json', 'configure', '--project', project, '--sdk-root', sdk, '--sdk-contract', contract,
                '--contract-sha256', args.contract_sha256]
        for name, path in tools.items():
            argv += ['--' + name, path]
        os_sdk = subprocess.check_output(['/usr/bin/xcrun', '--sdk', 'macosx', '--show-sdk-path'], text=True).strip()
        argv += ['--os-sdk', os_sdk]
        configured = run('configure', argv)
        record('configure against the copied public SDK', configured.returncode == 0, configured.stderr)
        assert configured.returncode == 0
        selection = json.loads(configured.stdout)['data']['selection']
        clean = (selection.get('allow_dirty_sdk') is False and
                 selection.get('sdk_content_sha256') == json.loads(contract.read_bytes())['sdk_content_sha256'])
        record('configuration selected the exact clean SDK without dirty opt-in', clean)
        assert clean
        built = run('build', [seed, '--json', 'build', '--project', project], timeout=3600)
        record('SDK-only CLI build' if previous else 'fresh SDK-only CLI build', built.returncode == 0, built.stderr)
        assert built.returncode == 0
        cli = project / 'out/native/crt-cli'
        sandbox.cli = cli
        builder = scratch / 'cache-builder'
        shutil.copy2(cli, builder)

        def build_cache(label, command):
            proc = run(label, command, timeout=3600)
            proc.check_returncode()
            return proc.stdout

        cache = replay_build_cache(build_cache, builder, project)
        record('the rebuilt CLI reuses every unchanged build command', True, cache)
        bare = work / 'bare-cli'; shutil.copy2(cli, bare)
        sandbox.allowed.append(bare)
        absent = (sdk, contract, project, bundle)
        for label, tail in [('version', ['--version']), ('doctor', ['doctor', '--bootstrap'])]:
            proc = run('bare-' + label, [bare, '--json', *tail], hidden_extra=absent)
            reply = json.loads(proc.stdout)
            record('SDK/source/provider/bundle-free ' + label, proc.returncode == 0 and reply.get('ok') is True, proc.stderr)
        proc = run('bare-visibility', [sandbox.probe, *[value for path in absent for value in ('read', str(path))]],
                   hidden_extra=absent)
        record('native probe cannot read the hidden copied inputs', proc.returncode == 0 and 'boundary probe: pass' in proc.stdout)
        imports = subprocess.check_output(['/usr/bin/otool', '-L', str(cli)], text=True)
        (output / 'cli-otool.txt').write_text(imports)
        dependencies = [line.strip().split(' (compatibility', 1)[0] for line in imports.splitlines()[1:] if line.strip()]
        record('CLI imports only the declared libSystem boundary', dependencies == ['/usr/lib/libSystem.B.dylib'], dependencies)
        env = {'CRT_CLI_TEST_PORT_PROJECT': str(project), 'CRT_CLI_TEST_PORT_HOST_TOOLS': str(bundle),
               'CRT_CLI_TEST_PORT_HOST_TOOLS_SHA256': args.host_tools_sha256,
               'CRT_CLI_TEST_PORT_ARCHIVE': str(archive), 'CRT_CLI_TEST_PORT_PYTHON': oracle_python['path'],
               'KEEP': '1', 'CRT_CLI_TEST_PORT_SETUID_ITEM': str(setuid_item)}
        for name in args.cases or suites:
            built_test = run('build-' + name, [cli, '--json', 'build', '--project', project, '--target', name], timeout=3600)
            record('build ' + name, built_test.returncode == 0, built_test.stderr)
            if built_test.returncode != 0:
                break
            test_argv = [project / 'out/native' / name]
            if name == 'native-test': test_argv += [cli, project]
            proc = run(name, test_argv, environment=env,
                       oracle=name == 'port-oracle-test', timeout=3600)
            outcome = suite_outcome(name, proc.returncode, proc.stdout, proc.stderr)
            record(name, outcome['passed'],
                   proc.stdout[-2000:] + proc.stderr[-1000:])
            outcomes[name] = outcome
            if not outcome['passed']:
                break
        else:
            completed = True
        if completed:
            tail = ['port', 'build', 'zlib', '--project', project, '--archive', archive,
                    '--host-tools', bundle, '--host-tools-sha256', args.host_tools_sha256]
            cold = run('port-cold', [cli, '--json', *tail])
            reused = run('port-reuse', [cli, '--json', *tail])
            a, b = json.loads(cold.stdout), json.loads(reused.stdout)
            record('actual port command publishes once and reuses the exact key', cold.returncode == reused.returncode == 0 and
                   a['data']['already_published'] is False and b['data']['already_published'] is True and
                   a['data']['build_key'] == b['data']['build_key'])
            verified = run('port-verify', [cli, '--json', 'port', 'verify', a['data']['build_key'], '--project', project])
            record('actual published port item verifies', verified.returncode == 0, verified.stderr)
        sandbox.verify(record)
        record('SDK inventory unchanged', inventory(sdk) == before)
        record('original public SDK inventory unchanged', inventory(args.sdk_root) == before)
        record('host-tools payload unchanged', inventory(bundle) == inputs['host_tools'])
        record('original host-tools payload unchanged', inventory(args.host_tools) == inputs['host_tools'])
        record('CLI product/test source matches the baseline', source_inputs(project) == source_rows == source_inputs(args.source))
    except Exception as error:
        record('replay completed without a harness exception', False, repr(error))
    finally:
        summary = {'passed': completed and all(r['passed'] for r in results), 'cases': results, 'work': str(work), 'cache': cache,
                   'suites': args.cases or list(suites),
                   'suite_results': outcomes, 'source_sha256': inputs['source_sha256'], 'allow_dirty_sdk': False,
                   'contract_sha256': digest(contract), 'host_tools_sha256': args.host_tools_sha256,
                   'archive_sha256': digest(archive), 'sdk_content_sha256': json.loads(contract.read_bytes())['sdk_content_sha256'],
                   'isolation': sandbox.isolation, 'oracle_python': oracle_python,
                   'oracle_exception': 'host Python, shell, make and coreutils permitted only in differential test'}
        if previous:
            summary['resumed_from'] = {'result_sha256': digest(args.resume_from), 'path': str(args.resume_from.resolve()),
                                      'product_inputs_verified_unchanged': True}
        cli = project / 'out/native/crt-cli'
        if cli.is_file(): summary['cli_sha256'] = digest(cli)
        (output / 'result.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
        (output / 'commands.json').write_text(json.dumps(commands, ensure_ascii=False, indent=2) + '\n')
    print(f"{sum(r['passed'] for r in results)}/{len(results)} replay gates passed", flush=True)
    return 0 if summary['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
