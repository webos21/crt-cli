#!/usr/bin/env python3
"""Build and consume zlib with a verified Linux or macOS release archive."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from ci_bootstrap import host_key, macos_tool_paths, write_sdk_source, write_system_roots
from package_cli_archive import verify
from replay_port_candidate_common import ROUNDTRIP_OUTPUT, ZLIB_FILES, ZLIB_IMPORTS, replay
from replay_lifecycle_common import ROOT, child_env, llvm_tools, pins, prepare_port_inputs, sha256_file, spki_sha256


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def inspect_consumer(invoke, sdk, item, image, host, linkage, work):
    """Run the native image in an empty working directory and record the loader's selected files."""
    linux = host.startswith('linux-')
    system = 'linux' if linux else 'macos'
    import_name = ZLIB_IMPORTS[system]
    label = linkage + '-'
    directory = work / ('run-' + linkage)
    directory.mkdir()
    if linux:
        listing = invoke(label + 'elf', '/usr/bin/readelf', '-W', '-h', '-d', image).stdout.decode()
        machine = 'Advanced Micro Devices X86-64' if host == 'linux-x64' else 'AArch64'
        if not re.search(r'^\s*Machine:\s*' + re.escape(machine) + r'\s*$', listing, re.M):
            raise ValueError(f'{linkage}: expected a native {machine} ELF')
        imports = re.findall(r'\(NEEDED\).*?\[([^\]]+)\]', listing)
    else:
        arch = invoke(label + 'macho-arch', '/usr/bin/lipo', '-archs', image).stdout.strip()
        if arch != b'arm64':
            raise ValueError(f'{linkage}: expected a native arm64 Mach-O')
        listing = invoke(label + 'macho-imports', '/usr/bin/otool', '-L', image).stdout.decode()
        imports = re.findall(r'^\s+(.+?) \(compatibility version ', listing, re.M)
    if (import_name in imports) != (linkage == 'shared'):
        raise ValueError(f'{linkage}: unexpected zlib import {imports}')

    loaded = {}
    if linux:
        if imports:
            trace = invoke(label + 'loader', image, cwd=directory, extra_env={'LD_TRACE_LOADED_OBJECTS': '1'}).stdout.decode()
            loaded = dict(re.findall(r'^\s*(\S+) => (/.*?) \(0x[0-9a-f]+\)\s*$', trace, re.M))
            if any(name not in loaded for name in imports):
                raise ValueError(f'{linkage}: ELF loader did not resolve every import: {trace}')
        ran = invoke(label + 'native-run', image, cwd=directory)
    else:
        ran = invoke(label + 'native-run', image, cwd=directory, extra_env={'DYLD_PRINT_LIBRARIES': '1'})
        paths = re.findall(r'^dyld\[\d+\]:\s+(?:loaded:\s+)?(?:<[^>]+>\s+)?(/.*)$',
                           ran.stderr.decode(errors='replace'), re.M)
        loaded = {path: path for path in paths if Path(path).resolve() != image.resolve()}
    if ran.stdout.strip() != ROUNDTRIP_OUTPUT:
        raise ValueError(f'{linkage}: native consumer did not complete the zlib round trip')

    port_library = (item / 'lib' / ZLIB_FILES[system]).resolve(strict=True)
    sdk_runtime = [(sdk / directory).resolve() for directory in ('bin', 'lib')]
    closure = {}
    for name, filename in loaded.items():
        path = Path(filename).resolve()
        if path == port_library:
            closure[import_name] = sha256_file(path)
        elif any(path.is_relative_to(directory) for directory in sdk_runtime):
            closure[name] = sha256_file(path)
        elif linux or not filename.startswith(('/usr/lib/', '/System/Library/')):
            raise ValueError(f'{linkage}: loader selected a dependency outside the SDK or port: {filename}')
    if (import_name in closure) != (linkage == 'shared') or (linkage == 'static' and closure):
        raise ValueError(f'{linkage}: loader did not use the expected SDK/port closure: {loaded}')
    return {'executable_sha256': sha256_file(image), 'imports': imports, 'closure': closure,
            'loaded': loaded, 'roundtrip': True}


def extract(args, work, sdk):
    from ci_release import names, production_package_identity, require_artifact_match, require_commit

    release = args.release_dir.resolve(strict=True)
    n = names(args.host, None, args.serial, production=True)
    archive, sums = release / n['archive'], release / n['sums']
    archive_hash = require_artifact_match(archive, sums.read_text(encoding='ascii'), archive.name)
    pack, native = load(release / 'release.json'), load(args.verify_receipt)
    executable = production_package_identity(pack, host=args.host, commit=require_commit(args.commit), names=n,
                                             archive=archive, digest=archive_hash, sdk=sdk)
    if (native['host'], native['tag'], native['archive_sha256'], native['sums_sha256']) != (
            args.host, n['tag'], archive_hash, sha256_file(sums)):
        raise ValueError('native verification receipt differs from the packaged archive')
    if (native['sdk']['content_sha256'] != sdk['content_sha256']
            or native['sdk_acquisition']['publisher_authentication'] != 'signature_verified'):
        raise ValueError('the candidate was not built and verified with the selected SDK')
    info = verify(archive, work / 'extracted')
    exe = Path(info['root']) / info['executable']
    if sha256_file(exe) != executable or info['manifest_sha256'] != native['manifest_sha256']:
        raise ValueError('extracted executable or inventory differs from the release receipts')
    return exe, archive_hash


def run(args):
    from ci_release import locate_sdk, production_sdk_publisher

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
    inputs = prepare_port_inputs(host_tools, zlib, key, work / 'inputs')
    evidence = replay(args.host, exe, sha256_file(exe), locate_sdk(home / '.crt/sdks', acquired['identity']),
                      sdk['content_sha256'], tools, inputs, env, work / 'port', inspect_consumer)
    evidence.update(passed=True, commit=args.commit, archive_sha256=archive)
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
