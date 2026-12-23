from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from rb import __version__, quickstart

CLI = Path(__file__).resolve().parents[1] / 'rootbit.py'


class FirstProject(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, cwd=None, ok=True):
        run = subprocess.run([sys.executable, '-B', CLI, *args], cwd=cwd or self.root,
                             capture_output=True, text=True)
        self.assertEqual(run.returncode == 0, ok, run.stderr + run.stdout)
        return run.stdout

    def test_matches_manual_flow_and_lock(self):
        folder = self.root / 'my-vault'
        data = json.loads(self.cli('quickstart', folder, '--json'))
        self.assertEqual(data['compiler'], __version__)
        self.assertEqual(data['tests_passed'], 1)
        elf = (folder/'build/main.so').read_bytes()
        self.assertEqual(elf[:4], b'\x7fELF')
        self.assertEqual(data['sha256'], sha256(elf).hexdigest())
        self.assertEqual(data['bytes'], len(elf))
        self.assertEqual(data['dependencies'], {})
        manual = self.root / 'manual'
        manual.mkdir()
        self.cli('new', 'my-vault', cwd=manual)
        other = manual/'my-vault'
        self.cli('build', cwd=other)
        self.assertEqual((other/'build/main.so').read_bytes(), elf)
        self.assertEqual(json.loads(self.cli('test', cwd=folder))['state']['state.value'], 42)
        self.cli('install', 'units@0.9.0', cwd=folder)
        lock = json.loads((folder/'Rootbit.lock').read_bytes())
        self.assertEqual(json.loads(self.cli('doctor', cwd=folder))['dependencies'], lock)
        self.assertIn('units', lock)

    def test_preserves_existing_destination(self):
        self.cli('quickstart', 'demo')
        folder = self.root/'demo'
        source = folder/'src/main.root'
        source.write_text('keep this')
        error = json.loads(self.cli('quickstart', 'demo', '--json', ok=False))
        self.assertIn('already exists', error['error'])
        self.assertEqual(source.read_text(), 'keep this')
        self.cli('quickstart', 'invalid.name', ok=False)
        self.assertFalse((self.root/'invalid.name').exists())

    def test_failed_simulation_leaves_no_binary(self):
        folder = self.root/'demo'
        with patch.object(quickstart, 'simulate', side_effect=ValueError('wrong state')):
            with self.assertRaisesRegex(ValueError, 'wrong state'):
                quickstart.create(folder)
        self.assertFalse((folder/'build/main.so').exists())
