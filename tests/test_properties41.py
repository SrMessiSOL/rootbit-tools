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
