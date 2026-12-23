import json
from pathlib import Path
import unittest
from tools.migrate_c01 import PINS
from tools.reconcile import public, MAIN, TREE

BASE = Path(__file__).resolve().parents[1]/'reports'


class Reconciliation(unittest.TestCase):
    def test_sources(self):
        r = json.loads((BASE/'c01/sources.json').read_bytes())
        self.assertEqual(r['revisions']['rootbit'], [MAIN,TREE])
        self.assertEqual(len(r['decisions']), r['divergent_shared_paths'])
        self.assertEqual(r['decisions']['rb/compiler.py'], 'candidate')
        self.assertEqual(r['decisions']['docs/index.html'], 'rootbit')
        self.assertEqual(r['decisions']['AGENTS.md'], 'repository-specific')
        expected = {n:h for h,n in (line.split() for line in
                    (BASE/'consolidation/SHA256SUMS').read_text().splitlines())}
        self.assertEqual(r['candidate_build'], expected)
        for key,version in zip(('tools_build','candidate_build'),PINS):
            self.assertEqual(r[key][f'rootbit_solana-{version}-py3-none-any.whl'],PINS[version])

    def test_partial_tree(self):
        for flag in (True,False):
            with self.assertRaises(ValueError):
                public(dict(sha=MAIN,truncated=flag,tree=[]))

    def test_migration(self):
        r = json.loads((BASE/'c01/migration.json').read_bytes())
        self.assertEqual(r['wheel_sha256'],PINS)
        self.assertEqual(set(r['projects']),{'amounts','bounded','fresh'})
        for project in r['projects'].values():
            a,b = [project['artifacts'][v] for v in PINS]
            self.assertEqual(set(a),set('so rbb test ts mjs rs idl'.split()))
            self.assertEqual(a,b)
            self.assertTrue(project['source_preserved'] and project['legacy_ir_rebuild'])
