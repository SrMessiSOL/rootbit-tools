import unittest
from rb import lsp, project, registry
from rb.compiler import Compiler
from rb.language import Program
from rb.ir import encode

SOURCE = 'program fees\ninput rate:u64\naccount config mut owned fee:u64\nconfig.fee = rate\naccept\n'


def binary(expr):
    return Compiler(Program(encode(SOURCE.replace('= rate', '= '+expr)))).build()[0]


class Experience(unittest.TestCase):
    def test_rename(self):
        pos = dict(line=1,character=7)
        result = lsp.rename(SOURCE,'u',pos,'amount')
        self.assertEqual(len(result['changes']['u']),2)
        for new in ('accept','config','fee','a b'):
            self.assertIsNone(lsp.rename(SOURCE,'u',pos,new))

    def test_format(self):
        text = SOURCE.replace('input ', 'input   ')
        new = lsp.format_edits(text)[0]['newText']
        self.assertEqual(encode(text), encode(new))
        self.assertEqual(lsp.format_edits(new), [])

    def test_hint(self):
        self.assertIn('Did you mean accept?',lsp.diagnostics(SOURCE.replace('accept','acept'))[0]['message'])

    def test_library(self):
        body=registry.fetch('builtin','solana.root')
        digest=registry.index('builtin')['solana@0.1.0']
        self.assertEqual(project.validate(body),digest)
        text='use solana as sol\nlet age = sol::slot_age(current,observed)'
        vendor='file:///example/vendor/'+digest+'.root'
        args=text,'file:///example/src/main.root',dict(line=1,character=16)
        self.assertEqual(lsp.jump(*args,{vendor:body.decode()})[0]['uri'],vendor)
        self.assertFalse(lsp.jump(*args,{vendor:body.decode()+' '}))
        for call in ['spendable(rate,1)','after_transfer(rate,1,2)','slot_age(rate,0)','slot_deadline(rate,1)']:
            Compiler(Program(encode(SOURCE.replace('input rate',body.decode()+'input rate').replace('= rate','= '+call)))).build()

    def test_project(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            base = Path(tmp)/'ledger'
            project.create(base)
            registry.install(base,'builtin','solana@0.1.0')
            path = base/'src/main.root'
            text = SOURCE.replace('input rate','use solana as sol\ninput rate')
            path.write_text(text.replace('= rate','= sol::spendable(rate,1)'))
            Compiler(Program(encode(project.source(path)))).build()

    def test_identity(self):
        for left in ['rate','(rate + 1)','(rate / rate)']:
            for op in ['+ 0','- 0','* 1','/ 1','| 0','^ 0']:
                self.assertEqual(binary(left+' '+op),binary(left))
        self.assertNotEqual(binary('rate / 0'),binary('rate'))
