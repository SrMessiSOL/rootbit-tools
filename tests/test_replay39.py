import hashlib
from pathlib import Path
import struct
import unittest

from bench38.settlement39 import rows


class Replay39(unittest.TestCase):
    def test_public_cpi_streams(self):
        manifest = Path(__file__).resolve().parents[1]/'bench38/settlement.sha256'
        pins = dict(line.split()[::-1] for line in manifest.read_text().splitlines())
        self.assertEqual(set(pins),{'stake.bin','repay.bin','fill.bin','swap.bin'})
        for filename, digest in pins.items():
            name = filename.split('.')[0]
            seen = set()
            sha = hashlib.sha256()
            stream = rows(name)
            for _ in range(100000):
                record = next(stream)
                sha.update(record)
                tag,n,q,success,v,a,b,c,d = struct.unpack('<9Q', record)
                if (tag != 1 or success != 1 or n in seen or a != 250000+n or
                        a+b != 1250000 or c+d != 750100 or d != 100+q):
                    self.fail('invalid fixture')
                seen.add(n)
                if name == 'swap':
                    numerator = 750000*n*997
                    denominator = 250000000+n*997
                    if not q*denominator <= numerator < (q+1)*denominator:
                        self.fail('invalid price')
            for i in range(2):
                record = next(stream)
                sha.update(record)
                self.assertEqual(struct.unpack('<9Q',record)[3:],(0,)*6)
            self.assertIsNone(next(stream,None))
            self.assertEqual(sha.hexdigest(),digest)
