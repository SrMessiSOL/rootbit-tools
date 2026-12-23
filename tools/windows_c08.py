"""Run the packaged extension in a disposable Windows VS Code profile."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

def main(dist):
    root = Path(tempfile.mkdtemp(prefix='RootbitCheck-'))
    print(root,flush=True)
    code = Path(os.environ['LOCALAPPDATA'])/'Programs/Microsoft VS Code/Code.exe'
    env = dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONNOUSERSITE='1')
    env.pop('ELECTRON_RUN_AS_NODE',None)
    def run(*args):
        return subprocess.check_output(args,cwd=root,env=env,text=True,timeout=90)
    wheel,=dist.glob('*.whl')
    vsix,=dist.glob('*.vsix')
    manifest=Path(__file__).resolve().parents[1]/'reports/c08/4.0.0/SHA256SUMS'
    pins={n:h for h,n in (line.split() for line in manifest.read_text().splitlines())}
    for file in (vsix,wheel):
        if hashlib.sha256(file.read_bytes()).hexdigest()!=pins[file.name]:
            raise ValueError('candidate artifact drift')
    run(sys.executable,'-I','-m','venv','venv')
    scripts=root/'venv/Scripts'
    run(scripts/'python.exe','-I','-m','pip','install','--no-index','--no-deps',wheel)
    cli=scripts/'rootbit.exe'
    version=run(cli,'--version').strip()
    print(version,flush=True)
    with ZipFile(vsix) as z:
        z.extractall(root/'unpacked')
    (root/'extensions').mkdir()
    user=root/'user'
    (user/'User').mkdir(parents=True)
    settings={'rootbit.compiler':str(cli),'update.mode':'none','telemetry.telemetryLevel':'off',
              'extensions.autoUpdate':False,'extensions.autoCheckUpdates':False,
              'files.autoSave':'off','workbench.startupEditor':'none'}
    (user/'User/settings.json').write_text(json.dumps(settings))
    script=root/'editor_c08.js'
    script.write_bytes(Path(__file__).with_name(script.name).read_bytes())
    (root/'case.root').write_text('program demo\nbad statement\naccept\n')
    with (root/'editor.log').open('w') as log:
        proc=subprocess.Popen([code,'--user-data-dir='+str(user),'--extensions-dir='+str(root/'extensions'),
            '--extensionDevelopmentPath='+str(root/'unpacked/extension'),'--extensionTestsPath='+str(script),
            '--disable-telemetry','--disable-updates','--skip-welcome','--skip-release-notes','--disable-gpu'],
            cwd=root,env=env,stdout=log,stderr=log)
        result=root/'result.json'
        for _ in range(90):
            time.sleep(1)
            if result.exists():break
            if proc.poll() is not None:raise RuntimeError('editor exited before test')
        proof=json.loads(result.read_text())
        proof.update(cli=version,python=sys.version.split()[0],vsix=hashlib.sha256(vsix.read_bytes()).hexdigest(),
                     wheel=hashlib.sha256(wheel.read_bytes()).hexdigest())
        print(json.dumps(proof),flush=True)
        if not proof.get('passed'):raise RuntimeError('editor test failed')
        if proc.wait(timeout=30):raise RuntimeError('editor exited unsuccessfully')

if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
