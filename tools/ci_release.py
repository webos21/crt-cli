#!/usr/bin/env python3
"""Release CI driver for crt-cli; a build-host orchestrator, never a CLI runtime dependency.

  package  pinned published CLI + pinned public SDK -> build the commit -> bootstrap resources -> deterministic archive
  verify   extract the archive on a fresh runner, check inventory, run the packaged executable and a real SDK acquisition;
           production also replays zlib and the signed Full SDK's Dev/UI/Web applications with that executable
  stage    re-check the verified artifact digests and stage a GitHub draft; never make it public

CI success is not publication authority. A separate approval-gated workflow
verifies the offline signatures before making the staged draft public.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ci_bootstrap import (CiError, WINDOWS_IMPORT_ARCH, host_key, macos_tool_paths, windows_sdk_path,
                          write_sdk_source, write_system_roots)  # noqa: E402
import publisher_signature  # noqa: E402
import release_signing  # noqa: E402


class ReleaseError(Exception):
    pass


# host key -> (tag architecture, asset machine name, SHA256SUMS suffix); the tag carries the OS-architecture, the asset the machine name.
HOSTS = {
    'linux-x64': ('linux-x86_64', 'linux-x86_64', 'linux-x86_64'),
    'linux-arm64': ('linux-arm64', 'linux-aarch64', 'linux-aarch64'),
    'macos-arm64': ('macos-arm64', 'macos-aarch64', 'macos-aarch64'),
    'win-x64': ('windows-x86_64', 'windows-x86_64', 'windows-x86_64'),
    'win-arm64': ('windows-arm64', 'windows-aarch64', 'windows-aarch64'),
}
# Windows host key -> (PE machine as llvm-readobj prints it, its hex value, the label used in messages).
WINDOWS_MACHINES = {
    'win-x64': ('IMAGE_FILE_MACHINE_AMD64 (0x8664)', '0x8664', 'x64'),
    'win-arm64': ('IMAGE_FILE_MACHINE_ARM64 (0xAA64)', '0xAA64', 'ARM64'),
}
PREVIEW_VERSION = '0.1.0-dev'
FULL_SDK_PINS = ROOT / '.github/ci/full-sdk-pins.json'
FULL_APPS = {'dev': 'dev', 'ui': 'full', 'web': 'full'}
PRODUCTION_VERSION = '0.7.0'
WINDOWS_REPLAY_GROUPS = ['shell', 'run', 'build', 'port', 'unsupported', 'console']
WINDOWS_REPLAY_CASES = 42
HOST_NAMES = {'linux-x64': 'Linux x86_64', 'linux-arm64': 'Linux aarch64',
              'macos-arm64': 'macOS arm64', 'win-x64': 'Windows x86_64', 'win-arm64': 'Windows aarch64'}
DATE = re.compile(r'^20\d{6}$')
SHA40 = re.compile(r'^[0-9a-f]{40}$')


def host_label(host):
    os_name, arch = host.split('-')
    return '%s.%s' % ('windows' if os_name == 'win' else os_name, arch)


def names(host, date, serial, *, production=False):
    """Return the artifact names and version of a Preview or production release."""
    if host not in HOSTS:
        raise ReleaseError('unsupported release host: %s' % host)
    if type(serial) is not int or serial < 1:
        raise ReleaseError('serial must be a positive integer')
    tag_arch, machine, sums = HOSTS[host]
    if production:
        if date:
            raise ReleaseError('production releases do not take a Preview date')
        tag = 'v%s+%s' % (PRODUCTION_VERSION, host_label(host))
        if serial != 1:
            tag += '.%d' % serial
        return {
            'tag': tag, 'archive': 'crt-cli-%s-%s.tar.xz' % (PRODUCTION_VERSION, machine),
            'sums': 'SHA256SUMS-%s' % sums,
            'title': 'crt-cli %s (%s)' % (PRODUCTION_VERSION, HOST_NAMES[host]),
            'version': PRODUCTION_VERSION,
        }
    if not DATE.fullmatch(str(date)):
        raise ReleaseError('date must look like 20261111')
    base = '0.1.0-preview.%s' % date
    return {
        'tag': 'v%s.%s.%d' % (base, tag_arch, serial),
        'archive': 'crt-cli-%s-%s-preview.%s.%d.tar.xz' % (PREVIEW_VERSION, machine, date, serial),
        'sums': 'SHA256SUMS-%s' % sums,
        'title': 'crt-cli Preview %s (%s)' % (date, HOST_NAMES[host]),
        'version': PREVIEW_VERSION,
    }


def production_sdk_publisher(host, host_pins, publisher_pin):
    sdk = host_pins['sdk']
    version = sdk['version']
    if not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ReleaseError('%s requires a signed production SDK pin' % host)
    base = rf'https://github\.com/webos21/crt/releases/download/{re.escape(version)}(?:%2[Bb]|\+){re.escape(host_label(host))}(?:\.[1-9][0-9]*)?/'
    if not re.fullmatch(base, sdk['release_base']) or host_pins['bootstrap'].get('sdk_source_publisher') is not True:
        raise ReleaseError('%s requires a signed production SDK pin and a publisher-aware bootstrap' % host)
    publisher_signature.check_signature_pin('SDK archive', sdk.get('signature'))
    return publisher_signature.pinned_publisher(publisher_pin, ROOT)


def sums_line(archive_name, digest):
    if not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise ReleaseError('digest is not a lowercase SHA-256')
    return '%s  %s\n' % (digest, archive_name)


def parse_sums(text):
    entries = {}
    for line in text.splitlines():
        match = re.fullmatch(r'([0-9a-f]{64})  (\S+)', line)
        if not match:
            raise ReleaseError('malformed checksum line: %r' % line)
        if match.group(2) in entries:
            raise ReleaseError('duplicate checksum entry: %s' % match.group(2))
        entries[match.group(2)] = match.group(1)
    if not entries:
        raise ReleaseError('checksum file is empty')
    return entries


NOTE_TOKENS = ('{{ARCHIVE_SHA256}}', '{{ARCHIVE_BYTES}}', '{{COMMIT}}', '{{TAG}}')


def render_notes(template, *, digest, size, commit, tag):
    """Fill the reviewed template's explicit tokens; anything else in the text is left exactly as reviewed.

    The digest only exists after the archive is built, so the committed notes carry tokens instead of numbers. A template
    without the digest token cannot state what is being published and is refused, as is a stray unknown {{TOKEN}}.
    """
    if '{{ARCHIVE_SHA256}}' not in template:
        raise ReleaseError('the notes template must contain {{ARCHIVE_SHA256}}')
    values = {'{{ARCHIVE_SHA256}}': digest, '{{ARCHIVE_BYTES}}': format(size, ','), '{{COMMIT}}': commit[:7], '{{TAG}}': tag}
    text = template
    for token, value in values.items():
        text = text.replace(token, value)
    leftover = re.findall(r'\{\{[A-Z0-9_]+\}\}', text)
    if leftover:
        raise ReleaseError('unknown notes token(s): %s' % ', '.join(sorted(set(leftover))))
    return text


def require_commit(sha):
    if not SHA40.match(sha or ''):
        raise ReleaseError('a release is built from a full lowercase 40-character commit SHA, never a branch or tag')
    return sha


def require_artifact_match(archive_path, sums_text, archive_name):
    """The bytes about to be uploaded must equal the digest the verify job saw."""
    entries = parse_sums(sums_text)
    if set(entries) != {archive_name}:
        raise ReleaseError('checksum file must list exactly %s, found %s' % (archive_name, sorted(entries)))
    actual = hashlib.sha256(Path(archive_path).read_bytes()).hexdigest()
    if actual != entries[archive_name]:
        raise ReleaseError('archive digest %s differs from the verified digest %s' % (actual, entries[archive_name]))
    return actual


def locate_executable(artifact_dir, expected_sha256):
    """The artifact file whose bytes are the verified stage-2 executable; names are never guessed."""
    matches = [p for p in Path(artifact_dir).iterdir()
               if p.is_file() and not p.name.startswith('SHA256SUMS') and p.suffix != '.json'
               and hashlib.sha256(p.read_bytes()).hexdigest() == expected_sha256]
    if len(matches) != 1:
        raise ReleaseError('expected exactly one artifact with the verified executable digest, found %d' % len(matches))
    return matches[0]


def locate_sdk(store, sdk):
    """The installed SDK directory named by the summary's version and content identity."""
    directory = Path(store) / ('%s-%s' % (sdk['version'], sdk['content_sha256'][:12]))
    if not (directory / 'manifest.json').is_file() or not (directory / 'share/licenses').is_dir():
        raise ReleaseError('the installed SDK %s is not where the summary says' % directory.name)
    return directory


def log(message):
    print(message, file=sys.stderr, flush=True)


def run(label, argv, **kwargs):
    log('[%s] %s' % (label, ' '.join(map(str, argv))))
    done = subprocess.run([str(a) for a in argv], **kwargs)
    if done.returncode != 0:
        raise ReleaseError('%s failed with exit %d' % (label, done.returncode))
    return done


def require_native_host(requested):
    actual = host_key()
    if actual != requested:
        raise ReleaseError('release host %s requires a native runner, found %s' % (requested, actual))


def windows_image_identity(listing, allowed_imports, host='win-x64'):
    machine, machine_hex, label = WINDOWS_MACHINES[host]
    if not re.search(r'^\s*Machine: ' + re.escape(machine) + r'\s*$', listing, re.MULTILINE):
        raise ReleaseError('expected an %s PE executable' % label)
    imports = {name.lower() for name in re.findall(r'^\s*Name:\s*(\S+\.dll)\s*$', listing, re.I | re.MULTILINE)}
    if 'kernel32.dll' not in imports or imports - {name.lower() for name in allowed_imports}:
        raise ReleaseError('unexpected Windows PE imports: %s' % sorted(imports))
    return {'machine': machine_hex, 'imports': sorted(imports)}


def command_package(args):
    """Build the exact commit with the pinned published CLI and the pinned public SDK, then pack deterministically.

    The heavy lifting is tools/ci_bootstrap.py (bootstrap, SDK acquisition, stage 1 and stage 2); this adds the resource
    assembly and the archive, and refuses a tree that is not the requested commit.
    """
    require_native_host(args.host)
    commit = require_commit(args.commit)
    head = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    if head != commit:
        raise ReleaseError('checked-out commit %s is not the requested %s' % (head, commit))
    if subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain'], capture_output=True, text=True).stdout.strip():
        raise ReleaseError('the working tree is not clean; a release is built from a committed tree only')
    n = names(args.host, args.date, args.serial, production=args.production)
    source_version = json.loads((ROOT / 'crt.json').read_text(encoding='utf-8'))['package']['version']
    if source_version != n['version']:
        raise ReleaseError('CLI source version %s does not match release version %s' % (source_version, n['version']))
    if args.production:
        pins = json.loads((ROOT / '.github/ci/pins.json').read_text(encoding='utf-8'))
        production_sdk_publisher(args.host, pins['hosts'][args.host], pins.get('publisher'))
    work = Path(args.work).resolve()
    work.mkdir(parents=True, exist_ok=False)
    ci_work = work / 'ci'
    argv = [sys.executable, ROOT / 'tools/ci_bootstrap.py', '--work', ci_work, '--host', args.host, '--native-test-jobs', '2']
    if args.llvm_bin:
        argv += ['--llvm-bin', args.llvm_bin]
    run('ci-bootstrap', argv)
    summary = json.loads((ci_work / 'artifact/ci-summary.json').read_text(encoding='utf-8'))
    if summary.get('result') != 'pass' or summary.get('source_commit') != commit:
        raise ReleaseError('the CI driver did not pass for the requested commit')
    if args.production and summary['sdk'].get('publisher_authentication') != 'signature_verified':
        raise ReleaseError('the bootstrap did not authenticate the pinned production SDK')
    exe = locate_executable(ci_work / 'artifact', summary['stage2']['sha256'])
    sdk_root = locate_sdk(ci_work / 'home' / '.crt' / 'sdks', summary['sdk'])
    package = work / 'package' / 'crt-cli'
    run('assemble', [sys.executable, ROOT / 'tools/create_bootstrap_resources.py', '--binary', exe, '--sdk-root', sdk_root, '--output', package])
    out = work / 'release'
    out.mkdir()
    archive = out / n['archive']
    run('pack', [sys.executable, ROOT / 'tools/package_cli_archive.py', 'pack', '--package', package, '--output', archive])
    twice = work / 'second.tar.xz'
    run('pack-again', [sys.executable, ROOT / 'tools/package_cli_archive.py', 'pack', '--package', package, '--output', twice])
    if archive.read_bytes() != twice.read_bytes():
        raise ReleaseError('packing the same package twice gave different bytes')
    twice.unlink()
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (out / n['sums']).write_text(sums_line(n['archive'], digest), encoding='ascii')
    (out / 'release.json').write_text(json.dumps({'commit': commit, 'host': args.host, 'names': n, 'archive_sha256': digest,
                                                  'archive_bytes': archive.stat().st_size, 'executable_sha256': summary['stage2']['sha256'],
                                                  'sdk': summary['sdk'], 'bootstrap': summary['bootstrap']}, indent=2) + '\n', encoding='utf-8')
    log('packaged %s (%d bytes) sha256=%s' % (n['archive'], archive.stat().st_size, digest))


def production_package_identity(package, *, host, commit, names, archive, digest, sdk):
    """Tie the production package to its builder receipt and the public SDK pin."""
    if (package.get('host'), package.get('commit'), package.get('names'), package.get('archive_sha256'),
            package.get('archive_bytes'), package.get('sdk', {}).get('content_sha256'),
            package.get('sdk', {}).get('publisher_authentication')) != (
            host, commit, names, digest, archive.stat().st_size, sdk['content_sha256'], 'signature_verified'):
        raise ReleaseError('the package receipt differs from the requested production build or signed SDK pin')
    executable = package.get('executable_sha256')
    if not re.fullmatch(r'[0-9a-f]{64}', str(executable)):
        raise ReleaseError('the production package receipt lacks the executable SHA-256')
    return executable


def verify_windows_replay(results, exe, sdk_content):
    cases = results.get('cases', [])
    case_names = {case.get('case') for case in cases}
    required = {'console Ctrl-C: shell reruns', 'console Ctrl-C: application reruns with the same lock'}
    for phase in ('configure', 'make'):
        label = 'port build zlib canceled during ' + phase + ': '
        required.update(label + ending for ending in ('the rerun publishes into the store', 'port verify passes',
                                                       'the warm build verifies and reuses the same item'))
    if (results.get('passed') is not True or results.get('cli') != str(exe) or results.get('sdk') != sdk_content
            or results.get('groups') != WINDOWS_REPLAY_GROUPS or results.get('zlib_version') != '1.4'
            or len(cases) != WINDOWS_REPLAY_CASES or len(case_names) != len(cases) or not required <= case_names
            or not all(case.get('ok') is True for case in cases)):
        raise ReleaseError('the Windows cancellation and zlib 1.4 replay did not pass all required cases')


def verify_port_replay(result, host, executable_sha256, sdk_content):
    from replay_lifecycle_common import pins
    from replay_port_candidate_common import REJECTIONS, TARGETS, ZLIB_IMPORTS

    _, host_tools, zlib, _, _ = pins(host)
    import_name = ZLIB_IMPORTS[TARGETS[host]['os']]
    identities = (result.get('format'), result.get('host'), result.get('executable_sha256'),
                  result.get('sdk_content_sha256'), result.get('host_tools_manifest_sha256'),
                  result.get('zlib_version'), result.get('zlib_source_sha256'))
    if identities != (1, host, executable_sha256, sdk_content, host_tools['manifest_sha256'], '1.4', zlib['sha256']):
        raise ReleaseError('the port replay does not match the staged executable or pinned inputs')
    tests = result.get('tests', [])
    consumers = result.get('consumers', {})
    if (not all(re.fullmatch(r'[0-9a-f]{64}', str(result.get(field)))
                for field in ('build_key', 'recipe_sha256', 'item_manifest_sha256', 'compiler_sha256'))
            or len(tests) != 2 or {case.get('name') for case in tests} != {'roundtrip-static', 'roundtrip-shared'}
            or not all(case.get('passed') is True and case.get('actual', '').endswith('version=1.4') for case in tests)
            or result.get('warm_reuse') is not True or result.get('unchanged_inventory') is not True
            or type(result.get('inventory_entries')) is not int or result['inventory_entries'] <= 0
            or result.get('rejections') != sorted(REJECTIONS) or set(consumers) != {'static', 'shared'}):
        raise ReleaseError('the verification receipt lacks the full package port replay')
    for linkage, consumer in consumers.items():
        shared = linkage == 'shared'
        imports, closure = consumer.get('imports', []), consumer.get('closure', {})
        if (consumer.get('roundtrip') is not True
                or not re.fullmatch(r'[0-9a-f]{64}', str(consumer.get('executable_sha256')))
                or (import_name in imports) != shared or (import_name in closure) != shared
                or (not shared and closure) or not all(re.fullmatch(r'[0-9a-f]{64}', str(digest)) for digest in closure.values())):
            raise ReleaseError(f'the verification receipt lacks the {host} {linkage} round trip')


def verify_full_replay(result, host, executable_sha256):
    """The packaged executable must have built and run the Dev, UI and Web applications against the pinned signed SDKs."""
    pins = json.loads(FULL_SDK_PINS.read_text(encoding='utf-8'))
    slot = pins['hosts'][host]
    apps = result.get('apps', {})
    if (result.get('result') != 'pass' or result.get('host') != host
            or result.get('executable_sha256') != executable_sha256 or result.get('full') != slot
            or set(apps) != set(FULL_APPS)):
        raise ReleaseError('the verification receipt lacks the packaged executable\'s Full SDK replay')
    for name, profile in FULL_APPS.items():
        selection = apps[name].get('selection', {})
        if (selection.get('profile') != profile or apps[name].get('warm', {}).get('executed') != 0
                or (profile == 'full' and selection.get('sdk_content_sha256') != slot['content_sha256'])):
            raise ReleaseError('the Full SDK replay did not complete the %s application' % name)


def replay_full_package(host, exe, work, llvm_bin, executable_sha256):
    from ci_full_sdk_replay import replay_package

    result = replay_package(host, exe, work, llvm_bin)
    verify_full_replay(result, host, executable_sha256)
    log('Full SDK Dev/UI/Web package replay passed for %s' % host)
    return result


def release_port_inputs(host, sdk_content, directory):
    from replay_lifecycle_common import ReplayError, pins, prepare_port_inputs, spki_sha256

    ci, host_tools, zlib, key, spki = pins(host)
    if ci['sdk']['content_sha256'] != sdk_content or not host_tools or zlib.get('name') != 'zlib-1.4.tar.gz':
        raise ReleaseError('the replay requires the selected SDK, signed Host Tools and pinned zlib 1.4 source')
    if spki_sha256(key) != spki:
        raise ReleaseError('the replay publisher key differs from its pin')
    try:
        return prepare_port_inputs(host_tools, zlib, key, directory)
    except ReplayError as error:
        raise ReleaseError(str(error)) from error


def replay_windows_package(host, exe, sdk, llvm_bin, tools, work, env, executable_sha256):
    from ci_replay_cancellation_windows import run_replay
    from replay_lifecycle_common import ReplayError
    from replay_port_candidate_windows import replay as replay_port

    if release_signing.sha256(exe) != executable_sha256:
        raise ReleaseError('the extracted Windows executable differs from the package receipt')
    sdk_content = sdk['content_sha256']
    inputs = release_port_inputs(host, sdk_content, work / 'inputs')
    report = work / 'report'
    report.mkdir(parents=True)
    try:
        prepared = {**inputs, 'cli': exe, 'home': Path(env['HOME'])}
        port_result = replay_port(host, exe, executable_sha256, locate_sdk(prepared['home'] / '.crt/sdks', sdk),
                                  sdk_content, tools, inputs, env, work.parent / 'windows-port')
        verify_port_replay(port_result, host, executable_sha256, sdk_content)
        log(f'zlib 1.4 package port replay passed for {host}, build key {port_result["build_key"]}')
        if run_replay(host, exe, sdk_content, llvm_bin, work, report, prepared, console=True, zlib_version='1.4'):
            raise ReleaseError('the Windows cancellation and zlib 1.4 replay was unsuccessful')
    except ReplayError as error:
        raise ReleaseError(str(error)) from error
    results_path = report / 'results.json'
    verify_windows_replay(json.loads(results_path.read_text(encoding='utf-8')), exe, sdk_content)
    if release_signing.sha256(exe) != executable_sha256:
        raise ReleaseError('the Windows executable changed during replay')
    return {'windows_replay': {'host': host, 'executable_sha256': executable_sha256, 'sdk_content_sha256': sdk_content,
                               'host_tools_manifest_sha256': port_result['host_tools_manifest_sha256'], 'zlib_version': '1.4',
                               'zlib_source_sha256': port_result['zlib_source_sha256'], 'passed_cases': WINDOWS_REPLAY_CASES,
                               'results_sha256': release_signing.sha256(results_path)},
            'windows_port': port_result}


def command_verify(args, *, package_metadata=None, expected_manifest=None):
    """Independent check of the packed archive on a fresh runner: only the archive, its sums file and the pinned SDK source."""
    require_native_host(args.host)
    n = names(args.host, args.date, args.serial, production=args.production)
    release = Path(args.release_dir).resolve()
    archive = release / n['archive']
    sums = release / n['sums']
    digest = require_artifact_match(archive, sums.read_text(encoding='ascii'), n['archive'])
    work = Path(args.work).resolve()
    work.mkdir(parents=True, exist_ok=False)
    extracted = work / 'extracted'
    result = subprocess.run([sys.executable, ROOT / 'tools/package_cli_archive.py', 'verify', '--archive', archive, '--extract-to', extracted],
                            capture_output=True, text=True)
    if result.returncode != 0:
        raise ReleaseError('archive verification failed: %s' % result.stderr.strip()[-400:])
    info = json.loads(result.stdout)
    if expected_manifest is not None and info['manifest_sha256'] != expected_manifest:
        raise ReleaseError('the extracted inventory differs from the staged verification receipt')
    root = Path(info['root'])
    windows = args.host in WINDOWS_MACHINES
    expected_exe = 'crt-cli.exe' if windows else 'crt-cli'
    if info['executable'] != expected_exe:
        raise ReleaseError('expected package executable %s, found %s' % (expected_exe, info['executable']))
    exe = root / expected_exe
    ci_pins = json.loads((ROOT / '.github/ci/pins.json').read_text(encoding='utf-8'))
    all_pins = ci_pins['hosts']
    if args.host not in all_pins:
        raise ReleaseError('no CI pins for host %s: publish and pin its Dev SDK and bootstrap Preview first '
                           '(docs/guides/development.md#ci-pin-promotion, item 7)' % args.host)
    host_pins = all_pins[args.host]
    publisher = production_sdk_publisher(args.host, host_pins, ci_pins.get('publisher')) if args.production else None
    package_replay = args.production
    if package_replay:
        package = package_metadata if package_metadata is not None else json.loads(
            (release / 'release.json').read_text(encoding='utf-8'))
        head = run('verification-source', ['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        executable_sha256 = production_package_identity(package, host=args.host, commit=require_commit(head),
                                                         names=n, archive=archive, digest=digest, sdk=host_pins['sdk'])
        if release_signing.sha256(exe) != executable_sha256:
            raise ReleaseError('the extracted executable differs from the package receipt')
    binary = {}
    child_options = {}
    if args.host == 'macos-arm64':
        arch = run('mach-o-architecture', ['/usr/bin/lipo', '-archs', exe], capture_output=True, text=True)
        if arch.stdout.strip() != 'arm64':
            raise ReleaseError('expected an ARM64 Mach-O executable, found %r' % arch.stdout.strip())
        tools = macos_tool_paths()
    elif windows:
        if not args.llvm_bin:
            raise ReleaseError('--llvm-bin is required on Windows')
        llvm = Path(args.llvm_bin).resolve()
        tools = {'--cc': llvm / 'clang.exe', '--cxx': llvm / 'clang++.exe', '--linker': llvm / 'ld.lld.exe',
                 '--ar': llvm / 'llvm-ar.exe', '--os-sdk': windows_sdk_path(WINDOWS_IMPORT_ARCH[args.host])}
        reader = llvm / 'llvm-readobj.exe'
        for tool in [reader, *(Path(path) for flag, path in tools.items() if flag != '--os-sdk')]:
            if not tool.is_file():
                raise ReleaseError('missing Windows host tool: %s' % tool)
        listing = run('pe-audit', [reader, '--file-headers', '--coff-imports', exe], capture_output=True, text=True,
                      creationflags=subprocess.CREATE_NO_WINDOW).stdout
        binary = windows_image_identity(listing, host_pins['allowed_imports'], args.host)
        # Do not let the source checkout participate in the Windows DLL search.
        child_options = {'cwd': work, 'creationflags': subprocess.CREATE_NO_WINDOW}
    else:
        llvm = Path(args.llvm_bin or '/usr/lib/llvm-21/bin')
        tools = {'--cc': llvm / 'clang', '--cxx': llvm / 'clang++', '--linker': llvm / 'ld.lld', '--ar': llvm / 'llvm-ar'}
    flags = [part for flag, path in tools.items() for part in (flag, path)]
    env = {'PATH': str(work / 'nowhere'), 'HOME': str(work / 'home'), 'TMPDIR': str(work / 'tmp'), 'LC_ALL': 'C'}
    if windows:
        env.update(USERPROFILE=env['HOME'], SystemRoot=os.environ['SystemRoot'], TEMP=env['TMPDIR'], TMP=env['TMPDIR'])
    (work / 'home').mkdir()
    (work / 'tmp').mkdir()
    def cli(label, *argv, expect=0):
        done = subprocess.run([str(exe), *map(str, argv)], capture_output=True, encoding='utf-8', env=env, timeout=1800, **child_options)
        log('[%s] exit=%d' % (label, done.returncode))
        if done.returncode != expect:
            raise ReleaseError('%s: unexpected exit %d: %s' % (label, done.returncode, (done.stdout + done.stderr)[-300:]))
        return done
    version = cli('version', '--version').stdout
    if version.strip() != 'crt-cli ' + n['version']:
        raise ReleaseError('the packaged executable reports an unexpected version: %s' % version.strip())
    pin = info['manifest_sha256']
    doctor = json.loads(cli('self-doctor', '--json', 'doctor', '--scope', 'self', '--resources', root, '--resources-sha256', pin).stdout)
    if doctor['data']['checks'].get('resources') != 'pass' or doctor['data'].get('publisher_authentication') not in (None, 'not_verified'):
        raise ReleaseError('self doctor did not pass the resources check')
    cli('wrong-pin', '--json', 'doctor', '--scope', 'self', '--resources', root, '--resources-sha256', '0' * 64, expect=1)
    # Real network: the packaged executable acquires the pinned public SDK through the github-release redirect policy.
    pins = host_pins['sdk']
    roots = write_system_roots(work / 'roots.pem')
    source = write_sdk_source(work / 'sdk-source.json', roots, pins, publisher=publisher)
    acquired = json.loads(cli('sdk-acquire', '--json', 'sdk', 'acquire', '--source', source).stdout)['data']
    if acquired['identity']['content_sha256'] != pins['content_sha256']:
        raise ReleaseError('the acquired SDK identity differs from the pin')
    if args.production and acquired.get('acquisition', {}).get('publisher_authentication') != 'signature_verified':
        raise ReleaseError('the packaged CLI did not authenticate the pinned production SDK')
    projects = {}
    for language in ('c', 'cxx'):
        project = work / 'projects' / ('app_' + language)
        project.parent.mkdir(exist_ok=True)
        cli(language + '-new', 'new', project, '--language', language)
        cold = json.loads(cli(language + '-build', '--json', 'build', '--project', project,
                              '--sdk', pins['content_sha256'], *flags).stdout)['data']
        if cold['cache']['executed'] < 1:
            raise ReleaseError('%s: first build executed no commands' % language)
        lock = (project / 'crt.lock').read_bytes()
        cli(language + '-test', 'test', '--project', project)
        ran = cli(language + '-run', 'run', '--project', project)
        if 'Hello from CRT' not in (ran.stdout + ran.stderr):
            raise ReleaseError('%s: the built program did not print its greeting' % language)
        warm = json.loads(cli(language + '-warm', '--json', 'build', '--project', project).stdout)['data']
        if (warm['cache']['executed'] != 0 or warm['cache']['reused'] != cold['cache']['executed']
                or warm['commands'] or (project / 'crt.lock').read_bytes() != lock):
            raise ReleaseError('%s: warm build did not fully reuse the project lock and outputs' % language)
        projects[language] = {'cold_commands': cold['cache']['executed'], 'warm_commands': warm['cache']['executed'],
                              'warm_reused': warm['cache']['reused'], 'lock_sha256': hashlib.sha256(lock).hexdigest()}
    replay = {}
    if package_replay and windows:
        replay = replay_windows_package(args.host, exe, acquired['identity'], llvm, tools, work / 'windows-replay', env,
                                        executable_sha256)
    elif package_replay:
        from replay_port_candidate import inspect_consumer
        from replay_port_candidate_common import replay as replay_port

        sdk_root = locate_sdk(Path(env['HOME']) / '.crt/sdks', acquired['identity'])
        inputs = release_port_inputs(args.host, pins['content_sha256'], work / 'port-inputs')
        replay['port'] = replay_port(args.host, exe, executable_sha256, sdk_root, pins['content_sha256'], tools,
                                     inputs, env, work / 'port', inspect_consumer)
        verify_port_replay(replay['port'], args.host, executable_sha256, pins['content_sha256'])
        log(f'zlib 1.4 package port replay passed for {args.host}, build key {replay["port"]["build_key"]}')
    if package_replay:
        llvm_bin = None if args.host == 'macos-arm64' else llvm
        replay['full_sdk'] = replay_full_package(args.host, exe, work / 'full', llvm_bin, executable_sha256)
    log('archive %s verified: sha256=%s manifest=%s' % (n['archive'], digest, pin))
    (work / 'verify.json').write_text(json.dumps({'host': args.host, 'tag': n['tag'], 'archive_sha256': digest,
                                                  'sums_sha256': release_signing.sha256(sums),
                                                  'manifest_sha256': pin, 'files': info['files'],
                                                  'executable_version': version.strip(), 'sdk': acquired['identity'],
                                                  'sdk_acquisition': acquired.get('acquisition', {}),
                                                  'tools': {flag: str(path) for flag, path in tools.items()},
                                                  'projects': projects, **({'binary': binary} if windows else {}), **replay},
                                                 indent=2) + '\n', encoding='utf-8')


def gh(*argv, check=True):
    done = subprocess.run(['gh', *map(str, argv)], capture_output=True, text=True)
    if check and done.returncode != 0:
        raise ReleaseError('gh %s failed: %s' % (' '.join(map(str, argv[:3])), (done.stderr or done.stdout).strip()[-300:]))
    return done


def verify_production_receipt(verified, *, host, n, commit, archive, sums, digest, package_path):
    """Require the pre-publication evidence for the exact archive before staging or replaying it."""
    if (verified.get('host'), verified.get('tag'), verified.get('archive_sha256'), verified.get('sums_sha256')) != (
            host, n['tag'], digest, release_signing.sha256(sums)):
        raise ReleaseError('the files do not match the independent verification receipt')
    if (verified.get('executable_version') != 'crt-cli ' + n['version'] or
            verified.get('sdk_acquisition', {}).get('publisher_authentication') != 'signature_verified'):
        raise ReleaseError('the verification receipt lacks the production CLI version or the verified SDK signature')
    windows = host in WINDOWS_MACHINES
    sdk = json.loads((ROOT / '.github/ci/pins.json').read_text(encoding='utf-8'))['hosts'][host]['sdk']
    replay = verified.get('windows_replay', {})
    if windows and (replay.get('host'), replay.get('sdk_content_sha256'), replay.get('zlib_version'), replay.get('passed_cases')) != (
            host, sdk['content_sha256'], '1.4', WINDOWS_REPLAY_CASES):
        raise ReleaseError('the verification receipt lacks the full Windows package cancellation and zlib replay')
    package = json.loads(package_path.read_text(encoding='utf-8'))
    expected = production_package_identity(package, host=host, commit=commit, names=n,
                                           archive=archive, digest=digest, sdk=sdk)
    if windows and (replay.get('executable_sha256') != expected
                    or not re.fullmatch(r'[0-9a-f]{64}', str(replay.get('results_sha256')))):
        raise ReleaseError('the Windows replay does not identify the staged executable and result')
    verify_port_replay(verified.get('windows_port' if windows else 'port', {}), host, expected, sdk['content_sha256'])
    verify_full_replay(verified.get('full_sdk', {}), host, expected)
    return package


def command_stage(args):
    """Create a draft from the independently verified bytes without publishing."""
    commit = require_commit(args.commit)
    n = names(args.host, args.date, args.serial, production=args.production)
    release = Path(args.release_dir).resolve()
    archive, sums = release / n['archive'], release / n['sums']
    digest = require_artifact_match(archive, sums.read_text(encoding='ascii'), n['archive'])
    verified = json.loads(Path(args.verification).read_text(encoding='utf-8'))
    if args.production:
        verify_production_receipt(verified, host=args.host, n=n, commit=commit, archive=archive, sums=sums, digest=digest,
                                  package_path=release / 'release.json')
    elif (verified.get('host'), verified.get('tag'), verified.get('archive_sha256'), verified.get('sums_sha256')) != (
            args.host, n['tag'], digest, release_signing.sha256(sums)):
        raise ReleaseError('the files do not match the independent verification receipt')
    repo = args.repo
    if gh('release', 'view', n['tag'], '--repo', repo, check=False).returncode == 0:
        raise ReleaseError('a release for %s already exists; releases are never overwritten' % n['tag'])
    template_path = Path(args.notes_file).resolve()
    if not template_path.is_file() or not template_path.read_text(encoding='utf-8').strip():
        raise ReleaseError('the release notes template is missing or empty')
    rendered = render_notes(template_path.read_text(encoding='utf-8'), digest=digest, size=archive.stat().st_size, commit=commit, tag=n['tag'])
    work = Path(args.work).resolve()
    notes = work.parent / (work.name + '-notes.md')
    notes.write_text(rendered, encoding='utf-8')
    release_signing.stage(repo, n['tag'], commit, n['title'], notes, [archive, sums],
                          work, Path(args.receipt), args.dry_run, prerelease=not args.production)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('package', 'verify'):
        p = sub.add_parser(name)
        p.add_argument('--host', choices=sorted(HOSTS), required=True)
        p.add_argument('--date', help='date of a Preview release')
        p.add_argument('--production', action='store_true')
        p.add_argument('--serial', type=int, required=True)
        p.add_argument('--work', required=True)
        if name == 'package':
            p.add_argument('--commit', required=True)
            p.add_argument('--llvm-bin')
        else:
            p.add_argument('--release-dir', required=True)
            p.add_argument('--llvm-bin')
    p = sub.add_parser('stage')
    p.add_argument('--host', choices=sorted(HOSTS), required=True)
    p.add_argument('--commit', required=True)
    p.add_argument('--date', help='date of a Preview release')
    p.add_argument('--production', action='store_true')
    p.add_argument('--serial', type=int, required=True)
    p.add_argument('--release-dir', required=True)
    p.add_argument('--notes-file', required=True)
    p.add_argument('--repo', required=True)
    p.add_argument('--work', required=True)
    p.add_argument('--verification', required=True)
    p.add_argument('--receipt', required=True)
    p.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'package':
            command_package(args)
        elif args.command == 'verify':
            command_verify(args)
        elif args.command == 'stage':
            command_stage(args)
    except (ReleaseError, CiError, release_signing.SigningError, publisher_signature.SignatureError,
            OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        log('RELEASE FAIL: %s' % error)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
