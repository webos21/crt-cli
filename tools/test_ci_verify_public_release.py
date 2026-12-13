"""Exercise the read-only public package boundary and its handoff to the release verifier."""

import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import unquote

import ci_verify_public_release as public


REPO = 'owner/crt-cli'
COMMIT = 'a' * 40


def stage(host, serial=1):
    n = public.release.names(host, None, serial, production=True)
    files = {n['archive']: {'id': 1, 'size': 10, 'sha256': 'b' * 64},
             n['sums']: {'id': 2, 'size': 11, 'sha256': 'c' * 64}}
    draft = {'tag': n['tag'], 'commit': COMMIT, 'draft': True, 'prerelease': False,
             'assets': files, 'title': 'CLI', 'body_sha256': 'd' * 64}
    return {'release_id': 4, 'draft': draft, 'run_id': 12, 'attempt': 1}, n


class ProductionIdentityTests(unittest.TestCase):
    def test_targets_map_both_serial_forms_for_every_host(self):
        for host in public.release.HOSTS:
            for serial in (1, 2):
                with self.subTest(host=host, serial=serial):
                    receipt, n = stage(host, serial)
                    self.assertEqual(public.production_target(receipt['draft']), (host, serial, COMMIT, n))

    def test_refuses_preview_wrong_asset_and_noncanonical_serial(self):
        receipt, _ = stage('macos-arm64')
        draft = receipt['draft']
        for fields in ({'prerelease': True}, {'assets': {}}, {'draft': False},
                       {'tag': draft['tag'] + '.1'}, {'tag': 'v0.5.0+macos.arm64'}):
            with self.subTest(fields=fields), self.assertRaises(public.release.ReleaseError):
                public.production_target({**draft, **fields})

    @patch.object(public.signing, 'verify_tag')
    @patch.object(public.signing, 'release_view')
    def test_public_view_requires_the_exact_tag_payload_and_signature_set(self, release_view, verify_tag):
        receipt, n = stage('linux-arm64')
        staged = receipt['draft']
        assets = {**staged['assets'], n['archive'] + '.sig': {}, n['sums'] + '.sig': {}}
        view = {**staged, 'draft': False, 'assets': assets}
        release_view.return_value = view
        self.assertEqual(public.public_view(REPO, receipt), view)
        verify_tag.assert_called_once_with(REPO, n['tag'], COMMIT, required=True)
        for fields in ({'draft': True}, {'prerelease': True}, {'commit': 'f' * 40}, {'title': 'Changed'},
                       {'assets': staged['assets']}, {'assets': {**assets, 'extra.sig': {}}},
                       {'assets': {**assets, n['archive']: {**assets[n['archive']], 'id': 7}}}):
            release_view.return_value = {**view, **fields}
            with self.subTest(fields=fields), self.assertRaises(public.release.ReleaseError):
                public.public_view(REPO, receipt)


@unittest.skipUnless(shutil.which('openssl'), 'openssl is a test-host tool')
class PublicDownloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        root = Path(temp.name)
        cls.private, cls.key = root / 'fixture.key', root / 'fixture.pub'
        public.signing.run('openssl', 'genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:2048', '-out', cls.private)
        public.signing.run('openssl', 'pkey', '-in', cls.private, '-pubout', '-out', cls.key)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        _, self.n = stage('win-arm64', 2)
        archive = b'Test package bytes only'
        self.digest = hashlib.sha256(archive).hexdigest()
        sums = public.release.sums_line(self.n['archive'], self.digest).encode('ascii')
        self.files = {self.n['archive']: archive, self.n['sums']: sums}
        self.sign(self.n['archive'])
        self.sign(self.n['sums'])

    def sign(self, name):
        source, sig = self.root / name, self.root / (name + '.sig')
        source.write_bytes(self.files[name])
        public.signing.run('openssl', 'dgst', '-sha256', '-sign', self.private, *public.signing.PSS, '-out', sig, source)
        self.files[sig.name] = sig.read_bytes()

    def download(self, target='public', assets=None):
        def fetched(url, path):
            base = f'https://github.com/{REPO}/releases/download/{self.n["tag"]}/'
            self.assertEqual(unquote(url), base + path.name)
            path.write_bytes(self.files[path.name])

        if assets is None:
            assets = self.assets()
        with patch.object(public, 'fetch', side_effect=fetched):
            return public.download_public(REPO, self.n, assets, self.root / target, {'key_file': self.key})

    def assets(self):
        return {name: {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()} for name, data in self.files.items()}

    def test_checks_both_signatures_and_equal_bytes_before_replay(self):
        self.assertEqual(self.download(), self.digest)
        for name in (self.n['sums'], self.n['archive']):
            sig = name + '.sig'
            good = self.files[sig]
            self.files[sig] = bytes([good[0] ^ 1]) + good[1:]
            with self.subTest(name=name), self.assertRaisesRegex(public.ReplayError, 'publisher signature'):
                self.download('bad-' + name)
            self.files[sig] = good
        original_assets = self.assets()
        self.files[self.n['archive']] += b'changed'
        with self.assertRaisesRegex(public.signing.SigningError, 'downloaded bytes differ'):
            self.download('changed', original_assets)

    def test_signed_checksums_must_name_only_the_exact_download_and_match(self):
        for suffix, text in [('wrong', public.release.sums_line(self.n['archive'], '0' * 64)),
                             ('extra', public.release.sums_line(self.n['archive'], self.digest)
                              + public.release.sums_line('another.tar.xz', '0' * 64))]:
            self.files[self.n['sums']] = text.encode('ascii')
            self.sign(self.n['sums'])
            with self.subTest(suffix=suffix), self.assertRaises(public.release.ReleaseError):
                self.download(suffix)


class ReplayHandoffTests(unittest.TestCase):
    def test_runs_the_existing_verifier_on_public_bytes_with_frozen_receipts(self):
        receipt, n = stage('linux-x64', 2)
        verified = {'manifest_sha256': 'e' * 64}
        package = {'executable_sha256': 'f' * 64}

        def download_receipt(*argv):
            directory = Path(argv[-1])
            directory.mkdir()
            filename = directory / 'verify.json'
            if 'release-verify-linux-x64-production-2' in argv:
                filename.write_text(json.dumps(verified), encoding='utf-8')

        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(public.signing, 'stage_receipt', return_value=receipt),
            patch.object(public, 'public_view', return_value={'assets': receipt['draft']['assets']}),
            patch.object(public.release, 'require_native_host') as native,
            patch.object(public.release, 'run', return_value=SimpleNamespace(stdout=COMMIT + '\n')),
            patch.object(public.signing, 'gh', side_effect=download_receipt),
            patch.object(public, 'download_public', return_value='b' * 64) as download,
            patch.object(public.release, 'verify_production_receipt', return_value=package) as check,
            patch.object(public.release, 'command_verify') as replay
        ):
            work = Path(temp) / 'work'
            download.side_effect = public.ReplayError('bad signature')
            with self.assertRaises(public.ReplayError):
                public.verify(REPO, 12, work, '/llvm')
            replay.assert_not_called()
            check.assert_not_called()

            download.side_effect = None
            work = Path(temp) / 'retry'
            public.verify(REPO, 12, work, '/llvm')
            native.assert_called_with('linux-x64')
            self.assertEqual(check.call_args.kwargs['archive'], work / 'public' / n['archive'])
            self.assertEqual(check.call_args.kwargs['package_path'], work / 'package-receipt/release.json')
            self.assertEqual(replay.call_args.args[0].release_dir, work / 'public')
            self.assertEqual(replay.call_args.kwargs, {'package_metadata': package, 'expected_manifest': verified['manifest_sha256']})


if __name__ == '__main__':
    unittest.main()
