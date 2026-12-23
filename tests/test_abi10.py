import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
ABI = BASE/'protocols/rootbit-abi-1'


class NativeABI(unittest.TestCase):
    def test_profile(self):
        self.assertEqual(json.loads((BASE/'versions.json').read_bytes())['abi_version'],'1.0')
        for line in (ABI/'SHA256SUMS').read_text().splitlines():
            digest, name = line.split()
            self.assertEqual(hashlib.sha256((ABI/name).read_bytes()).hexdigest(), digest, name)

    def test_validator(self):
        invalid = subprocess.run([sys.executable,"-B",ABI/"check.py","--manifest",ABI/"vectors.json"],capture_output=True)
        self.assertEqual(invalid.returncode,1)
        self.assertIn(b"Invalid native ABI",invalid.stderr)
        subprocess.run([sys.executable,'-B',ABI/'check.py'],check=True)
        subprocess.run([sys.executable,'-B',ABI/'check.py','--manifest',ABI/'transfer.idl.json'],check=True)
