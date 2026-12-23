import json
from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rb.profiles40 import SEARCH, policy

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'reports/4.0-dev3'


class Search(unittest.TestCase):
    def test_screen(self):
        report=json.loads((REPORT/'screen.json').read_text())
        rows=report['profiles']
        self.assertEqual({policy(p) for p in SEARCH},set(range(64)))
        self.assertEqual({p['profile'] for p in rows},set(SEARCH))
        self.assertEqual(len({p['sha256'] for p in rows}),64)
        eligible=sorted((p for p in rows if p['bytes']<6000),
                        key=lambda p:(p['mean'],p['p95'],p['maximum'],p['bytes']))
        self.assertEqual(report['finalists'],[p['profile'] for p in eligible[:3]])
        training=json.loads((REPORT/'training.json').read_text())
        self.assertEqual(training['selected'],min(training['profiles'],key=lambda p:p['mean'])['profile'])

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_translation(self):
        from rb.translation40 import validate
        from rb.ir import encode
        src=ROOT/'bench38/finance.root'
        with tempfile.TemporaryDirectory() as temp:
            dest=Path(temp)/'finance.so'
            subprocess.run([sys.executable,'-B','rootbit.py','--finance40','grid-15',
                            src,'-o',dest],cwd=ROOT,check=True)
            image=dest.read_bytes()
        blob=encode(src.read_text())
        result=validate(blob,image)
        self.assertEqual(result['elf'],json.loads((REPORT/'translation.json').read_text())['elf'])
        self.assertEqual(result['pair_terminal_paths'],{2:8,6:10})
        self.assertEqual(result['vault']['success_instructions'],50)
        self.assertEqual(result['fee_splits'],2)
        with self.assertRaises(ValueError):
            validate(blob+b'x',image)
        # A locally changed second minimum check must invalidate the proof.
        wrong=bytearray(image)
        pos=wrong.index(bytes([0xad,0x25]),120+74*8)
        wrong[pos]=0x2d
        with self.assertRaises(ValueError):
            validate(blob,bytes(wrong))

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_power_candidate(self):
        from rb.translation40 import validate
        from rb.ir import encode
        src=ROOT/'bench38/finance.root'
        with tempfile.TemporaryDirectory() as temp:
            dest=Path(temp)/'power.so'
            subprocess.run([sys.executable,'-B','rootbit.py','--finance40','grid-15p',
                            src,'-o',dest],cwd=ROOT,check=True)
            image=dest.read_bytes()
        result=validate(encode(src.read_text()),image)
        self.assertTrue(result['zero_period_shortcut'])
        receipt=json.loads((REPORT/'power.json').read_text())
        self.assertEqual(result['elf'],receipt['profiles'][1]['sha256'])
