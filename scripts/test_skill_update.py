"""Exercise copied/ZIP installations in temporary folders, without network or Git."""
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import URLError
from zipfile import ZipFile

import update_skill as u


def manifest(version, files):
    return dict(version=version, changes=['demo'],
                files={k: sha256(v).hexdigest() for k, v in files.items()})


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'academic-ppt'
        self.state = Path(tmp.name) / 'state'
        old = {'SKILL.md': b'old', 'scripts/check_skill.py': b'pass',
               'scripts/update_skill.py': b'pass', 'references/old.md': b'old'}
        self.new = {'SKILL.md': b'new', 'scripts/update_skill.py': b'pass',
                    'references/new.md': b'new',
                    'scripts/check_skill.py': (b'from pathlib import Path\n'
                        b'assert (Path(__file__).resolve().parents[1]/"SKILL.md").read_bytes()==b"new"\n')}
        old['scripts/academic_deck.py'] = self.new['scripts/academic_deck.py'] = b'pass'
        self.release = manifest('1.1.0', self.new)
        for name, data in {**old, 'release.json': json.dumps(manifest('1.0.0', old)).encode(),
                           'assets/private.png': b'private'}.items():
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        for mock in (patch.dict(os.environ),
                     patch.object(u, 'remote_manifest', return_value=self.release),
                     patch.object(u, 'download_zip', side_effect=self.archive)):
            mock.start()
            self.addCleanup(mock.stop)
        os.environ.pop('ACADEMIC_PPT_OFFLINE', None)

    def archive(self, path):
        with ZipFile(path, 'w') as z:
            for name, data in {**self.new, 'release.json': json.dumps(self.release)}.items():
                z.writestr('academic-ppt-main/' + name, data)

    def status(self, action='run', mode=None):
        return u.run(self.root, self.state, action, mode)['status']

    def files(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes()
                for p in self.root.rglob('*') if p.is_file()}

    def assert_protected(self):
        before = self.files()
        self.assertIn(self.status('apply'), ('blocked', 'error'))
        self.assertEqual(before, self.files())

    def test_notify_daily_then_apply(self):
        before = self.files()
        self.assertEqual(self.status(), 'available')
        self.assertEqual(self.status(), 'cached')
        u.remote_manifest.assert_called_once()
        u.download_zip.assert_not_called()
        self.assertEqual(before, self.files())
        self.assertEqual(self.status('apply'), 'updated')
        self.assertEqual(self.status('check'), 'current')

    def test_switch_mode_keeps_todays_check(self):
        self.assertEqual(self.status(), 'available')
        for mode in ('notify', 'pinned', 'auto'):
            self.assertEqual(self.status('mode', mode), 'configured')
        self.assertEqual(self.status(), 'cached')
        u.remote_manifest.assert_called_once()
        self.assertEqual(self.status('apply'), 'updated')

    def test_broken_planner_entry(self):
        self.new['scripts/academic_deck.py'] = b'raise ImportError("unavailable")'
        self.release.update(manifest('1.1.0', self.new))
        self.assert_protected()

    def test_auto_updates_only_managed_files(self):
        self.assertEqual(self.status('mode', 'auto'), 'configured')
        self.assertEqual(self.status(), 'updated')
        installed = self.files()
        self.assertEqual(json.loads(installed.pop('release.json')), self.release)
        self.assertEqual(installed, {**self.new, 'assets/private.png': b'private'})

    def test_pinned_does_not_probe(self):
        self.status('mode', 'pinned')
        self.assertEqual(self.status(), 'pinned')
        self.assertEqual(self.status('apply'), 'pinned')
        u.remote_manifest.assert_not_called()
        u.download_zip.assert_not_called()

    def test_unreachable(self):
        before = self.files()
        u.remote_manifest.side_effect = URLError('offline')
        self.assertEqual(self.status(), 'offline')
        self.assertEqual(self.status(), 'cached')
        u.remote_manifest.assert_called_once()
        self.assertEqual(before, self.files())
        u.download_zip.assert_not_called()

    def test_offline_and_busy_skip_download(self):
        with patch.dict(os.environ, ACADEMIC_PPT_OFFLINE='1'):
            self.assertEqual(self.status(), 'offline')
        with u.exclusive(self.state):
            self.assertEqual(self.status(), 'busy')
        u.remote_manifest.assert_not_called()

    def test_rollback_on_last_write_failure(self):
        replace = u.replace_file
        attempts = []

        def fail_manifest(source, dest):
            if dest == self.root / 'release.json':
                attempts.append((self.root / 'SKILL.md').read_bytes())
                raise PermissionError('locked')
            replace(source, dest)

        with patch.object(u, 'replace_file', side_effect=fail_manifest):
            self.assert_protected()
        self.assertEqual(attempts, [b'new'])
        self.assertEqual(self.status('apply'), 'updated')

    def test_user_edit(self):
        (self.root / 'SKILL.md').write_bytes(b'user')
        self.assert_protected()

    def test_new_path_already_occupied(self):
        (self.root / 'references/new.md').write_bytes(b'user')
        self.assert_protected()

    def test_reject_failed_candidate_check(self):
        self.new['scripts/check_skill.py'] = b'raise SystemExit(1)'
        self.release.update(manifest('1.1.0', self.new))
        self.assert_protected()
        u.download_zip.assert_called_once()

    def test_damaged_package(self):
        self.new['SKILL.md'] = b'corrupt'
        self.assert_protected()
        del self.new['SKILL.md']
        self.assert_protected()

    def test_unsafe_names(self):
        for name in ('../outside.md', 'scripts\\bad.md', 'skill.md'):
            with self.subTest(name=name):
                self.new[name] = b'x'
                self.release.update(manifest('1.1.0', self.new))
                self.assert_protected()
                self.assertFalse((self.root.parent / 'outside.md').exists())
                del self.new[name]


if __name__ == '__main__':
    unittest.main()
