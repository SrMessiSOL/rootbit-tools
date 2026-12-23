from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Finance39(unittest.TestCase):
    def test_pump_rounding(self):
        # Increasing cash by 2045 adds exactly 2000 to the initial
        # estimate, 39 and 6 to its fees. Cover every residue, including
        # both decrements, above the minimum input. All products fit u64.
        def spend(x):
            return x + (195*x+9999)//10000 + (30*x+9999)//10000

        for cash in range(9500000, 9500000 + 2045):
            base = cash*10000//10225
            self.assertEqual(spend(base+2000), spend(base)+2045)
            for _ in range(2):
                if spend(base) > cash:
                    base -= 1
            self.assertTrue(spend(base) <= cash < spend(base+1))
            self.assertLessEqual(cash-spend(base), 2)

    @unittest.skipUnless(find_spec('z3'), 'requires verifier')
    def test_measured_binary(self):
        from rb.vault38 import validate
        base = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'finance.so'
            subprocess.run([sys.executable, '-B', 'rootbit.py', '--finance39',
                            'bench38/finance.root', '-o', path], cwd=base, check=True)
            binary = path.read_bytes()
        self.assertEqual(sha256(binary).hexdigest(),
                         '7d0852753a4520cde305cb0ffbd487b9af1d1e90a35d133e1fb7f0c2be5ee0b2')
        self.assertEqual(validate(binary)['success_instructions'], 50)
