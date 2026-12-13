"""Read-only replay of the signed public CLI archive named by a production stage receipt."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from urllib.parse import quote

import ci_release as release
import publisher_signature
import release_signing as signing
from replay_lifecycle_common import ReplayError, fetch, verify_signature


def production_target(staged):
    tag = staged['tag']
    commit = release.require_commit(staged['commit'])
    if staged['draft'] is not True or staged['prerelease'] is not False:
        raise release.ReleaseError('the stage receipt must identify a production draft')
    for host in release.HOSTS:
        base = release.names(host, None, 1, production=True)['tag']
        match = re.fullmatch(re.escape(base) + r'(?:\.([1-9][0-9]{0,19}))?', tag)
        if match:
            serial = int(match[1]) if match[1] else 1
            n = release.names(host, None, serial, production=True)
            if n['tag'] == tag and set(staged['assets']) == {n['archive'], n['sums']}:
                return host, serial, commit, n
    raise release.ReleaseError('the stage receipt does not identify the exact production package for a supported host')


def public_view(repo, receipt):
    staged = receipt['draft']
    release_id = signing.number(receipt['release_id'], 'release ID')
    view = signing.release_view(repo, release_id)
    payload = staged['assets']
    if (view['draft'] is not False or set(view['assets']) != set(payload) | {name + '.sig' for name in payload}
            or {**view, 'draft': True, 'assets': {name: view['assets'].get(name) for name in payload}} != staged):
        raise release.ReleaseError('the public release identity or asset set differs from the staged payload and its signatures')
    signing.verify_tag(repo, staged['tag'], staged['commit'], required=True)
    return view


def download_public(repo, n, assets, directory, publisher):
    """Download directly from public HTTPS URLs without the GitHub API token."""
    directory.mkdir()
    tag = quote(n['tag'], safe='')
    for name in sorted(assets):
        fetch(f'https://github.com/{repo}/releases/download/{tag}/{quote(name, safe="")}', directory / name)
    signing.verify_files(directory, assets)
    for name in (n['sums'], n['archive']):
        verify_signature(directory / name, directory / (name + '.sig'), publisher['key_file'])
    return release.require_artifact_match(directory / n['archive'],
                                          (directory / n['sums']).read_text(encoding='ascii'), n['archive'])


def plan(repo, run_id, skip_preview):
    with tempfile.TemporaryDirectory(prefix='crt-public-plan-') as temp:
        receipt = signing.stage_receipt(repo, run_id, Path(temp))
    if skip_preview and receipt['draft']['prerelease'] is True:
        print('Preview publication uses the existing Preview checks.')
        return
    host, serial, commit, n = production_target(receipt['draft'])
    public_view(repo, receipt)
    if 'GITHUB_OUTPUT' in os.environ:
        with Path(os.environ['GITHUB_OUTPUT']).open('a', encoding='utf-8') as output:
            output.write(f'host={host}\ncommit={commit}\n')
    print(f'Public replay of {n["tag"]} (serial {serial}) on {host} at {commit}')


def verify(repo, run_id, work, llvm_bin):
    work.mkdir(parents=True)
    receipt = signing.stage_receipt(repo, run_id, work / 'stage')
    host, serial, commit, n = production_target(receipt['draft'])
    release.require_native_host(host)
    head = release.run('verify-source', ['git', 'rev-parse', 'HEAD'], cwd=release.ROOT, capture_output=True, text=True)
    if head.stdout.strip() != commit:
        raise release.ReleaseError('public replay requires the exact staged source commit and pins')

    view = public_view(repo, receipt)
    all_pins = json.loads((release.ROOT / '.github/ci/pins.json').read_text(encoding='utf-8'))
    publisher = publisher_signature.pinned_publisher(all_pins['publisher'], release.ROOT)
    if publisher['key_spki_sha256'] != signing.PUBLISHER_SPKI:
        raise release.ReleaseError('public replay and the offline signing gate disagree on the publisher key')
    public = work / 'public'
    digest = download_public(repo, n, view['assets'], public, publisher)

    # Retain Actions metadata separately. Only the files fetched from GitHub's public release are used as executable inputs.
    for prefix, directory in (('release', work / 'package-receipt'), ('release-verify', work / 'verify-receipt')):
        signing.gh('run', 'download', receipt['run_id'], '--repo', repo, '--name', f'{prefix}-{host}-production-{serial}',
                   '--dir', directory)
    staged = json.loads((work / 'verify-receipt/verify.json').read_text(encoding='utf-8'))
    package = release.verify_production_receipt(
        staged, host=host, n=n, commit=commit, archive=public / n['archive'], sums=public / n['sums'], digest=digest,
        package_path=work / 'package-receipt/release.json')
    manifest = staged.get('manifest_sha256')
    if not signing.SHA.fullmatch(str(manifest)):
        raise release.ReleaseError('the staged verification receipt lacks an extracted inventory SHA-256')
    if public_view(repo, receipt) != view:
        raise release.ReleaseError('the public release changed during download or verification')
    evidence = {'repo': repo, 'release_id': receipt['release_id'], 'tag': n['tag'], 'host': host, 'commit': commit,
                'stage_run_id': receipt['run_id'], 'stage_run_attempt': receipt['attempt'],
                'publisher_key_spki_sha256': publisher['key_spki_sha256'], 'publisher_authentication': 'signature_verified',
                'assets': view['assets'], 'executable_sha256': package['executable_sha256']}
    (work / 'download.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    args = SimpleNamespace(host=host, serial=serial, date=None, production=True, llvm_bin=llvm_bin,
                           work=work / 'replay', release_dir=public)
    release.command_verify(args, package_metadata=package, expected_manifest=manifest)
    print(f'{n["tag"]}: signed public package and native runtime replay verified')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--stage-run-id', required=True)
    sub = parser.add_subparsers(dest='command', required=True)
    plan_parser = sub.add_parser('plan')
    plan_parser.add_argument('--skip-preview', action='store_true')
    verify_parser = sub.add_parser('verify')
    verify_parser.add_argument('--work', type=Path, required=True)
    verify_parser.add_argument('--llvm-bin')
    args = parser.parse_args()
    try:
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/crt-cli', args.repo):
            raise release.ReleaseError('unsupported CLI release repository')
        if args.command == 'plan':
            plan(args.repo, args.stage_run_id, args.skip_preview)
        else:
            verify(args.repo, args.stage_run_id, args.work.resolve(), args.llvm_bin)
    except (release.ReleaseError, release.CiError, signing.SigningError, publisher_signature.SignatureError, ReplayError,
            OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(f'PUBLIC REPLAY FAIL: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
