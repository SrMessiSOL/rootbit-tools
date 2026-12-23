from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.routes_c04 import cases, oracle, program

ROOT=Path(__file__).resolve().parents[1]


class FinanceProof(unittest.TestCase):
    def test_source_cases(self):
        import hashlib
        report=json.loads((ROOT/'reports/c04/routes.json').read_bytes())
        rows=program()
        corpus=list(cases(report['seed']))
        def digest(lines):
            return hashlib.sha256(''.join(' '.join(map(str,row))+'\n' for row in lines).encode()).hexdigest()
        self.assertEqual(digest(corpus),report['inputs'])
        self.assertEqual(digest(oracle(rows,x) for x in corpus),report['states'])
        for selector in range(1,15):
            self.assertTrue(all(report['accepted_rejected'][str(selector)]))

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_composition(self):
        from tools.divisor_c04 import prove, theorem
        import z3 as z
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'finance.so'
            subprocess.run([sys.executable,'-B','rootbit.py','--finance40','claim40',
                            'bench38/finance.root','-o',path],cwd=ROOT,check=True)
            image=path.read_bytes()
        proof=prove(image)
        self.assertEqual(json.loads(json.dumps(proof)),json.loads((ROOT/'reports/c04/composition.json').read_bytes()))
        for pc in (52,93,118,324,379,656,680,699):
            bad=bytearray(image)
            bad[120+8*pc]^=1
            with self.assertRaises(ValueError):
                prove(bad)
        with self.assertRaises(ValueError):
            theorem('negative control',z.BoolVal(True),z.BoolVal(False))
