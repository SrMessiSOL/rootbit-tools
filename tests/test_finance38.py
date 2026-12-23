from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(find_spec('z3'), 'requires verifier')
class FinanceProfile(unittest.TestCase):
    def test_measured_binary(self):
        from rb.vault38 import validate
        base = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'finance.so'
            subprocess.run([sys.executable, '-B', 'rootbit.py', '--finance38',
                            'bench38/finance.root', '-o', path], cwd=base, check=True)
            binary = path.read_bytes()
        self.assertEqual(sha256(binary).hexdigest(),
                         'adbcc9a99f268d5729c836012c919f541703b5289dacf9cd4cb4ab2512109267')
        self.assertEqual(validate(binary)['success_instructions'], 50)
