import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'reports/c08/rc1'


class Candidate(unittest.TestCase):
    def test_installed_parity(self):
        data = json.loads((EVIDENCE/'migration.json').read_bytes())
        channels = json.loads((EVIDENCE/'channels.json').read_bytes())
        pins = {name:h for h,name in (row.split() for row in
                (EVIDENCE/'SHA256SUMS').read_text().splitlines())}
        versions = ('3.7.3','4.0.0rc1')
        self.assertEqual(channels['wheel'],data['wheel_sha256'][versions[0]])
        self.assertEqual(pins['rootbit_solana-4.0.0rc1-py3-none-any.whl'],
                         data['wheel_sha256'][versions[1]])
        self.assertTrue(data['rollback'])
        self.assertEqual(set(data['projects']),{'fresh','amounts','bounded'})
        for project in data['projects'].values():
            self.assertTrue(project['source_preserved'] and project['legacy_ir_rebuild'])
            first,second = (project['artifacts'][v] for v in versions)
            self.assertEqual(set(first),{'so','rbb','test','idl','rs','mjs','ts'})
            self.assertEqual(first,second)
            self.assertFalse(project['differences'])

    def test_extension_receipt(self):
        proof = json.loads((EVIDENCE/'editor.json').read_bytes())
        pins = {name:h for h,name in (row.split() for row in
                (EVIDENCE/'SHA256SUMS').read_text().splitlines())}
        self.assertEqual(proof['cli'],'Rootbit 4.0.0rc1')
        self.assertEqual(proof['wheel'],pins['rootbit_solana-4.0.0rc1-py3-none-any.whl'])
        self.assertEqual(proof['vsix'],pins['rootbit-'+proof['extension']+'.vsix'])
        for key in ('passed','trusted','active','corrected','completion','definition'):
            self.assertIs(proof[key],True)
        self.assertGreater(proof['invalid'],0)
        self.assertGreaterEqual(proof['references'],2)
