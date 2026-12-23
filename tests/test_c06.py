import unittest

from bench38.c06 import index, pins, ROW, TAGS
from bench38.shared39 import PEER, SEED


class ReplayIdentity(unittest.TestCase):
    def setUp(self):
        self.seeds = list(map(str,range(10)))
        self.expected = pins()
        self.lines = [f'{seed} {tag} {pin} {"0"*64}'
                      for seed in self.seeds for tag,pin in self.expected.items()]

    def test_coverage(self):
        self.assertEqual(len(index(self.seeds,self.lines,self.expected)),120)
        self.assertEqual(ROW.size,4*len(TAGS))
        self.assertNotEqual(self.expected['crust'],PEER)

    def test_mixed_elf_and_missing_traces(self):
        for bad in [self.lines[:-1],self.lines[:-1]+self.lines[:1],
                    [s.replace(self.expected['crust'],PEER) for s in self.lines]]:
            with self.assertRaises(ValueError):
                index(self.seeds,bad,self.expected)

    def test_training_overlap(self):
        with self.assertRaises(ValueError):
            index([SEED]+self.seeds[1:],self.lines,self.expected)

    def test_archive_bounds(self):
        import zlib
        from bench38.c06 import sha
        from bench38.c06_verify import check_block
        data = ROW.pack(*range(12))*140000
        blob = zlib.compress(data)
        item = dict(raw=sha(data),compressed=sha(blob))
        self.assertEqual(check_block(blob,item),data)
        for bad in (blob[:-1],blob+blob,zlib.compress(data+b'x')):
            with self.assertRaises(ValueError):
                check_block(bad,dict(item,compressed=sha(bad)))
