import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools.check_versions import verify
from tools.roadmap import inspect

ROOT = Path(__file__).resolve().parents[1]


class Consolidation(unittest.TestCase):
    def test_plan_order_and_evidence(self):
        source = (ROOT/'ROADMAP.md').read_text()
        # Rebuild an all-open fixture even after later phases are complete.
        source = '\n'.join(line.replace('[x]', '[ ]').split(' | ', 1)[0]
                           if line.startswith('- [') else line for line in source.splitlines())
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            plan = root/'ROADMAP.md'
            plan.write_text(source)
            self.assertEqual(next(iter(inspect(root))), '4.0')
            for changed in (source.replace('[ ] C01','[x] C01'),
                            source.replace('C01','C02'),
                            source.replace('## 4.1','## 4.2')):
                plan.write_text(changed)
                with self.assertRaises(ValueError):
                    inspect(root)
            (root/'audit.md').write_text('fixture evidence')
            def close(prefix):
                return '\n'.join(line.replace('[ ]','[x]')+' | audit.md'
                                 if line.startswith('- [ ] '+prefix) else line
                                 for line in source.splitlines())
            plan.write_text(close('D'))
            with self.assertRaises(ValueError):
                inspect(root)
            plan.write_text(close('C'))
            self.assertEqual(next(iter(inspect(root))), '4.1')
            plan.write_text(close('C').replace('audit.md','../audit.md'))
            with self.assertRaises(ValueError):
                inspect(root)

    def test_build_and_drift(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('tools','rb','editor','dx','protocols','tree-sitter-rootbit','verified'):
                shutil.copytree(ROOT/name, root/name, ignore=shutil.ignore_patterns('__pycache__'))
            for name in ('rootbit.py','LICENSE','LANGUAGE.md','BINARY.md','versions.json','README.md','setup.cfg'):
                shutil.copyfile(ROOT/name, root/name)
            subprocess.run([sys.executable,'-ISB','tools/dx.py'],cwd=root,check=True)
            v = verify(root)
            self.assertEqual(subprocess.check_output(
                [sys.executable,'-ISB','dist/rootbit','--version'],cwd=root,text=True).strip(),
                'Rootbit '+v['compiler'])
            v['compiler'] = '0.0.0'
            (root/'versions.json').write_text(json.dumps(v))
            with self.assertRaises(ValueError):
                verify(root)
