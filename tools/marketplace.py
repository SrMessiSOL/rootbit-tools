"""Prepare a minimal VS Code Marketplace source directory."""
import argparse
import json
from pathlib import Path
import re
import shutil

parser = argparse.ArgumentParser()
parser.add_argument('publisher')
publisher = parser.parse_args().publisher
if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9-]{0,49}', publisher):
    parser.error('expected a publisher ID')
root = Path(__file__).resolve().parents[1]
editor = root/'editor'
manifest = json.loads((editor/'package.json').read_text())
manifest.update(publisher=publisher, license='MIT', homepage='https://rootbit.org/',
                repository=dict(type='git', url='https://github.com/SrMessiSOL/rootbit-tools.git',
                                directory='editor'))
stage = root/'dist'/('marketplace-'+publisher)
stage.mkdir(parents=True, exist_ok=False)
for name in ['extension.js','README.md','language-configuration.json',
             'rootbit.tmLanguage.json','snippets.json']:
    shutil.copyfile(editor/name, stage/name)
shutil.copyfile(root/'LICENSE',stage/'LICENSE')
(stage/'package.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(stage)
