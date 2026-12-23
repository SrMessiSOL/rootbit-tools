from io import StringIO
from pathlib import Path
import tempfile
import unittest

from bench38.c07_compare import CASES, read_rows, program
from bench38.c07_sweep import summarize


class TokenComparison(unittest.TestCase):
    def test_shared_epoch_program(self):
        self.assertEqual(len(set(map(program,CASES))),6)
        self.assertEqual(program('epoch_old'),program('epoch_new'))

    def test_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'summary.csv'
            rows=[f'{name},100000,300000,3,2\n' for name in CASES]
            path.write_text(''.join(rows))
            self.assertEqual(len(read_rows(path)),7)
            for bad in [rows[:-1],rows+rows[:1],rows[1:]+['swap,99999,299997,3,2\n'],
                        rows[1:]+['swap,100000,300000,3,1\n']]:
                path.write_text(''.join(bad))
                with self.assertRaises(ValueError):
                    read_rows(path)

    def test_authority_pairing(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            data=''.join(f'{seed},255,{name},32,96,3,2\n'
                         for seed in range(1,33) for name in CASES)
            (folder/'root-sweep.csv').write_text(data)
            c=folder/'c-sweep.csv'
            c.write_text(data)
            stream=StringIO()
            summarize(folder,stream)
            self.assertEqual(len(stream.getvalue().splitlines()),8)
            c.write_text(data.replace(',255,',',254,'))
            with self.assertRaises(ValueError):
                summarize(folder,StringIO())
