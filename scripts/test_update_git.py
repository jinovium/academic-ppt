"""Exercise Git fast-forward and refusal paths on local, disposable repos."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import update_skill as u


@unittest.skipUnless(shutil.which('git'), 'requires git')
class GitUpdates(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.server = Path(tmp.name).resolve()/'upstream'
        self.work = self.server.parent/'install'
        self.state = self.work.parent/'state'
        self.server.mkdir()
        u.git(self.server, 'init', '-q', '-b', 'main')
        (self.server/'scripts').mkdir()
        (self.server/'scripts/update_skill.py').write_text('pass')
        (self.server/'scripts/academic_deck.py').write_text('pass')
        (self.server/'scripts/check_skill.py').write_text('pass')
        (self.server/'.gitignore').write_text('*.png\n')
        (self.server/'SKILL.md').write_text('old')
        self.commit('1.0.0')
        u.git(self.server, 'clone', '-q', '--no-local', str(self.server), str(self.work))
        u.git(self.work, 'remote', 'set-url', 'origin', u.ORIGIN)
        self.start = u.git(self.work, 'rev-parse', 'HEAD')
        (self.work/'private.png').write_bytes(b'preserve')
        # Replace only the transport. No connections to real GitHub.
        original = u.git

        def local(root, *args):
            if args[0] == 'fetch':
                self.assertEqual(args[-2], u.ORIGIN)
                args = (*args[:-2], str(self.server), args[-1])
            return original(root, *args)
        for mocked in (patch.object(u, 'git', side_effect=local),
                       patch.object(u, 'remote_manifest', side_effect=lambda: u.read_json(self.server/u.MANIFEST)),
                       patch.dict(u.os.environ, ACADEMIC_PPT_OFFLINE='0', GIT_ALLOW_PROTOCOL='file')):
            mocked.start()
            self.addCleanup(mocked.stop)
        (self.server/'SKILL.md').write_text('new')

    def commit(self, version):
        u.git(self.server, 'add', '.')
        u.prepare_release(self.server, version, ['demo'])
        u.git(self.server, 'add', u.MANIFEST)
        self.save(self.server)

    def save(self, root):
        u.git(root, '-c', 'user.name=Test', '-c', 'user.email=test@example.org',
              'commit', '--no-gpg-sign', '-qm', 'test')

    def protected(self):
        result = u.run(self.work, self.state, 'apply')
        self.assertEqual(result['status'], 'blocked', result)
        self.assertEqual(u.git(self.work, 'rev-parse', 'HEAD'), self.start)
        self.assertEqual((self.work/'private.png').read_bytes(), b'preserve')

    def test_fast_forward(self):
        self.commit('1.1.0')
        u.run(self.work, self.state, 'mode', 'auto')
        result = u.run(self.work, self.state)
        self.assertEqual(result['status'], 'updated', result)
        self.assertEqual(u.git(self.work, 'rev-parse', 'HEAD'), u.git(self.server, 'rev-parse', 'HEAD'))
        self.assertEqual((self.work/'SKILL.md').read_text(), 'new')
        self.assertEqual((self.work/'private.png').read_bytes(), b'preserve')

    def test_wrong_origin_branch_or_local_changes(self):
        self.commit('1.1.0')
        u.git(self.work, 'remote', 'set-url', 'origin', 'https://example.org/fork.git')
        self.protected()
        u.git(self.work, 'remote', 'set-url', 'origin', u.ORIGIN)
        u.git(self.work, 'checkout', '-qb', 'other')
        self.protected()
        u.git(self.work, 'checkout', '-q', 'main')
        (self.work/'SKILL.md').write_text('private')
        self.protected()
        self.assertEqual((self.work/'SKILL.md').read_text(), 'private')

    def test_diverged(self):
        self.commit('1.1.0')
        (self.work/'user.txt').write_text('local')
        u.git(self.work, 'add', 'user.txt')
        self.save(self.work)
        self.start = u.git(self.work, 'rev-parse', 'HEAD')
        self.protected()
        self.assertEqual((self.work/'user.txt').read_text(), 'local')

    def test_ignored_file_collision(self):
        (self.server/'private.png').write_bytes(b'upstream')
        u.git(self.server, 'add', '-f', 'private.png')
        self.commit('1.1.0')
        self.protected()

    def test_bad_candidate(self):
        (self.server/'scripts/check_skill.py').write_text('raise SystemExit(1)')
        self.commit('1.1.0')
        self.protected()


if __name__ == '__main__':
    unittest.main()
