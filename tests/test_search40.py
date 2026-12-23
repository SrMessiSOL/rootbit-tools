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
        latest=REPORT.parent/'4.0-dev4'
        report=json.loads((latest/'screen.json').read_text())
        rows=report['profiles']
        self.assertEqual({policy(p) for p in SEARCH},set(range(256)))
        self.assertEqual({p['profile'] for p in rows},set(SEARCH))
        self.assertEqual(len({p['sha256'] for p in rows}),256)
        eligible=sorted((p for p in rows if p['bytes']<6000),
                        key=lambda p:(p['mean'],p['p95'],p['maximum'],p['bytes']))
        self.assertEqual(report['finalists'],[p['profile'] for p in eligible[:3]])
        training=json.loads((latest/'training.json').read_text())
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

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_selected_dev4(self):
        from rb.translation40 import validate
        from rb.ir import encode
        from rb.vault38 import compare_checked_sums
        folder=REPORT.parent/'4.0-dev4'
        selected=json.loads((folder/'selection.json').read_text())
        src=ROOT/'bench38/finance.root'
        with tempfile.TemporaryDirectory() as temp:
            dest=Path(temp)/'candidate.so'
            subprocess.run([sys.executable,'-B','rootbit.py','--finance40',selected['selected'],
                            src,'-o',dest],cwd=ROOT,check=True)
            image=dest.read_bytes()
        blob=encode(src.read_text())
        proof=validate(blob,image)
        self.assertEqual(proof['elf'],next(p['sha256'] for p in selected['profiles']
                                          if p['profile']==selected['selected']))
        self.assertTrue(proof['direct_exponent'])
        self.assertEqual(proof['pair_terminal_paths'],{2:8,6:10})
        self.assertEqual(compare_checked_sums()['status'],'proved')
        for instruction in (bytes.fromhex('8708000000000000'),bytes.fromhex('bf48000000000000')):
            wrong=bytearray(image)
            index=wrong.index(instruction,120 if instruction[0]==135 else 120+550*8)
            wrong[index+1]^=0x10
            with self.assertRaises(ValueError):
                validate(blob,wrong)
