from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(find_spec('z3'),'requires verifier')
class SplitPolicy(unittest.TestCase):
    def test_opt_in(self):
        from rb.ir import encode
        from rb.translation40 import validate
        from rb.profiles40 import policy
        import struct
        self.assertEqual(policy('claim40'),0xd7)
        self.assertEqual(policy('claim-only40'),0xd7|512)
        src=ROOT/'bench38/finance.root'
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'split.so'
            subprocess.run([sys.executable,'-B','rootbit.py','--finance40','claim-only40',
                            src,'-o',path],cwd=ROOT,check=True)
            image=path.read_bytes()
        code=list(struct.iter_unpack('<BBhi',image[120:]))
        self.assertEqual(code[60],(21,4,4,6))
        report=validate(encode(src.read_text()),image)
        self.assertEqual(json.loads(json.dumps(report)),json.loads(
            (ROOT/'reports/c05/translation.json').read_bytes()))
