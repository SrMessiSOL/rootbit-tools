from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from rb import project

CLI = Path(__file__).resolve().parents[1] / 'rootbit.py'


class Packages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'demo'
        project.create(self.root)
        self.lock = self.root / 'Rootbit.lock'

    def cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, '-B', CLI, *args], cwd=self.root,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode == 0, ok, (args, p.stdout, p.stderr))
        self.assertNotIn('Traceback', p.stderr)
        return p.stdout

    def pkg(self, *args, ok=True):
        return json.loads(self.cli('pkg', *args, '--json', ok=ok))

    def test_registry_roundtrip(self):
        digest = self.pkg('search', 'units')['units@0.9.0']
        expected = {'units': digest}
        self.assertEqual(self.pkg('install', 'units@0.9.0', '--sha256', digest), expected)
        self.assertEqual(self.pkg('verify'), expected)
        self.assertEqual(json.loads(self.cli('deps')), expected)
        before = self.lock.read_bytes()
        cached = self.root / 'vendor' / (digest + '.root')
        cached.unlink()
        self.assertIn('error', self.pkg('verify', ok=False))
        self.assertEqual(self.pkg('restore'), expected)
        for cmd in ('check', 'build', 'test'):
            self.cli(cmd, '--locked')
        cached.write_text('# changed')
        for cmd in ('check', 'build', 'test'):
            self.cli(cmd, '--locked', ok=False)
        self.pkg('restore', ok=False)
        self.assertEqual(cached.read_text(), '# changed')
        self.assertEqual(before, self.lock.read_bytes())
        self.assertEqual(self.pkg('remove', 'units'), {})
        self.assertTrue(cached.exists())

    def test_legacy_commands_and_local_library(self):
        library = self.root / 'localmath.root'
        library.write_text('type Bps = u64 0..10000\n')
        deps = self.pkg('add', library)
        self.assertEqual(self.pkg('list'), deps)
        self.assertEqual(json.loads(self.cli('audit-deps')), deps)
        self.cli('remove', 'localmath')
        self.cli('add', library)
        self.assertEqual(self.pkg('verify'), deps)
        self.cli('install', 'units@0.9.0')
        self.assertIn('units', json.loads(self.cli('restore')))

    def test_reject_bad_pin_or_duplicate(self):
        start = self.lock.read_bytes()
        self.pkg('install', 'units', ok=False)
        self.pkg('install', 'units@0.9.0', '--sha256', '0'*64, ok=False)
        self.assertEqual(start, self.lock.read_bytes())
        self.lock.write_text('{"x":"%s","x":"%s"}' % ('0'*64, '1'*64))
        self.assertIn('duplicate', self.pkg('list', ok=False)['error'])

    def test_replacement_failure_preserves_lock(self):
        lib = self.root / 'lib.root'
        lib.write_text('# sample')
        original = self.lock.read_bytes()
        with patch.object(Path, 'replace', side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):
                project.change(self.root, source=lib)
        self.assertEqual(self.lock.read_bytes(), original)

    def test_locked_project_scope(self):
        other = self.root.parent / 'other'
        project.create(other)
        for cmd in ('check', 'build'):
            self.cli(cmd, other/'src/main.root', '--locked', ok=False)
        self.cli('test', other/'src/main.root', other/'tests/cases.json', '--locked', ok=False)
