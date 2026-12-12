#!/usr/bin/env python3
"""Shared preparation for the native lifecycle replays (cancellation, diagnostics, terminal Ctrl-C and SDK-free execution).

Test-host tooling, never a CLI runtime dependency. It turns a release into a ready work tree without a single hard-coded digest or path:

  * the host's SDK, host-tools and zlib identities come from .github/ci/pins.json and .github/ci/integration-pins.json;
  * the CLI archive digest is read from the release's own SHA256SUMS file, accepted only after its detached signature verifies under the pinned
    publisher key (so a stale ledger or a wrong document cannot change what is tested);
  * system tools (LLVM, Bubblewrap, strace) are looked up or named on the command line, never assumed to be at one path.

Every download is compared with its pin or its signed checksum before use, and every preparation step fails closed.
"""
import hashlib
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import publisher_signature as ps  # noqa: E402

# A routable address used only to prove that an offline sandbox really blocks outgoing connections. Nothing is sent to it where the control
# holds; any address that is not reachable from a namespace without interfaces serves the purpose.
NETWORK_CONTROL_ADDRESS = ('192.0.2.1', 443)  # TEST-NET-1, reserved for documentation (RFC 5737)

# Per-host facts that are properties of the platform, not of a release.
HOSTS = {
    'linux-arm64': {'machine': 'aarch64', 'asset_machine': 'linux-aarch64', 'loader': '/lib/ld-linux-aarch64.so.1'},
    'linux-x64': {'machine': 'x86_64', 'asset_machine': 'linux-x86_64', 'loader': '/lib64/ld-linux-x86-64.so.2'},
    'win-x64': {'machine': 'amd64', 'asset_machine': 'windows-x86_64', 'loader': None},
    'win-arm64': {'machine': 'arm64', 'asset_machine': 'windows-aarch64', 'loader': None},
}


class ReplayError(Exception):
    pass


def host_key():
    if os.name == 'nt':
        machine = os.environ.get('PROCESSOR_ARCHITEW6432', os.environ.get('PROCESSOR_ARCHITECTURE', '')).lower()
        if machine == 'amd64':
            return 'win-x64'
        if machine == 'arm64':
            return 'win-arm64'
        raise ReplayError('unsupported replay host: Windows %s (Windows x64 and arm64 only)' % (machine or 'unknown'))
    machine = os.uname().machine.lower()
    for key, facts in HOSTS.items():
        if machine in (facts['machine'], 'arm64' if key == 'linux-arm64' else facts['machine'], 'amd64' if key == 'linux-x64' else facts['machine']):
            return key
    raise ReplayError('unsupported replay host: %s (Linux x86_64 and aarch64 only)' % machine)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def find_tool(name, explicit=None):
    """An explicit path wins; otherwise the first match on the harness' own PATH. The tool under test never sees this PATH."""
    if explicit:
        path = Path(explicit)
        # os.access(X_OK) is true for every existing file on Windows, where an executable is one by its suffix.
        if not path.is_file() or not os.access(path, os.X_OK) or (os.name == 'nt' and path.suffix.lower() not in ('.exe', '.com')):
            raise ReplayError('%s is not an executable file: %s' % (name, explicit))
        return path.resolve()
    found = shutil.which(name)
    if not found:
        raise ReplayError('%s was not found; install it or pass its path explicitly' % name)
    return Path(found).resolve()


def llvm_tools(llvm_bin):
    """The four tool paths the CLI wants, absolute and checked."""
    base = Path(llvm_bin).resolve()
    suffix = '.exe' if os.name == 'nt' else ''
    tools = {'cc': base / ('clang' + suffix), 'cxx': base / ('clang++' + suffix), 'linker': base / ('ld.lld' + suffix), 'ar': base / ('llvm-ar' + suffix)}
    missing = [str(p) for p in tools.values() if not p.is_file()]
    if missing:
        raise ReplayError('LLVM tools are missing: %s' % ', '.join(missing))
    return tools


def child_env(home):
    """The cleared environment of a consumer run: a private home and no usable PATH. Windows additionally needs `SystemRoot` (without it a process cannot
    resolve `localhost`) and a temp directory; nothing else of the harness environment is passed on."""
    if os.name == 'nt':
        return {'HOME': str(home), 'USERPROFILE': str(home), 'TEMP': str(home), 'TMP': str(home), 'PATH': '', 'SystemRoot': os.environ['SystemRoot'], 'LC_ALL': 'C'}
    return {'HOME': str(home), 'PATH': '/nonexistent', 'LC_ALL': 'C'}


def pins(host):
    """(ci pins for the host, integration host-tools pin, zlib pin, publisher key path and SPKI)."""
    ci = json.loads((ROOT / '.github/ci/pins.json').read_text(encoding='utf-8'))
    if host not in ci['hosts']:
        raise ReplayError('no CI pins for host %s' % host)
    integration = json.loads((ROOT / '.github/ci/integration-pins.json').read_text(encoding='utf-8'))
    publisher = ci['publisher']
    key = ROOT / publisher['key_file']
    return ci['hosts'][host], integration['hosts'].get(host, {}).get('host_tools'), integration['zlib_source'], key, publisher['key_spki_sha256']


def spki_sha256(key_path):
    done = subprocess.run(['openssl', 'pkey', '-pubin', '-in', str(key_path), '-outform', 'DER'], capture_output=True, check=True)
    return sha256_bytes(done.stdout)


def fetch(url, destination, attempts=3):
    destination = Path(destination)
    last = None
    for _ in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=300, context=ssl.create_default_context()) as src, destination.open('wb') as dst:
                shutil.copyfileobj(src, dst)
            return destination
        except OSError as error:
            last = error
    raise ReplayError('cannot download %s: %s' % (url, last))


def verify_signature(asset, signature, key):
    """Accept only a verifier that returns True. `publisher_signature.verify_file` reports a refusal as False, not as an exception, so a call
    whose result is ignored would accept every signature; anything that is not exactly True (False, None) or any error is a refusal."""
    try:
        result = ps.verify_file(asset, signature, key)
    except Exception as error:  # a malformed key or signature file is a refusal too
        raise ReplayError('publisher signature of %s does not verify: %s' % (Path(asset).name, error)) from error
    if result is not True:
        raise ReplayError('publisher signature of %s does not verify' % Path(asset).name)


def parse_sums(text):
    entries = {}
    for line in text.splitlines():
        match = re.fullmatch(r'([0-9a-f]{64})  (\S+)', line)
        if not match:
            raise ReplayError('malformed checksum line: %r' % line)
        if match.group(2) in entries:
            raise ReplayError('duplicate checksum entry: %s' % match.group(2))
        entries[match.group(2)] = match.group(1)
    if not entries:
        raise ReplayError('empty checksum file')
    return entries


def signed_archive(release_dir, archive_name, sums_name, key):
    """Verify SHA256SUMS' signature under the pinned key, then require the archive's digest to equal the signed entry. Returns the digest."""
    release_dir = Path(release_dir)
    sums, sums_sig, archive, archive_sig = (release_dir / sums_name, release_dir / (sums_name + '.sig'), release_dir / archive_name, release_dir / (archive_name + '.sig'))
    for path in (sums, sums_sig, archive, archive_sig):
        if not path.is_file():
            raise ReplayError('release file is missing: %s' % path.name)
    verify_signature(sums, sums_sig, key)
    verify_signature(archive, archive_sig, key)
    entries = parse_sums(sums.read_text(encoding='ascii'))
    if archive_name not in entries:
        raise ReplayError('the signed checksum file does not list %s' % archive_name)
    actual = sha256_file(archive)
    if actual != entries[archive_name]:
        raise ReplayError('%s has digest %s but the signed checksum file lists %s' % (archive_name, actual, entries[archive_name]))
    return actual


def release_tag(host, version='0.5.0'):
    """Production tag form `v0.5.0+linux.arm64` (host tag, as published)."""
    return 'v%s+%s' % (version, {'linux-arm64': 'linux.arm64', 'linux-x64': 'linux.x64', 'win-x64': 'windows.x64', 'win-arm64': 'windows.arm64'}[host])


def extract_cli(archive, destination):
    destination = Path(destination)
    if destination.exists():
        raise ReplayError('extraction target already exists: %s' % destination)
    destination.mkdir(parents=True)
    with tarfile.open(archive) as bundle:
        bundle.extractall(destination, filter='data')
    found = [p for p in destination.rglob('crt-cli.exe' if os.name == 'nt' else 'crt-cli') if p.is_file()]
    if len(found) != 1:
        raise ReplayError('expected one crt-cli in the archive, found %d' % len(found))
    if os.name != 'nt':
        found[0].chmod(found[0].stat().st_mode | 0o111)
    return found[0]


def prepare_port_inputs(host_tools, zlib, key, inputs):
    """Fetch the signed Host Tools and the pinned zlib source into a fresh input directory."""
    inputs.mkdir(parents=True, exist_ok=True)
    archive = fetch(host_tools['url'], inputs / host_tools['name'])
    if archive.stat().st_size != host_tools['size'] or sha256_file(archive) != host_tools['sha256']:
        raise ReplayError('the host-tools archive does not match its pin')
    signature = host_tools.get('signature')
    if not signature:
        raise ReplayError('the host-tools pin has no publisher signature')
    fetch(signature['url'], inputs / signature['name'])
    verify_signature(archive, inputs / signature['name'], key)
    target = inputs / 'host-tools'
    target.mkdir(exist_ok=True)
    with tarfile.open(archive) as bundle:
        bundle.extractall(target, filter='data')
    roots = [p for p in target.iterdir() if (p / 'manifest.json').is_file()]
    if len(roots) != 1 or sha256_file(roots[0] / 'manifest.json') != host_tools['manifest_sha256']:
        raise ReplayError('the extracted host-tools manifest does not match its pin')
    zip_path = fetch(zlib['url'], inputs / zlib['name'])
    if zip_path.stat().st_size != zlib['size'] or sha256_file(zip_path) != zlib['sha256']:
        raise ReplayError('the zlib source does not match its pin')
    return {'host_tools': str(roots[0]), 'host_tools_manifest_sha256': host_tools['manifest_sha256'],
            'zlib': str(zip_path)}


def prepare(host, work, version='0.5.0', run=subprocess.run, with_ports=True):
    """Download, verify and install everything a replay needs under `work`; returns the facts a probe needs. Fails closed at the first mismatch."""
    work = Path(work).resolve()
    ci, host_tools, zlib, key, spki = pins(host)
    if spki_sha256(key) != spki:
        raise ReplayError('the pinned publisher key file does not match its pinned SPKI fingerprint')
    facts = HOSTS[host]
    work.mkdir(parents=True, exist_ok=True)
    tag = release_tag(host, version)
    cli_dir, sdk_dir = work / 'cli', work / 'sdk'
    cli_dir.mkdir(exist_ok=True)
    sdk_dir.mkdir(exist_ok=True)
    cli_name = 'crt-cli-%s-%s.tar.xz' % (version, facts['asset_machine'])
    sums_name = 'SHA256SUMS-%s' % facts['asset_machine']
    cli_base = 'https://github.com/webos21/crt-cli/releases/download/%s/' % tag.replace('+', '%2B')
    for name in (cli_name, cli_name + '.sig', sums_name, sums_name + '.sig'):
        fetch(cli_base + name, cli_dir / name)
    cli_digest = signed_archive(cli_dir, cli_name, sums_name, key)
    executable = extract_cli(cli_dir / cli_name, work / 'cli-x')

    sdk = ci['sdk']
    base = sdk['release_base']
    manifest_name = sdk['manifest']['name']
    for name in (manifest_name, sdk['archive'], sdk['contract']):
        fetch(base + name, sdk_dir / name)
    for name in (sdk['archive'] + '.sig',):
        fetch(base + name, sdk_dir / name)
    manifest_bytes = (sdk_dir / manifest_name).read_bytes()
    if sha256_bytes(manifest_bytes) != sdk['manifest']['sha256'] or len(manifest_bytes) != sdk['manifest']['size']:
        raise ReplayError('the SDK manifest does not match its pin')
    entry = next((a for a in json.loads(manifest_bytes)['assets'] if a['name'] == sdk['archive']), None)
    if entry is None or sha256_file(sdk_dir / sdk['archive']) != entry['sha256']:
        raise ReplayError('the SDK archive does not match the pinned manifest')
    if sha256_file(sdk_dir / sdk['contract']) != sdk['contract_sha256']:
        raise ReplayError('the SDK contract does not match its pin')
    verify_signature(sdk_dir / sdk['archive'], sdk_dir / (sdk['archive'] + '.sig'), key)

    home = work / '시험 home'
    home.mkdir(exist_ok=True)
    env = child_env(home)
    installed = run([str(executable), '--json', 'sdk', 'install', '--archive', str(sdk_dir / sdk['archive']), '--release-manifest', str(sdk_dir / manifest_name),
                     '--release-manifest-sha256', sdk['manifest']['sha256'], '--publisher-key', str(key), '--signature', str(sdk_dir / (sdk['archive'] + '.sig'))],
                    capture_output=True, text=True, env=env)
    data = json.loads(installed.stdout)
    identity = data['data'].get('identity', {})
    if installed.returncode != 0 or data['data'].get('publisher_authentication') != 'signature_verified' or identity.get('content_sha256') != sdk['content_sha256']:
        raise ReplayError('SDK installation did not report the signed pinned content: %s' % installed.stdout[:300])

    inputs = work / 'inputs'
    inputs.mkdir(exist_ok=True)
    result = {'host': host, 'tag': tag, 'cli': str(executable), 'cli_archive_sha256': cli_digest, 'sdk_content': sdk['content_sha256'], 'sdk_directory': identity['directory'],
              'sdk_manifest_sha256': sdk['manifest']['sha256'], 'key': str(key), 'home': str(home), 'sdk_dir': str(sdk_dir)}
    if host_tools and with_ports:
        result.update(prepare_port_inputs(host_tools, zlib, key, inputs))
    (work / 'prepared.json').write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return result
