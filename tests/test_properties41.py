import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rb import project
from rb.properties import examples

CLI = Path(__file__).resolve().parents[1] / 'rootbit.py'


class Properties(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'demo'
        project.create(self.root)
        self.cases = self.root/'tests/cases.json'
        self.case = json.loads(self.cases.read_text())[0]
        self.case.update(generate=dict(input='amount', min=0, max=1000000, count=32, seed=41),
                         expect={'state.value':dict(scale=2, offset=0)})
        self.cases.write_text(json.dumps([self.case]))

    def cli(self, *args, ok=True):
        run = subprocess.run([sys.executable, '-B', CLI, *args], cwd=self.root,
                             text=True, capture_output=True)
        self.assertEqual(run.returncode == 0, ok, run.stderr)
        self.assertNotIn('Traceback', run.stderr)
        if ok:
            return [json.loads(line) for line in run.stdout.splitlines()]
        return run.stderr

    def test_boundary_and_replay(self):
        rows = self.cli('test', '--locked')
        self.assertEqual(len(rows), 32)
        self.assertEqual([r['inputs']['amount'] for r in rows[:2]], [0, 1000000])
        for row in rows:
            self.assertEqual(row['state']['state.value'], 2 * row['inputs']['amount'])
        args = ('--case','0','--iteration','11')
        self.assertEqual(self.cli('test', *args), [rows[11]])
        debug, = self.cli('debug', *args)
        self.assertTrue(debug.pop('steps'))
        self.assertEqual(debug, {k:v for k,v in rows[11].items() if k!='steps'})

    def test_counterexample(self):
        self.case['expect']['state.value']['scale'] = 1
        self.cases.write_text(json.dumps([self.case]))
        failure = json.loads(self.cli('test', ok=False))
        self.assertEqual(failure['iteration'],1)
        self.assertEqual(failure['inputs']['amount'],1000000)
        self.assertEqual(failure, json.loads(self.cli('test','--case','0','--iteration','1',ok=False)))

    def test_invalid_arguments(self):
        for changes in (dict(count=10001),dict(seed=True),dict(input='missing'),
                        dict(min=-1),dict(max=2**64),dict(extra=1)):
            invalid = dict(self.case,generate={**self.case['generate'],**changes})
            with self.assertRaises(ValueError):
                list(examples(invalid))
        self.cli('test','--iteration','1',ok=False)
        self.cli('test','--case','0','--iteration','32',ok=False)

    def multi(self):
        self.source = self.root/'src/main.root'
        self.source.write_text("""program demo
# two generated axes
input a:u64 b:u64
account state signer mut owned value:u64

for i in 0..2
state.value = a + b + i
done
accept
""")
        self.case.update(inputs=dict(a=0,b=0),
                         generate=dict(inputs={k:dict(min=0,max=100) for k in 'ba'},count=16,seed=7),
                         expect={'state.value':dict(terms=dict(a=1,b=1),offset=1)})
        self.cases.write_text(json.dumps([self.case]))

    def test_axes(self):
        self.multi()
        rows = self.cli('test')
        self.assertEqual([(r['inputs']['a'],r['inputs']['b']) for r in rows[:4]],
                         [(0,0),(100,100),(100,0),(0,100)])
        self.case['generate']['inputs'] = dict(reversed(list(self.case['generate']['inputs'].items())))
        self.cases.write_text(json.dumps([self.case]))
        self.assertEqual(self.cli('test','--case','0','--iteration','8'), [rows[8]])
        self.case['expect']['state.value']['terms']['unknown'] = 1
        with self.assertRaises(ValueError):
            list(examples(self.case))

    def test_shrunk_fixture(self):
        self.multi()
        del self.case['expect']['state.value']['terms']['b']
        self.cases.write_text(json.dumps([self.case]))
        failure=json.loads(self.cli('test',ok=False))
        self.assertEqual(failure['inputs'],dict(a=100,b=100))
        self.assertEqual(failure['minimized']['inputs'],dict(a=0,b=1))
        self.assertLessEqual(failure['shrink_attempts'],256)
        self.cases.write_text(json.dumps([failure['minimized']]))
        self.assertIn('wrong state state.value',self.cli('test',ok=False))

    def test_reduction_limits(self):
        from rb.properties import shrink
        self.multi()
        self.case['generate']['inputs']['a']['min']=9
        sample = next(examples(self.case,1))[1]
        best,n=shrink(self.case,sample,lambda _:True,limit=1)
        self.assertEqual((n,best['inputs']),(1,dict(a=9,b=100)))
        best,n=shrink(self.case,sample,lambda _:False)
        self.assertEqual(best,sample)

    def test_source_map(self):
        import hashlib
        import struct
        self.multi()
        def build(*args):
            subprocess.run([sys.executable,'-B',CLI,'build',*args],cwd=self.root,check=True,
                           stdout=subprocess.PIPE)
        build()
        elf=self.root/'build/main.so'
        original=elf.read_bytes()
        build('--source-map')
        self.assertEqual(elf.read_bytes(),original)
        data=json.loads((self.root/'build/main.so.map.json').read_bytes())
        self.assertEqual(data['elfSha256'],hashlib.sha256(original).hexdigest())
        self.assertEqual(data['sourceSha256'],hashlib.sha256(self.source.read_bytes()).hexdigest())
        lines={pc:r['line'] for r in data['ranges'] for pc in range(r['pc'],r['end'])}
        self.assertEqual(len(lines),(len(original)-120)//8)
        self.assertIsNone(lines[0])
        debug,=self.cli('debug','--case','0','--iteration','1','--line','7')
        self.assertTrue(debug['steps'])
        for step in debug['steps']:
            self.assertEqual((lines[step['pc']],step['line']),(7,7))
        dump=self.root/'registers.bin'
        dump.write_bytes(struct.pack('<12Q',*([0]*11),debug['steps'][0]['pc']))
        hit,summary=self.cli('trace',self.source,elf,dump,'--line','7')
        self.assertEqual(hit['line'],7)
        self.assertEqual(summary['local_cu'],1)
        self.cli('build','--source-map','--emit','asm',ok=False)

    def test_named_error_lines(self):
        src=self.root/'src/main.root'
        src.write_text(src.read_text().replace('input amount','error TooLarge = 42\ninput amount')
                       .replace('<= 1000000','<= 1000000 else TooLarge'))
        row,=self.cli('debug','--case','0','--iteration','1','--line','5')
        self.assertTrue(row['steps'])
        self.assertTrue(all('require' in s['section'] for s in row['steps']))
