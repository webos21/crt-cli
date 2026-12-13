"""Shared exact-package zlib replay for the production release and candidate workflows."""

import json
import os
import re
import subprocess
from pathlib import Path

from ci_bootstrap import host_key
from replay_lifecycle_common import sha256_file


TARGETS = {
    'linux-x64': {'os': 'linux', 'arch': 'x86_64'},
    'linux-arm64': {'os': 'linux', 'arch': 'aarch64'},
    'macos-arm64': {'os': 'macos', 'arch': 'aarch64'},
    'win-x64': {'os': 'windows', 'arch': 'x86_64'},
    'win-arm64': {'os': 'windows', 'arch': 'aarch64'},
}
ZLIB_FILES = {'linux': 'libz.so.1.4', 'macos': 'libz.1.4.dylib', 'windows': 'libz.so.1.4'}
ZLIB_IMPORTS = {'linux': 'libz.so.1', 'macos': '@rpath/libz.1.dylib', 'windows': 'libz.so.1.4'}

REJECTIONS = {
    'wrong-source': "the source archive is not the recipe's pinned source (SHA-256 mismatch)",
    'wrong-host-tools-pin': 'host-tools manifest SHA-256 mismatch',
    'tampered-verify': "the item's files differ from its manifest inventory",
    'tampered-reuse': "the item's files differ from its manifest inventory",
}
ROUNDTRIP_OUTPUT = b'candidate zlib 1.4 round trip'


ROUNDTRIP = """#include <stdio.h>
#include <string.h>
#include <zlib.h>
int main(void) {
    const unsigned char input[] = "crt-cli zlib candidate";
    unsigned char compressed[128], decoded[sizeof(input)];
    uLongf compressed_size = sizeof(compressed), decoded_size = sizeof(decoded);
    if (strcmp(zlibVersion(), "1.4") || compress(compressed, &compressed_size, input, sizeof(input)) != Z_OK
        || uncompress(decoded, &decoded_size, compressed, compressed_size) != Z_OK
        || decoded_size != sizeof(input) || memcmp(decoded, input, sizeof(input))) return 1;
    puts("candidate zlib 1.4 round trip");
    return 0;
}
"""



def store_inventory(store):
    entries = {}
    for path in sorted(store.rglob('*')):
        mtime = path.lstat().st_mtime_ns
        if path.is_symlink():
            value = ('link', os.readlink(path), mtime)
        elif path.is_file():
            value = ('file', sha256_file(path), mtime)
        else:
            value = ('directory',)
        entries[path.relative_to(store).as_posix()] = value
    return entries


def replay(host, exe, executable_sha256, sdk, sdk_content, tools, inputs, env, directory, inspect_consumer):
    if host_key() != host or sha256_file(exe) != executable_sha256:
        raise ValueError('port replay requires the exact packaged executable and native host')
    target = TARGETS[host]
    report = directory / 'report'
    report.mkdir(parents=True)

    def invoke(label, *argv, cwd=directory, extra_env=None):
        done = subprocess.run(list(map(str, argv)), cwd=cwd, env={**env, **(extra_env or {})}, capture_output=True, timeout=900,
                              creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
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
            'zlib', '1.4', recipe, source_sha256, sdk_content, target,
            target, inputs['host_tools_manifest_sha256'],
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
        consumers[linkage] = inspect_consumer(invoke, sdk, item, image, host, linkage, directory)

    library = item / 'lib' / ZLIB_FILES[target['os']]
    manifest_sha256 = sha256_file(item / 'manifest.json')
    original = library.read_bytes()
    try:
        library.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        tampered = store_inventory(store)
        cli('tampered-verify', 'port', 'verify', key, '--project', builder)
        build('tampered-reuse')
        if store_inventory(store) != tampered:
            raise ValueError('refusing the altered item changed or republished the store')
    finally:
        library.write_bytes(original)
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
