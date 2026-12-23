import unittest
from pathlib import Path
from rb.ir import encode
from rb.language import Program
from rb.compiler import Compiler
from rb.lsp import completions
from importlib.util import find_spec

def example(name):
    return (Path(__file__).resolve().parents[1]/'verified/tokens'/(name+'.root')).read_text()

class Tokens(unittest.TestCase):
    def test_examples(self):
        for name in ('classic','fees','burn','mint'):
            program=Program(encode(example(name)))
            self.assertTrue(Compiler(program).build()[0].startswith(b'\x7fELF'))
        self.assertIn('token2022_transfer_checked', completions('','solana.'))

    def test_wrong_program_and_alias(self):
        for s in [example('fees').replace('token2022_program','token_program'),
                  example('classic').replace(',receiver,',',vault,'),
                  example('fees').replace('mut token2022','mut token')]:
            with self.assertRaises(ValueError):
                Compiler(Program(encode(s))).build()

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_proofs(self):
        from rb.verify import verify, VerificationError, paths, token_accounting
        for name in ('classic','fees','burn','mint'):
            p=Program(encode(example(name)))
            report=verify(p)
            self.assertTrue(report['accepting_paths'][0]['token_accounting'])
            state=paths(p)[0]
            state.env['vault.balance']+=1
            with self.assertRaises(VerificationError):
                token_accounting(state)
        with self.assertRaises(VerificationError):
            verify(Program(encode(example('fees').replace(' + quantity - expected_fee',' + quantity'))))

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_cross_mint_deltas_cannot_cancel(self):
        from rb.verify import paths, token_accounting, VerificationError
        text=example('classic').replace('account asset','account unrelated mut token\naccount asset')
        state=paths(Program(encode(text)))[0]
        state.conditions.append(state.env['vault.mint']!=state.env['unrelated.mint'])
        state.env['vault.balance']+=1
        state.env['unrelated.balance']-=1
        with self.assertRaises(VerificationError):
            token_accounting(state)

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_two_fees(self):
        from rb.verify import paths, token_accounting, solve
        text=example('fees')
        call=next(line for line in text.splitlines() if 'transfer_checked' in line)
        text='\n'.join(line for line in text.splitlines() if not line.startswith('ensures '))
        state=paths(Program(encode(text.replace(call,call+'\n'+call))))[0]
        self.assertIsNotNone(solve(state))
        self.assertIsNone(solve(state,state.withheld['receiver']==2*state.initial['expected_fee']))
        self.assertTrue(token_accounting(state))
