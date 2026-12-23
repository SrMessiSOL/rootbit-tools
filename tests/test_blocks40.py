from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'reports/4.0-dev6'


@unittest.skipUnless(find_spec('z3'),'requires verifier')
class Blocks(unittest.TestCase):
    def test_fee_selection(self):
        from rb.blocks40 import select_fee
        self.assertTrue(select_fee())
        self.assertFalse(select_fee((1,10,1)))

    def test_linked_candidate(self):
        from rb.translation40 import validate
        from rb.ir import encode
        from rb.wide40 import certify
        from rb.vault38 import search_checked_vault
        src=ROOT/'bench38/finance.root'
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'claim.so'
            subprocess.run([sys.executable,'-B','rootbit.py','--finance40','claim40',src,'-o',path],
                           cwd=ROOT,check=True)
            image=path.read_bytes()
        blob=encode(src.read_text())
        proof=validate(blob,image)
        self.assertTrue(proof['shared_scaling'])
        self.assertEqual(proof['elf'],json.loads((REPORT/'proof.json').read_text())['elf'])
        cuts=certify(image)
        self.assertEqual(cuts['wide_slots'],109)
        self.assertEqual(search_checked_vault(image)['minimum'],50)
        for offset in (16,34,59,63,78,83,96,101,107):
            wrong=bytearray(image)
            wrong[120+8*(cuts['wide_pc']+offset)+2]^=1
            with self.assertRaises(ValueError):
                certify(wrong)
        wrong=bytearray(image)
        pos=wrong.index(bytes.fromhex('b7020000ffffffff3f020000000000002f20'),120)
        wrong[pos+17]^=16
        with self.assertRaises(ValueError):
            validate(blob,wrong)
