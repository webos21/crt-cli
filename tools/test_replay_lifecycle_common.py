"""The trust chain and tool checks of the shared lifecycle-replay preparation: what must be refused is refused, offline and with real signatures."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import replay_lifecycle_common as common

OPENSSL = shutil.which('openssl')
PSS = ('-sigopt', 'rsa_padding_mode:pss', '-sigopt', 'rsa_pss_saltlen:32', '-sigopt', 'rsa_mgf1_md:sha256')


def openssl(*argv):
    return subprocess.run([OPENSSL, *map(str, argv)], check=True, capture_output=True)


@unittest.skipUnless(OPENSSL, 'openssl is a test-host tool')
class SignedArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        for name in ('good', 'other'):
            openssl('genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:2048', '-out', cls.dir / (name + '.key'))
            openssl('pkey', '-in', cls.dir / (name + '.key'), '-pubout', '-out', cls.dir / (name + '.pub'))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.release = Path(tempfile.mkdtemp(dir=self.dir))
        self.archive = self.release / 'crt-cli.tar.xz'
        self.archive.write_bytes(b'archive bytes ' * 4000)
        self.sums = self.release / 'SHA256SUMS'
        self.write_sums({self.archive.name: common.sha256_file(self.archive)})
        self.sign(self.archive, 'good')
        self.sign(self.sums, 'good')

    def sign(self, path, key):
        path = Path(path)
        openssl('dgst', '-sha256', '-sign', self.dir / (key + '.key'), '-out', str(path) + '.sig', *PSS, path)

    def write_sums(self, entries):
        self.sums.write_text(''.join('%s  %s\n' % (digest, name) for name, digest in entries.items()), encoding='ascii')

    def check(self, key='good'):
        return common.signed_archive(self.release, self.archive.name, self.sums.name, self.dir / (key + '.pub'))

    def test_a_signed_checksum_and_matching_archive_pass(self):
        self.assertEqual(self.check(), common.sha256_file(self.archive))

    def test_a_checksum_signed_by_another_key_is_refused(self):
        self.sign(self.sums, 'other')
        with self.assertRaisesRegex(common.ReplayError, 'SHA256SUMS does not verify'):
            self.check()

    def test_an_archive_signed_by_another_key_is_refused(self):
        self.sign(self.archive, 'other')
        with self.assertRaisesRegex(common.ReplayError, 'crt-cli.tar.xz does not verify'):
            self.check()

    def test_a_changed_archive_is_refused_even_when_its_signature_was_remade(self):
        # The archive and its own signature agree, but the signed checksum list names the original bytes.
        self.archive.write_bytes(self.archive.read_bytes() + b'x')
        self.sign(self.archive, 'good')
        with self.assertRaisesRegex(common.ReplayError, 'signed checksum file lists'):
            self.check()

    def test_a_checksum_file_without_the_archive_is_refused(self):
        self.write_sums({'something-else.tar.xz': '0' * 64})
        self.sign(self.sums, 'good')
        with self.assertRaisesRegex(common.ReplayError, 'does not list'):
            self.check()

    def test_missing_files_are_refused_by_name(self):
        (self.release / 'crt-cli.tar.xz.sig').unlink()
        with self.assertRaisesRegex(common.ReplayError, 'release file is missing: crt-cli.tar.xz.sig'):
            self.check()

    def test_malformed_and_duplicate_checksum_lines_are_refused(self):
        with self.assertRaisesRegex(common.ReplayError, 'malformed'):
            common.parse_sums('not a checksum line\n')
        with self.assertRaisesRegex(common.ReplayError, 'duplicate'):
            common.parse_sums(('a' * 64) + '  x\n' + ('b' * 64) + '  x\n')
        with self.assertRaisesRegex(common.ReplayError, 'empty'):
            common.parse_sums('')


class ToolAndNameTest(unittest.TestCase):
    def test_llvm_tools_name_a_missing_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            suffix = '.exe' if os.name == 'nt' else ''
            for name in ('clang', 'clang++', 'ld.lld'):
                (Path(tmp) / (name + suffix)).write_text('')
            with self.assertRaisesRegex(common.ReplayError, 'llvm-ar'):
                common.llvm_tools(tmp)

    def test_an_explicit_tool_must_be_an_executable_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            plain = Path(tmp) / 'tool'
            plain.write_text('')
            with self.assertRaisesRegex(common.ReplayError, 'not an executable file'):
                common.find_tool('tool', plain)
        with self.assertRaisesRegex(common.ReplayError, 'was not found'):
            common.find_tool('definitely-not-a-real-tool-name')

    def test_release_tags_follow_the_published_form(self):
        self.assertEqual(common.release_tag('linux-arm64'), 'v0.5.0+linux.arm64')
        self.assertEqual(common.release_tag('linux-x64'), 'v0.5.0+linux.x64')
        self.assertEqual(common.release_tag('win-x64'), 'v0.5.0+windows.x64')
        self.assertEqual(common.release_tag('win-arm64'), 'v0.5.0+windows.arm64')

    def test_the_windows_host_is_known_and_its_release_assets_are_named_like_the_published_ones(self):
        self.assertEqual(common.HOSTS['win-x64']['asset_machine'], 'windows-x86_64')
        self.assertEqual(common.HOSTS['win-arm64']['asset_machine'], 'windows-aarch64')
        self.assertEqual(common.HOSTS['win-arm64']['machine'], 'arm64')
        env = common.child_env(Path('home'))
        if os.name == 'nt':
            self.assertEqual(env['PATH'], '')
            self.assertIn('SystemRoot', env)
        else:
            self.assertEqual(env['PATH'], '/nonexistent')

    def test_the_committed_pins_carry_everything_prepare_reads(self):
        for host in common.HOSTS:
            ci, host_tools, zlib, key, spki = common.pins(host)
            self.assertTrue(key.is_file(), key)
            self.assertEqual(common.spki_sha256(key), spki)
            for field in ('release_base', 'version', 'manifest', 'archive', 'contract', 'contract_sha256', 'content_sha256'):
                self.assertIn(field, ci['sdk'])
            self.assertTrue(host_tools and all(host_tools.get(f) for f in ('url', 'name', 'sha256', 'size', 'manifest_sha256', 'signature')), host)
            self.assertTrue(all(zlib.get(f) for f in ('url', 'name', 'sha256', 'size')))

    def test_the_network_control_address_is_not_a_real_host(self):
        # RFC 5737 TEST-NET-1: reserved for documentation, never routed on the public Internet.
        self.assertEqual(common.NETWORK_CONTROL_ADDRESS[0].split('.')[:2], ['192', '0'])


if __name__ == '__main__':
    unittest.main()
