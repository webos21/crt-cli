"""Release naming, checksum and commit rules: a mistake here would publish the wrong bytes under the wrong name."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ci_release import (FULL_SDK_PINS, ReleaseError, WINDOWS_REPLAY_CASES, WINDOWS_REPLAY_GROUPS, command_package, command_stage,
                        command_verify, locate_executable, locate_sdk, names, parse_sums,
                        production_sdk_publisher, render_notes, require_artifact_match, require_commit, ROOT, sums_line,
                        production_package_identity, verify_full_replay, verify_port_replay, verify_windows_replay, windows_image_identity)
from replay_lifecycle_common import pins
from replay_port_candidate_common import REJECTIONS, TARGETS, ZLIB_IMPORTS
from replay_port_candidate_windows import ZLIB_DLL, parse_pe


class StageReceiptTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        notes = root / 'notes.md'
        notes.write_text('Release {{ARCHIVE_SHA256}}\n')
        self.args = SimpleNamespace(host='linux-x64', date='20261118', serial=1, commit='a' * 40,
                                    repo='owner/crt-cli', notes_file=notes, release_dir=root, work=root / 'draft',
                                    verification=root / 'verify.json', receipt=root / 'receipt.json', dry_run=True,
                                    production=False)
        self.write_verified_payload()

    def write_verified_payload(self):
        root = self.args.release_dir
        name = names(self.args.host, self.args.date, self.args.serial, production=self.args.production)
        self.archive = root / name['archive']
        self.archive.write_bytes(b'CLI package')
        self.sums = root / name['sums']
        digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.sums.write_text(sums_line(self.archive.name, digest), encoding='ascii')
        self.args.verification.write_text(json.dumps({'host': self.args.host, 'tag': name['tag'], 'archive_sha256': digest,
                                                      'sums_sha256': hashlib.sha256(self.sums.read_bytes()).hexdigest(),
                                                      'executable_version': 'crt-cli ' + name['version'],
                                                      'sdk_acquisition': {'publisher_authentication': 'signature_verified'}}))

    @patch('ci_release.release_signing.stage')
    @patch('ci_release.gh', return_value=SimpleNamespace(returncode=1))
    def test_stage_uploads_only_the_independently_verified_public_files(self, _gh, stage):
        command_stage(self.args)
        self.assertEqual(stage.call_args.args[5], [self.archive, self.sums])
        self.assertIs(stage.call_args.args[-1], True)
        self.assertIs(stage.call_args.kwargs['prerelease'], True)

    @patch('ci_release.release_signing.stage')
    @patch('ci_release.gh', return_value=SimpleNamespace(returncode=1))
    def test_production_stage_uses_the_verified_host_tag_and_full_release(self, _gh, stage):
        self.args.date = None
        self.args.production = True
        self.write_verified_payload()
        receipt, result = self.production_port_receipt()
        self.args.verification.write_text(json.dumps(receipt), encoding='utf-8')
        with self.assertRaisesRegex(ReleaseError, 'port replay'):
            command_stage(self.args)
        stage.assert_not_called()
        receipt['port'] = result
        self.args.verification.write_text(json.dumps(receipt), encoding='utf-8')
        with self.assertRaisesRegex(ReleaseError, 'Full SDK replay'):
            command_stage(self.args)
        stage.assert_not_called()
        receipt['full_sdk'] = full_result(self.args.host)
        self.args.verification.write_text(json.dumps(receipt), encoding='utf-8')
        command_stage(self.args)
        self.assertEqual(stage.call_args.args[1], 'v0.7.0+linux.x64')
        self.assertEqual(stage.call_args.args[5], [self.archive, self.sums])
        self.assertIs(stage.call_args.kwargs['prerelease'], False)

    @patch('ci_release.release_signing.stage')
    def test_production_stage_requires_sdk_publisher_authentication(self, stage):
        self.args.date = None
        self.args.production = True
        self.write_verified_payload()
        receipt = json.loads(self.args.verification.read_text())
        receipt.pop('sdk_acquisition')
        self.args.verification.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ReleaseError, 'verified SDK signature'):
            command_stage(self.args)
        stage.assert_not_called()

    @patch('ci_release.release_signing.stage')
    def test_regenerated_checksum_cannot_substitute_an_unverified_archive(self, stage):
        self.archive.write_bytes(b'changed CLI package')
        digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.sums.write_text(sums_line(self.archive.name, digest), encoding='ascii')
        with self.assertRaisesRegex(ReleaseError, 'independent verification receipt'):
            command_stage(self.args)
        stage.assert_not_called()

    @patch('ci_release.release_signing.stage')
    def test_windows_production_stage_requires_the_exact_package_replay(self, stage):
        self.args.host = 'win-x64'
        self.args.date = None
        self.args.production = True
        self.write_verified_payload()
        with self.assertRaisesRegex(ReleaseError, 'full Windows package cancellation and zlib replay'):
            command_stage(self.args)
        stage.assert_not_called()

    @patch('ci_release.release_signing.stage')
    @patch('ci_release.gh', return_value=SimpleNamespace(returncode=1))
    def test_windows_production_stage_requires_complete_port_receipt(self, _gh, stage):
        self.args.host, self.args.date, self.args.production = 'win-x64', None, True
        self.write_verified_payload()
        receipt, result = self.production_port_receipt()
        receipt['windows_replay'] = {**result, 'passed_cases': WINDOWS_REPLAY_CASES, 'results_sha256': 'e' * 64}
        self.args.verification.write_text(json.dumps(receipt), encoding='utf-8')
        with self.assertRaisesRegex(ReleaseError, 'port replay'):
            command_stage(self.args)
        stage.assert_not_called()
        receipt['windows_port'] = result
        receipt['full_sdk'] = full_result(self.args.host)
        self.args.verification.write_text(json.dumps(receipt), encoding='utf-8')
        command_stage(self.args)
        stage.assert_called_once()

    def production_port_receipt(self):
        receipt = json.loads(self.args.verification.read_bytes())
        result = port_result(self.args.host)
        n = names(self.args.host, None, 1, production=True)
        (self.args.release_dir / 'release.json').write_text(json.dumps({
            'host': self.args.host, 'names': n, 'commit': self.args.commit,
            'archive_sha256': receipt['archive_sha256'], 'archive_bytes': self.archive.stat().st_size,
            'executable_sha256': result['executable_sha256'],
            'sdk': {'content_sha256': result['sdk_content_sha256'], 'publisher_authentication': 'signature_verified'},
        }), encoding='utf-8')
        return receipt, result


def port_result(host):
    ci, host_tools, zlib, _, _ = pins(host)
    import_name = ZLIB_IMPORTS[TARGETS[host]['os']]
    return {'format': 1, 'host': host, 'executable_sha256': 'a' * 64, 'sdk_content_sha256': ci['sdk']['content_sha256'],
            'host_tools_manifest_sha256': host_tools['manifest_sha256'], 'zlib_source_sha256': zlib['sha256'],
            'zlib_version': '1.4', 'build_key': 'b' * 64, 'recipe_sha256': 'c' * 64, 'item_manifest_sha256': 'd' * 64,
            'compiler_sha256': '2' * 64,
            'inventory_entries': 10, 'warm_reuse': True, 'unchanged_inventory': True, 'rejections': sorted(REJECTIONS),
            'tests': [{'name': 'roundtrip-' + linkage, 'passed': True, 'actual': 'version=1.4'}
                      for linkage in ('static', 'shared')],
            'consumers': {'static': {'executable_sha256': 'e' * 64, 'imports': [], 'closure': {}, 'roundtrip': True},
                          'shared': {'executable_sha256': 'f' * 64, 'imports': [import_name],
                                     'closure': {import_name: '1' * 64}, 'roundtrip': True}}}


def full_result(host):
    slot = json.loads(FULL_SDK_PINS.read_text(encoding='utf-8'))['hosts'][host]
    apps = {name: {'selection': {'profile': profile, 'sdk_content_sha256': slot['content_sha256']}, 'warm': {'executed': 0}}
            for name, profile in (('dev', 'dev'), ('ui', 'full'), ('web', 'full'))}
    return {'result': 'pass', 'host': host, 'executable_sha256': 'a' * 64, 'full': slot, 'apps': apps}


class FullReceiptTest(unittest.TestCase):
    def test_rejects_incomplete_or_mismatched_full_evidence(self):
        good = full_result('linux-x64')
        verify_full_replay(good, 'linux-x64', 'a' * 64)
        dev, ui, web = (good['apps'][name] for name in ('dev', 'ui', 'web'))
        for field, value in (('result', 'fail'), ('host', 'win-x64'), ('executable_sha256', 'b' * 64),
                             ('full', full_result('linux-arm64')['full']), ('apps', {'dev': dev, 'ui': ui}),
                             ('apps', {**good['apps'], 'web': {**web, 'warm': {'executed': 1}}}),
                             ('apps', {**good['apps'], 'ui': {**ui, 'selection': dev['selection']}})):
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ReleaseError, 'Full SDK'):
                verify_full_replay({**good, field: value}, 'linux-x64', 'a' * 64)


class PortReceiptTest(unittest.TestCase):
    def test_rejects_incomplete_or_mismatched_port_evidence(self):
        for host in TARGETS:
            result = port_result(host)
            expected = (host, result['executable_sha256'], result['sdk_content_sha256'])
            verify_port_replay(result, *expected)
            for field, value in [('host', 'foreign'), ('executable_sha256', '0' * 64), ('rejections', []),
                                 ('host_tools_manifest_sha256', '0' * 64), ('zlib_source_sha256', '0' * 64),
                                 ('warm_reuse', False), ('unchanged_inventory', False), ('inventory_entries', 0),
                                 ('tests', result['tests'][:1]), ('consumers', {'static': result['consumers']['static']}),
                                 ('consumers', {**result['consumers'], 'shared': {**result['consumers']['shared'], 'closure': {}}})]:
                with self.subTest(host=host, field=field, value=value), self.assertRaises(ReleaseError):
                    verify_port_replay({**result, field: value}, *expected)

    def test_pe_parser_reads_non_dll_import_names_and_checks_machine_and_kind(self):
        image = ('  Machine: IMAGE_FILE_MACHINE_ARM64 (0xAA64)\n    IMAGE_FILE_EXECUTABLE_IMAGE (0x2)\n'
                 'Import {\n  Name: libz.so.1.4\n}\nDelayImport {\n  Name: KERNEL32.dll\n}\n')
        self.assertEqual(parse_pe(image, 'win-arm64', dll=False), ['kernel32.dll', ZLIB_DLL])
        with self.assertRaisesRegex(ValueError, 'native PE'):
            parse_pe(image, 'win-x64', dll=False)
        with self.assertRaisesRegex(ValueError, 'IMAGE_FILE_DLL'):
            parse_pe(image, 'win-arm64', dll=True)
        self.assertEqual(parse_pe(image + '    IMAGE_FILE_DLL (0x2000)\n', 'win-arm64', dll=True), ['kernel32.dll', ZLIB_DLL])


class NativeRunnerTest(unittest.TestCase):
    def test_macos_release_rejects_a_linux_runner_before_using_artifacts(self):
        with patch('ci_release.host_key', return_value='linux-arm64'):
            for command in (command_package, command_verify):
                with self.subTest(command=command.__name__):
                    with self.assertRaisesRegex(ReleaseError, 'macos-arm64 requires a native runner, found linux-arm64'):
                        command(SimpleNamespace(host='macos-arm64'))

    def test_windows_release_rejects_a_linux_runner(self):
        with patch('ci_release.host_key', return_value='linux-x64'):
            for command in (command_package, command_verify):
                with self.subTest(command=command.__name__):
                    with self.assertRaisesRegex(ReleaseError, 'win-x64 requires a native runner, found linux-x64'):
                        command(SimpleNamespace(host='win-x64'))


class WindowsPackageReplayTest(unittest.TestCase):
    def test_windows_package_receipt_rejects_foreign_host_and_bad_executable_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'candidate.tar.xz'
            archive.write_bytes(b'candidate')
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            n = names('win-arm64', None, 2, production=True)
            sdk = {'content_sha256': 'b' * 64, 'publisher_authentication': 'signature_verified'}
            package = {'host': 'win-arm64', 'commit': 'a' * 40, 'names': n, 'archive_sha256': digest,
                       'archive_bytes': archive.stat().st_size, 'executable_sha256': 'c' * 64, 'sdk': sdk}
            expected = {'host': 'win-arm64', 'commit': 'a' * 40, 'names': n, 'archive': archive, 'digest': digest, 'sdk': sdk}
            self.assertEqual(production_package_identity(package, **expected), 'c' * 64)
            for field, value in [('host', 'win-x64'), ('commit', 'b' * 40), ('executable_sha256', ''),
                                 ('archive_sha256', 'd' * 64), ('sdk', {})]:
                with self.subTest(field=field), self.assertRaises(ReleaseError):
                    production_package_identity({**package, field: value}, **expected)

    def test_replay_requires_correct_artifact_complete_cases_and_zlib_version(self):
        cases = ['console Ctrl-C: shell reruns', 'console Ctrl-C: application reruns with the same lock']
        for phase in ('configure', 'make'):
            cases.extend('port build zlib canceled during ' + phase + ': ' + ending
                         for ending in ('the rerun publishes into the store', 'port verify passes',
                                        'the warm build verifies and reuses the same item'))
        cases.extend('other case %d' % i for i in range(WINDOWS_REPLAY_CASES - len(cases)))
        records = [{'case': case, 'ok': True} for case in cases]
        result = {'cli': 'packaged.exe', 'sdk': 'signed-sdk', 'zlib_version': '1.4', 'groups': WINDOWS_REPLAY_GROUPS,
                  'cases': records, 'passed': True}
        verify_windows_replay(result, Path('packaged.exe'), 'signed-sdk')
        for field, value in [('cli', 'some-other.exe'), ('sdk', 'different-sdk'), ('zlib_version', '1.3.1'),
                             ('groups', ['port']), ('cases', records[1:]), ('cases', records[1:] + [records[1]]),
                             ('cases', [{**records[0], 'ok': False}, *records[1:]]), ('passed', False)]:
            with self.subTest(field=field), self.assertRaises(ReleaseError):
                verify_windows_replay({**result, field: value}, Path('packaged.exe'), 'signed-sdk')


class WindowsImageIdentityTest(unittest.TestCase):
    ALLOWED = ['kernel32.dll', 'api-ms-win-core-synch-l1-2-0.dll']
    AMD64 = '  Machine: IMAGE_FILE_MACHINE_AMD64 (0x8664)\n'
    ARM64 = '  Machine: IMAGE_FILE_MACHINE_ARM64 (0xAA64)\n'
    IMPORTS = 'Import {\n  Name: KERNEL32.dll\n}\nImport {\n  Name: api-ms-win-core-synch-l1-2-0.dll\n}\n'

    def test_x64_with_windows_imports(self):
        self.assertEqual(windows_image_identity(self.AMD64 + self.IMPORTS, self.ALLOWED),
                         {'machine': '0x8664', 'imports': sorted(self.ALLOWED)})

    def test_arm64_with_windows_imports(self):
        self.assertEqual(windows_image_identity(self.ARM64 + self.IMPORTS, self.ALLOWED, 'win-arm64'),
                         {'machine': '0xAA64', 'imports': sorted(self.ALLOWED)})

    def test_each_windows_host_refuses_the_other_architecture(self):
        with self.assertRaisesRegex(ReleaseError, 'expected an x64 PE'):
            windows_image_identity(self.ARM64 + self.IMPORTS, self.ALLOWED)
        with self.assertRaisesRegex(ReleaseError, 'expected an ARM64 PE'):
            windows_image_identity(self.AMD64 + self.IMPORTS, self.ALLOWED, 'win-arm64')

    def test_missing_or_extra_imports_are_refused(self):
        for imports in ('', self.IMPORTS + 'Import {\n  Name: ucrtbase.dll\n}\n'):
            with self.subTest(imports=imports), self.assertRaisesRegex(ReleaseError, 'unexpected Windows PE imports'):
                windows_image_identity(self.AMD64 + imports, self.ALLOWED)


class NamesTest(unittest.TestCase):
    def test_production_uses_a_host_tag_and_stable_machine_archive(self):
        linux = names('linux-x64', None, 1, production=True)
        self.assertEqual(linux['tag'], 'v0.7.0+linux.x64')
        self.assertEqual(linux['archive'], 'crt-cli-0.7.0-linux-x86_64.tar.xz')
        windows = names('win-arm64', '', 2, production=True)
        self.assertEqual(windows['tag'], 'v0.7.0+windows.arm64.2')
        self.assertEqual(windows['archive'], 'crt-cli-0.7.0-windows-aarch64.tar.xz')

    def test_production_rejects_a_preview_date(self):
        with self.assertRaisesRegex(ReleaseError, 'do not take a Preview date'):
            names('linux-x64', '20261111', 1, production=True)

    def test_reproduces_the_published_linux_aarch64_release(self):
        n = names('linux-arm64', '20261111', 1)
        self.assertEqual(n['tag'], 'v0.1.0-preview.20261111.linux-arm64.1')
        self.assertEqual(n['archive'], 'crt-cli-0.1.0-dev-linux-aarch64-preview.20261111.1.tar.xz')
        self.assertEqual(n['sums'], 'SHA256SUMS-linux-aarch64')
        self.assertEqual(n['title'], 'crt-cli Preview 20261111 (Linux aarch64)')

    def test_reproduces_the_other_published_releases(self):
        self.assertEqual(names('linux-x64', '20261110', 1)['tag'], 'v0.1.0-preview.20261110.linux-x86_64.1')
        self.assertEqual(names('linux-x64', '20261110', 1)['archive'], 'crt-cli-0.1.0-dev-linux-x86_64-preview.20261110.1.tar.xz')
        self.assertEqual(names('macos-arm64', '20261110', 1)['tag'], 'v0.1.0-preview.20261110.macos-arm64.1')
        self.assertEqual(names('macos-arm64', '20261110', 1)['archive'], 'crt-cli-0.1.0-dev-macos-aarch64-preview.20261110.1.tar.xz')
        self.assertEqual(names('win-x64', '20261110', 1)['tag'], 'v0.1.0-preview.20261110.windows-x86_64.1')
        self.assertEqual(names('win-x64', '20261110', 1)['sums'], 'SHA256SUMS-windows-x86_64')

    def test_windows_arm64_names_follow_the_other_arm_hosts(self):
        # The tag carries OS-arch as the linux-arm64 and macos-arm64 tags do; the asset and checksum file carry the machine name.
        n = names('win-arm64', '20261118', 1)
        self.assertEqual(n['tag'], 'v0.1.0-preview.20261118.windows-arm64.1')
        self.assertEqual(n['archive'], 'crt-cli-0.1.0-dev-windows-aarch64-preview.20261118.1.tar.xz')
        self.assertEqual(n['sums'], 'SHA256SUMS-windows-aarch64')
        self.assertEqual(n['title'], 'crt-cli Preview 20261118 (Windows aarch64)')

    def test_bad_inputs_are_refused(self):
        for args in [('freebsd', '20261111', 1), ('linux-x64', '2026-11-11', 1), ('linux-x64', '20261111', 0), ('linux-x64', '20261111', '1')]:
            with self.subTest(args=args), self.assertRaises(ReleaseError):
                names(*args)


class CommitTest(unittest.TestCase):
    def test_only_a_full_lowercase_sha_is_a_commit(self):
        self.assertEqual(require_commit('6a008856d4a92fafbea1221b0f6c88a4559ccc29'), '6a008856d4a92fafbea1221b0f6c88a4559ccc29')
        for bad in ['main', 'v0.1.0', '6a00885', '6A008856D4A92FAFBEA1221B0F6C88A4559CCC29', '', None, '6a008856d4a92fafbea1221b0f6c88a4559ccc2']:
            with self.subTest(bad=bad), self.assertRaises(ReleaseError):
                require_commit(bad)


class ProductionSdkPinTest(unittest.TestCase):
    def setUp(self):
        self.pins = json.loads((ROOT / '.github/ci/pins.json').read_text(encoding='utf-8'))

    def test_signed_native_production_pin(self):
        self.assertTrue(production_sdk_publisher('linux-x64', self.pins['hosts']['linux-x64'], self.pins['publisher']))

    def test_wrong_host_tag_is_refused(self):
        with self.assertRaisesRegex(ReleaseError, 'signed production SDK pin'):
            production_sdk_publisher('win-x64', self.pins['hosts']['linux-x64'], self.pins['publisher'])


class ChecksumTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.archive = self.dir / 'a.tar.xz'
        self.archive.write_bytes(b'payload')
        self.digest = hashlib.sha256(b'payload').hexdigest()

    def tearDown(self):
        self.tmp.cleanup()

    def test_matching_archive_passes(self):
        self.assertEqual(require_artifact_match(self.archive, sums_line('a.tar.xz', self.digest), 'a.tar.xz'), self.digest)

    def test_changed_bytes_are_refused(self):
        self.archive.write_bytes(b'payloaX')
        with self.assertRaisesRegex(ReleaseError, 'differs'):
            require_artifact_match(self.archive, sums_line('a.tar.xz', self.digest), 'a.tar.xz')

    def test_wrong_name_extra_entry_malformed_and_empty_are_refused(self):
        with self.assertRaisesRegex(ReleaseError, 'exactly'):
            require_artifact_match(self.archive, sums_line('b.tar.xz', self.digest), 'a.tar.xz')
        two = sums_line('a.tar.xz', self.digest) + sums_line('b.tar.xz', self.digest)
        with self.assertRaisesRegex(ReleaseError, 'exactly'):
            require_artifact_match(self.archive, two, 'a.tar.xz')
        with self.assertRaisesRegex(ReleaseError, 'malformed'):
            parse_sums('not a checksum line\n')
        with self.assertRaisesRegex(ReleaseError, 'empty'):
            parse_sums('')
        with self.assertRaisesRegex(ReleaseError, 'duplicate'):
            parse_sums(sums_line('a.tar.xz', self.digest) * 2)
        with self.assertRaisesRegex(ReleaseError, 'lowercase'):
            sums_line('a.tar.xz', self.digest.upper())


class LocateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_executable_is_found_by_digest_not_by_name(self):
        (self.dir / 'crt-cli-host').write_bytes(b'binary')
        (self.dir / 'other').write_bytes(b'something else')
        (self.dir / 'SHA256SUMS-host').write_text('x')
        (self.dir / 'ci-summary.json').write_text('{}')
        self.assertEqual(locate_executable(self.dir, hashlib.sha256(b'binary').hexdigest()).name, 'crt-cli-host')

    def test_zero_or_two_matching_executables_are_refused(self):
        (self.dir / 'a').write_bytes(b'same')
        with self.assertRaisesRegex(ReleaseError, 'found 0'):
            locate_executable(self.dir, '0' * 64)
        (self.dir / 'b').write_bytes(b'same')
        with self.assertRaisesRegex(ReleaseError, 'found 2'):
            locate_executable(self.dir, hashlib.sha256(b'same').hexdigest())

    def test_sdk_is_the_directory_the_summary_names(self):
        sdk = {'version': 'v0.0.1-x', 'content_sha256': 'cd2ab657615c0fa52a1804f301a57dfa21b1067e3e5ed5a9f9a07d86ae050cc6'}
        (self.dir / 'v0.0.1-x-cd2ab657615c/share/licenses').mkdir(parents=True)
        (self.dir / 'v0.0.1-x-cd2ab657615c/manifest.json').write_text('{}')
        self.assertEqual(locate_sdk(self.dir, sdk).name, 'v0.0.1-x-cd2ab657615c')
        with self.assertRaisesRegex(ReleaseError, 'not where'):
            locate_sdk(self.dir, dict(sdk, content_sha256='f' * 64))


class NotesTest(unittest.TestCase):
    ARGS = dict(digest='a' * 64, size=5036544, commit='6a008856d4a92fafbea1221b0f6c88a4559ccc29', tag='v0.1.0-preview.20261111.linux-arm64.1')

    def test_tokens_are_filled_and_other_text_is_untouched(self):
        text = render_notes('Built from `{{COMMIT}}`, tag {{TAG}}.\nSHA {{ARCHIVE_SHA256}} ({{ARCHIVE_BYTES}} bytes). {braces} stay.\n', **self.ARGS)
        self.assertEqual(text, 'Built from `6a00885`, tag v0.1.0-preview.20261111.linux-arm64.1.\nSHA ' + 'a' * 64 + ' (5,036,544 bytes). {braces} stay.\n')

    def test_a_template_without_the_digest_token_is_refused(self):
        with self.assertRaisesRegex(ReleaseError, 'must contain'):
            render_notes('no digest token here', **self.ARGS)

    def test_an_unknown_token_is_refused_not_published(self):
        with self.assertRaisesRegex(ReleaseError, 'unknown notes token'):
            render_notes('{{ARCHIVE_SHA256}} and {{TYPO_TOKEN}}', **self.ARGS)

    def test_a_digest_typed_by_hand_does_not_substitute_for_the_token(self):
        with self.assertRaisesRegex(ReleaseError, 'must contain'):
            render_notes('SHA ' + 'a' * 64, **self.ARGS)


if __name__ == '__main__':
    unittest.main()
