#!/usr/bin/env python3
"""Build and consume zlib with a verified Linux or macOS release archive."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from ci_bootstrap import host_key, macos_tool_paths, write_sdk_source, write_system_roots
from ci_release import names, production_sdk_publisher, require_artifact_match, require_commit
from package_cli_archive import verify
from replay_lifecycle_common import ROOT, child_env, llvm_tools, pins, prepare_port_inputs, sha256_file, spki_sha256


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


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def extract(args, work, sdk):
    release = args.release_dir.resolve(strict=True)
    n = names(args.host, None, args.serial, production=True)
    archive, sums = release / n['archive'], release / n['sums']
    archive_hash = require_artifact_match(archive, sums.read_text(encoding='ascii'), archive.name)
    pack, native = load(release / 'release.json'), load(args.verify_receipt)
    if (pack['commit'], pack['host'], pack['names'], pack['archive_bytes'], pack['archive_sha256']) != (
            require_commit(args.commit), args.host, n, archive.stat().st_size, archive_hash):
        raise ValueError('packaged archive differs from the requested production candidate')
    if (native['host'], native['tag'], native['archive_sha256'], native['sums_sha256']) != (
            args.host, n['tag'], archive_hash, sha256_file(sums)):
        raise ValueError('native verification receipt differs from the packaged archive')
    if (pack['sdk']['content_sha256'] != sdk['content_sha256'] or native['sdk']['content_sha256'] != sdk['content_sha256']
            or pack['sdk']['publisher_authentication'] != 'signature_verified'
            or native['sdk_acquisition']['publisher_authentication'] != 'signature_verified'):
        raise ValueError('the candidate was not built and verified with the selected SDK')
    info = verify(archive, work / 'extracted')
    exe = Path(info['root']) / info['executable']
    if sha256_file(exe) != pack['executable_sha256'] or info['manifest_sha256'] != native['manifest_sha256']:
        raise ValueError('extracted executable or inventory differs from the release receipts')
    return exe, archive_hash


def run(args):
    if host_key() != args.host:
        raise ValueError('the candidate must run on its native host')
    work = args.work.resolve()
    work.mkdir(parents=True)
    ci, host_tools, zlib, key, spki = pins(args.host)
    if not host_tools or zlib['name'] != 'zlib-1.4.tar.gz' or spki_sha256(key) != spki:
        raise ValueError('the replay requires signed Host Tools and the pinned zlib 1.4 source')
    publisher = production_sdk_publisher(args.host, ci, load(ROOT / '.github/ci/pins.json')['publisher'])
    sdk = ci['sdk']
    exe, archive = extract(args, work, sdk)
    home = work / 'home'
    home.mkdir()
    env = child_env(home)
    kwargs = {'cwd': work, 'env': env, 'timeout': 600}

    def call(label, *argv, expect=0):
        with (work / (label + '.out')).open('xb') as out, (work / (label + '.err')).open('xb') as err:
            proc = subprocess.run([str(exe), *map(str, argv)], stdout=out, stderr=err, **kwargs)
        if proc.returncode != expect:
            tail = (work / (label + '.err')).read_text(encoding='utf-8', errors='replace')[-600:]
            raise ValueError(f'{label}: expected exit {expect}, got {proc.returncode}\n{tail}')
        return (work / (label + '.out')).read_bytes()

    def cli(label, *argv):
        result = json.loads(call(label, '--json', *argv))
        if result['ok'] is not True:
            raise ValueError(f'{label}: CLI did not report success')
        return result['data']

    if call('version', '--version').strip() != b'crt-cli 0.6.0':
        raise ValueError('unexpected candidate version')
    source = write_sdk_source(work / 'sdk-source.json', write_system_roots(work / 'roots.pem'), sdk, publisher=publisher)
    acquired = cli('sdk-acquire', 'sdk', 'acquire', '--source', source)
    if (acquired['identity']['content_sha256'] != sdk['content_sha256']
            or acquired['acquisition']['publisher_authentication'] != 'signature_verified'):
        raise ValueError('the candidate did not acquire the exact signed SDK')
    tools = (macos_tool_paths() if args.host == 'macos-arm64'
             else {'--' + flag: path for flag, path in llvm_tools(args.llvm_bin).items()})
    flags = [part for flag, path in tools.items() for part in (flag, path)]
    inputs = prepare_port_inputs(host_tools, zlib, key, work / 'inputs')
    builder = work / 'builder'
    cli('new-builder', 'new', builder, '--language', 'c')
    cli('bind-builder', 'build', '--project', builder, '--sdk', sdk['content_sha256'], *flags)
    port = ('port', 'build', 'zlib', '--project', builder, '--archive', inputs['zlib'],
            '--host-tools', inputs['host_tools'], '--host-tools-sha256', inputs['host_tools_manifest_sha256'])
    if cli('initial-store', 'port', 'list')['items']:
        raise ValueError('expected an empty initial port store')
    cold = cli('build-zlib', *port)
    key_build = cold['build_key']
    if (cold['port'] != 'zlib' or cold['version'] != '1.4' or cold['already_published'] is not False
            or not re.fullmatch(r'[0-9a-f]{64}', key_build)
            or {test['name'] for test in cold['tests']} != {'roundtrip-static', 'roundtrip-shared'}
            or not all(test['passed'] is True and test['actual'].endswith('version=1.4') for test in cold['tests'])):
        raise ValueError('cold zlib build did not prove both expected variants')
    if cli('verify-zlib', 'port', 'verify', key_build, '--project', builder)['build_key'] != key_build:
        raise ValueError('port verify returned another item')
    warm = cli('reuse-zlib', *port)
    if warm['already_published'] is not True or warm['build_key'] != key_build:
        raise ValueError('warm zlib build did not reuse the verified item')

    consumers = {}
    for linkage in ('static', 'shared'):
        project = work / ('consumer-' + linkage)
        cli('new-' + linkage, 'new', project, '--language', 'c', '--runtime-linkage', linkage)
        manifest = project / 'crt.json'
        config = load(manifest)
        config['targets'][0]['ports'] = [cold['declaration']]
        manifest.write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
        (project / 'src/main/main.c').write_text(ROUNDTRIP, encoding='utf-8')
        built = cli('build-' + linkage, 'build', '--project', project, '--sdk', sdk['content_sha256'], *flags)
        resolved, = built['ports']
        if resolved['provider'] != 'port' or resolved['build_key'] != key_build:
            raise ValueError(f'{linkage}: the link did not use the verified port')
        ran = call('run-' + linkage, 'run', '--project', project)
        if b'candidate zlib 1.4 round trip' not in ran + (work / ('run-' + linkage + '.err')).read_bytes():
            raise ValueError(f'{linkage}: the linked zlib consumer did not run')
        consumers[linkage] = {'executable_sha256': built['executable_sha256'], 'port': resolved}

    evidence = {'passed': True, 'host': args.host, 'commit': args.commit, 'archive_sha256': archive,
                'executable_sha256': sha256_file(exe), 'sdk_content_sha256': sdk['content_sha256'],
                'host_tools_manifest_sha256': inputs['host_tools_manifest_sha256'], 'zlib_source_sha256': zlib['sha256'],
                'zlib_version': cold['version'], 'build_key': key_build, 'warm_reuse': True,
                'tests': cold['tests'], 'consumers': consumers}
    detail = json.dumps(evidence, indent=2)
    (work / 'result.json').write_text(detail + '\n', encoding='utf-8')
    print(detail)
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', choices=('linux-x64', 'linux-arm64', 'macos-arm64'), required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--serial', type=int, default=1)
    parser.add_argument('--release-dir', type=Path, required=True)
    parser.add_argument('--verify-receipt', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--llvm-bin', type=Path, default=Path('/usr/lib/llvm-21/bin'))
    sys.exit(run(parser.parse_args()))
