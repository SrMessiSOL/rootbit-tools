from importlib.util import find_spec
from pathlib import Path
import unittest
from rb.compiler import Compiler
from rb.ir import encode
from rb.language import Program

SAMPLES=Path(__file__).resolve().parents[1]/'verified/tokens'


class Schedule(unittest.TestCase):
    def test_epoch_layout(self):
        blob=encode((SAMPLES/'epoch_fee.root').read_text())
        program=Program(blob)
        self.assertEqual(program.accounts['clock'].fields['epoch'],(104,'u64'))
        self.assertTrue(Compiler(program).build()[0].startswith(b'\x7fELF'))

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_fee_math(self):
        import z3 as z
        # Write the product in quotient/remainder form. The rate is at most 100%.
        q,r,b,cap=z.Ints('q r b cap')
        maximum=2**64-1
        solver=z.Solver()
        solver.set(timeout=5000)
        solver.add(q>=0, r>=0, r<10000, q*10000+r<=maximum,
                   b>=0,b<=10000,cap>=0,cap<=maximum)
        partial=r*b+9999
        fee=q*b+partial/10000
        # q*b is a whole number of fee units. Only the remainder is rounded.
        solver.add(z.Or(partial>maximum,q*b>maximum,fee>maximum,fee<0,
                        fee*10000<(q*10000+r)*b,
                        (fee-1)*10000>=(q*10000+r)*b,
                        z.If(fee>cap,cap,fee)>q*10000+r))
        self.assertEqual(solver.check(),z.unsat)

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_token_equivalence(self):
        from rb.equiv import compare
        for name in ('burn','mint','fees','classic','custody_classic','custody_fees'):
            blob=encode((SAMPLES/(name+'.root')).read_text())
            c=Compiler(Program(blob))
            binary,_=c.build(verify_all=True)
            report=compare(blob,c,binary)
            for side in ('before','after'):
                self.assertTrue(report[side]['token_balance_checks'])
                self.assertEqual(report[side]['pda_sequence_checked'],name.startswith('custody'))

    @unittest.skipUnless(find_spec('z3'), 'requires verifier')
    def test_epoch_obligations(self):
        from rb.epoch39 import validate
        blob = encode((SAMPLES/'epoch_fee.root').read_text())
        image = Compiler(Program(blob)).build()[0]
        self.assertTrue(validate(image).startswith('proved'))
        with self.assertRaises(ValueError):
            validate(image[:-1])

    @unittest.skipUnless(find_spec('z3'), 'requires verifier')
    def test_epoch_cpi(self):
        from rb.epoch40 import validate
        blob = encode((SAMPLES/'epoch_fee.root').read_text())
        image = Compiler(Program(blob)).build()[0]
        self.assertEqual(validate(image)['accounting'], 'proved')
