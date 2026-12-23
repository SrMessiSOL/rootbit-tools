import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from bench38.select40 import select
from rb.finance40 import replace_blocks
from rb.sbpf import Assembler


class Backend(unittest.TestCase):
    def test_missing_measurements(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(OSError):
                select(Path(tmp),5999)

    def test_relocate_by_label(self):
        a=Assembler()
        a.jump('after')
        a.mark('replace')
        a.const(2,5)
        a.const(2,6)
        a.mark('after')
        a.emit(0x95,text='exit')
        out=replace_blocks(a,[('replace','after',lambda c:c.const(2,6))])
        self.assertEqual(out.labels['after'],2)
        self.assertEqual(out.encode_linked()[0][2:4],b'\x01\x00')
        with self.assertRaises(ValueError):
            replace_blocks(a,[('after','replace',lambda c:None)])


class Receipt(unittest.TestCase):
    def test_replay_mismatch(self):
        from bench38.receipt40 import compare
        from copy import deepcopy
        import json
        receipt = Path(__file__).resolve().parents[1]/'reports/4.0-dev1/shared.json'
        doc = json.loads(receipt.read_bytes())
        self.assertEqual(set(compare(doc,doc).values()), {0})
        for key in ('seed','corpus'):
            with self.assertRaises(ValueError):
                compare(doc,dict(doc,**{key:'0'}))
        for key in ('opcode','count','total','maximum','p95'):
            changed = deepcopy(doc)
            changed['operations'][5][key] = 0
            with self.assertRaises(ValueError):
                compare(doc,changed)
