"""Exercise the zlib port with a verified Windows CLI package on its native host."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from ci_bootstrap import host_key
from replay_lifecycle_common import sha256_file
from replay_port_candidate import ROUNDTRIP


ZLIB_DLL = 'libz.so.1.4'
WINDOWS_TARGETS = {'win-x64': 'x86_64', 'win-arm64': 'aarch64'}
PE_MACHINES = {'win-x64': 'IMAGE_FILE_MACHINE_AMD64 (0x8664)', 'win-arm64': 'IMAGE_FILE_MACHINE_ARM64 (0xAA64)'}
REJECTIONS = {
    'wrong-source': "the source archive is not the recipe's pinned source (SHA-256 mismatch)",
    'wrong-host-tools-pin': 'host-tools manifest SHA-256 mismatch',
    'tampered-verify': "the item's files differ from its manifest inventory",
    'tampered-reuse': "the item's files differ from its manifest inventory",
}
ROUNDTRIP_OUTPUT = b'candidate zlib 1.4 round trip'


def parse_pe(listing, host, *, dll):
    machine = re.search(r'^\s*Machine:\s*(.+)$', listing, re.M)
    if not machine or machine[1].strip() != PE_MACHINES[host]:
        raise ValueError(f'expected a native PE for {host}')
    is_dll = bool(re.search(r'^\s*IMAGE_FILE_DLL\s+\(0x2000\)', listing, re.M))
    if is_dll != dll or not re.search(r'^\s*IMAGE_FILE_EXECUTABLE_IMAGE\s+\(0x2\)', listing, re.M):
        raise ValueError('unexpected PE executable or IMAGE_FILE_DLL characteristic')
    # PE import names are not necessarily .dll. In particular zlib uses .so.1.4.
    return sorted({name.lower() for name in re.findall(r'^(?:Import|DelayImport) \{\s*\n\s*Name: (\S+)', listing, re.M)})


def store_inventory(store):
    return {path.relative_to(store).as_posix(): (sha256_file(path), path.stat().st_mtime_ns) if path.is_file() else None
            for path in sorted(store.rglob('*'))}


def run_consumer(invoke, sdk, item, image, host, linkage, work, reader):
    """Audit the executable and run with only its declared PE closure in a fresh directory."""
    bundle = work / f'run-{linkage}'
    bundle.mkdir()
    shutil.copy2(image, bundle / image.name)
    system = Path(os.environ['SystemRoot']) / 'System32'
    inspected = {}
    closure = {}

    def inspect(path, *, dll):
        label = f'{linkage}-pe-{len(inspected)}'
        listing = invoke(label, reader, '--file-headers', '--coff-imports', path).stdout.decode('utf-8', 'replace')
        inspected[path.name.lower()] = parse_pe(listing, host, dll=dll)
        return inspected[path.name.lower()]

    pending = inspect(image, dll=False)[:]
    imports = pending[:]
    if (ZLIB_DLL in imports) != (linkage == 'shared'):
        raise ValueError(f'{linkage}: unexpected zlib import in the consumer')
    for name in pending:
        if not re.fullmatch(r'[a-z0-9_][a-z0-9_.-]*', name):
            raise ValueError(f'{linkage}: invalid PE dependency name {name}')
        if name in closure or name.startswith(('api-ms-win-', 'ext-ms-win-')) or (system / name).is_file():
            continue
        if name == ZLIB_DLL and linkage == 'shared':
            dependency = item / 'lib' / name
        else:
            if linkage == 'static':
                raise ValueError(f'static consumer imports non-system dependency {name}')
            candidates = [sdk / directory / name for directory in ('bin', 'lib') if (sdk / directory / name).is_file()]
            if not candidates or len({sha256_file(path) for path in candidates}) != 1:
                raise ValueError(f'unresolved or ambiguous SDK runtime dependency {name}')
            dependency = candidates[0]
        shutil.copy2(dependency, bundle / name)
        closure[name] = sha256_file(bundle / name)
        pending.extend(inspect(dependency, dll=True))
    if linkage == 'shared' and ZLIB_DLL not in closure:
        raise ValueError('the shared closure did not select the published port DLL')
    ran = invoke(f'{linkage}-isolated-run', bundle / image.name, cwd=bundle)
    if ran.stdout.strip() != ROUNDTRIP_OUTPUT:
        raise ValueError(f'{linkage}: isolated consumer did not complete the zlib round trip')
    return {'executable_sha256': sha256_file(image), 'imports': imports, 'closure': closure,
            'images': inspected, 'roundtrip': True}


def replay(host, exe, executable_sha256, sdk, sdk_content, tools, inputs, env, directory):
    if host_key() != host or sha256_file(exe) != executable_sha256:
        raise ValueError('Windows port replay requires the exact packaged executable and native host')
    report = directory / 'report'
    report.mkdir(parents=True)

    def invoke(label, *argv, cwd=directory):
        done = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, capture_output=True, timeout=900,
                              creationflags=subprocess.CREATE_NO_WINDOW)
        (report / (label + '.out')).write_bytes(done.stdout)
        (report / (label + '.err')).write_bytes(done.stderr)
        if done.returncode != (1 if label in REJECTIONS else 0):
            diagnostic = (done.stdout + done.stderr)[-500:].decode('utf-8', 'replace')
            raise ValueError(f'{label}: unexpected exit {done.returncode}: {diagnostic}')
        return done

    def cli(label, *argv):
        reply = json.loads(invoke(label, exe, '--json', *argv).stdout)
        if reply.get('ok') is not (label not in REJECTIONS):
            raise ValueError(f'{label}: unexpected CLI result')
        if label in REJECTIONS and REJECTIONS[label] not in reply['data'].get('message', ''):
            raise ValueError(f'{label}: missing expected rejection: {reply["data"]}')
        return reply['data']

    flags = [part for flag, path in tools.items() for part in (flag, path)]
    builder = directory / 'builder'
    cli('builder-new', 'new', builder, '--language', 'c')
    cli('builder-bind', 'build', '--project', builder, '--sdk', sdk_content, *flags)
    store = Path(env['HOME']) / '.crt/ports/store'
    if cli('initial-list', 'port', 'list')['items'] or store_inventory(store):
        raise ValueError('the package port replay requires an empty store')

    def build(label, archive=inputs['zlib'], pin=inputs['host_tools_manifest_sha256']):
        return cli(label, 'port', 'build', 'zlib', '--project', builder, '--archive', archive,
                   '--host-tools', inputs['host_tools'], '--host-tools-sha256', pin, '--timeout', '300')

    wrong = directory / 'wrong-source.tar.gz'
    wrong.write_bytes(Path(inputs['zlib']).read_bytes() + b'x')
    build('wrong-source', archive=wrong)
    build('wrong-host-tools-pin', pin='0' * 64)
    if cli('rejected-list', 'port', 'list')['items'] or store_inventory(store):
        raise ValueError('a rejected input published into the empty store')

    cold = build('cold-build')
    key = cold['build_key']
    if not re.fullmatch(r'[0-9a-f]{64}', key) or cold['already_published'] is not False:
        raise ValueError('cold zlib build did not publish a new item')
    item = store / key
    if Path(cold['item']).resolve() != item.resolve():
        raise ValueError('cold zlib build reported an unexpected store path')
    manifest = json.loads((item / 'manifest.json').read_bytes())
    recorded = manifest['key_inputs']
    recipe = {'name': 'zlib', 'version': '1.4', 'sha256': sha256_file(sdk / 'porting/recipes/zlib.json')}
    source_sha256 = sha256_file(inputs['zlib'])
    if (cold['port'], cold['version'], recorded['recipe'], recorded['source']['sha256'],
            recorded['sdk']['content_sha256'], recorded['target'], recorded['host_tools']['host'],
            recorded['host_tools']['manifest_sha256'], recorded['toolchain']['cc']['sha256']) != (
            'zlib', '1.4', recipe, source_sha256, sdk_content, {'os': 'windows', 'arch': WINDOWS_TARGETS[host]},
            {'os': 'windows', 'arch': WINDOWS_TARGETS[host]}, inputs['host_tools_manifest_sha256'],
            sha256_file(tools['--cc'])):
        raise ValueError('the published port item does not record the expected build inputs')
    tests = cold['tests']
    if (len(tests) != 2 or {case['name'] for case in tests} != {'roundtrip-static', 'roundtrip-shared'}
            or not all(case['passed'] is True and case['actual'].endswith('version=1.4') for case in tests)):
        raise ValueError('the recipe did not pass both zlib 1.4 round trips')

    inventory = store_inventory(store)
    verified = cli('port-verify', 'port', 'verify', key, '--project', builder)
    warm = build('warm-build')
    if (verified['build_key'] != key or not verified['inventory_entries'] or warm['already_published'] is not True
            or warm['build_key'] != key or warm['inventory_entries'] != verified['inventory_entries']
            or store_inventory(store) != inventory):
        raise ValueError('the warm build did not verify and reuse the unchanged store item')

    consumers = {}
    for linkage in ('static', 'shared'):
        project = directory / ('consumer-' + linkage)
        cli('new-' + linkage, 'new', project, '--language', 'c', '--runtime-linkage', linkage)
        config = project / 'crt.json'
        document = json.loads(config.read_bytes())
        document['targets'][0]['ports'] = [{'name': 'zlib', 'provider': 'port', 'build_key': key}]
        config.write_text(json.dumps(document, indent=2) + '\n', encoding='utf-8')
        (project / 'src/main/main.c').write_text(ROUNDTRIP, encoding='utf-8')
        built = cli('build-' + linkage, 'build', '--project', project, '--sdk', sdk_content, *flags)
        resolved, = built['ports']
        image = Path(built['executable'])
        if (resolved['provider'] != 'port' or resolved['build_key'] != key or Path(resolved['path']).resolve() != item.resolve()
                or not image.resolve().is_relative_to(project) or sha256_file(image) != built['executable_sha256']):
            raise ValueError(f'{linkage}: consumer did not build with the verified port item')
        ran = cli('run-' + linkage, 'run', '--project', project)
        outcome, = ran['outcomes']
        if outcome['exit_code'] != 0 or outcome['timed_out'] or outcome['stdout_truncated']:
            raise ValueError(f'{linkage}: the CLI could not run the zlib consumer')
        reader = Path(tools['--cc']).with_name('llvm-readobj.exe')
        consumers[linkage] = run_consumer(invoke, sdk, item, image, host, linkage, directory, reader)

    dll = item / 'lib' / ZLIB_DLL
    manifest_sha256 = sha256_file(item / 'manifest.json')
    original = dll.read_bytes()
    try:
        dll.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        tampered = store_inventory(store)
        cli('tampered-verify', 'port', 'verify', key, '--project', builder)
        build('tampered-reuse')
        if store_inventory(store) != tampered:
            raise ValueError('refusing the altered item changed or republished the store')
    finally:
        dll.write_bytes(original)
    cli('restored-verify', 'port', 'verify', key, '--project', builder)
    if cli('final-list', 'port', 'list')['items'] != [key] or sha256_file(exe) != executable_sha256:
        raise ValueError('the final store or packaged executable differs from the verified identity')
    result = {'format': 1, 'host': host, 'executable_sha256': executable_sha256, 'sdk_content_sha256': sdk_content,
              'host_tools_manifest_sha256': inputs['host_tools_manifest_sha256'], 'recipe_sha256': recipe['sha256'],
              'zlib_version': '1.4', 'zlib_source_sha256': source_sha256, 'build_key': key,
              'compiler_sha256': recorded['toolchain']['cc']['sha256'],
              'item_manifest_sha256': manifest_sha256, 'tests': tests, 'inventory_entries': verified['inventory_entries'],
              'warm_reuse': True, 'unchanged_inventory': True, 'rejections': sorted(REJECTIONS), 'consumers': consumers}
    (report / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result
