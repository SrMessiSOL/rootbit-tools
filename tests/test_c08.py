import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]



class Candidate(unittest.TestCase):
    version = '4.0.0rc1'
    evidence = ROOT/'reports/c08/rc1'

    def test_installed_parity(self):
        data = json.loads((self.evidence/'migration.json').read_bytes())
        channels = json.loads((self.evidence/'channels.json').read_bytes())
        pins = {name:h for h,name in (row.split() for row in
                (self.evidence/'SHA256SUMS').read_text().splitlines())}
        versions = ('3.7.3',self.version)
        self.assertEqual(channels['wheel'],data['wheel_sha256'][versions[0]])
        self.assertEqual(pins[f'rootbit_solana-{self.version}-py3-none-any.whl'],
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
        proof = json.loads((self.evidence/'editor.json').read_bytes())
        pins = {name:h for h,name in (row.split() for row in
                (self.evidence/'SHA256SUMS').read_text().splitlines())}
        self.assertEqual(proof['cli'],f'Rootbit {self.version}')
        self.assertEqual(proof['wheel'],pins[f'rootbit_solana-{self.version}-py3-none-any.whl'])
        self.assertEqual(proof['vsix'],pins['rootbit-'+proof['extension']+'.vsix'])
        for key in ('passed','trusted','active','corrected','completion','definition'):
            self.assertIs(proof[key],True)
        self.assertGreater(proof['invalid'],0)
        self.assertGreaterEqual(proof['references'],2)


class Stable(Candidate):
    version = '4.0.0'
    evidence = ROOT/'reports/c08/4.0.0'

    def test_competitive_targets_retained(self):
        lines = (ROOT/'ROADMAP.md').read_text().splitlines()
        target, = [line for line in lines if line.startswith('- [') and line[6:10] == 'O04 ']
        for threshold in ('9.952', '6.000', '100 CU', '14/14', 'sin empates', '100.000', '12 participantes'):
            self.assertIn(threshold, target)


class WorkflowReview(unittest.TestCase):
    def test_reject_unrelated_changes(self):
        from tools.review_400 import workflow
        original = (ROOT/'.github/workflows/publish-pypi.yml').read_bytes()
        old = json.loads((Stable.evidence/'channels.json').read_bytes())['wheel']
        new, = [row.split()[0] for row in (Stable.evidence/'SHA256SUMS').read_text().splitlines()
                if row.endswith('.whl')]
        candidate = original.replace(b'3.7.3', b'4.0.0').replace(old.encode(), new.encode())
        workflow(candidate, new, old)
        for invalid in (candidate.replace(b'workflow_dispatch:', b'push:'),
                        candidate.replace(new.encode(), b'0'*64),
                        candidate.replace(b'v4.0.0/', b'v3.7.3/')):
            with self.assertRaises(ValueError):
                workflow(invalid, new, old)
