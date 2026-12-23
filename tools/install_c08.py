"""Exercise offline wheel installation, C01 migration and rollback in empty environments."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from migrate_c01 import PINS, digest, require, run

ROOT = Path(__file__).resolve().parents[1]


def verify(old,dist,pip):
    require(pip.is_file() and pip.name.startswith('pip-') and pip.suffix=='.whl','pip wheel')
    require(digest(pip.read_bytes())=='382ff9f685ee3bc25864f820aa50505825f10f5458ffff07e30a6d96e5715cab','pip pin')
    require(digest((old/'rootbit-dx-1.2.zip').read_bytes())==
            'f95de0109fc16948d9f384ab3e4cb029cd8e1407d1e385d3ed99903f49e19b4a','starter pin')
    candidate = json.loads((ROOT/'versions.json').read_text())['compiler']
    hashes = {name:h for h,name in (x.split() for x in
              (ROOT/'reports/c08/4.0.0/SHA256SUMS').read_text().splitlines())}
    pins = {'3.7.3':PINS['3.7.3'],candidate:hashes[f'rootbit_solana-{candidate}-py3-none-any.whl']}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        with ZipFile(old/'rootbit-dx-1.2.zip') as kit:
            for member in kit.namelist():
                if member.startswith('starters/'):
                    kit.extract(member,folder)
        commands = {}
        for version,src in zip(pins,[old,dist],strict=True):
            name=f'rootbit_solana-{version}-py3-none-any.whl'
            data=(src/name).read_bytes()
            require(digest(data)==pins[version],'wheel SHA-256')
            (folder/name).write_bytes(data)
            env=folder/version
            subprocess.run([sys.executable,'-I','-m','venv','--without-pip',env],check=True)
            commands[version]=env/'bin/rootbit'
        def install(target,version):
            wheel=folder/f'rootbit_solana-{version}-py3-none-any.whl'
            command=[folder/target/'bin/python','-I']
            boot="import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module('pip',run_name='__main__')"
            pipcmd=[*command,'-c',boot,pip,'--isolated','--no-cache-dir','--disable-pip-version-check']
            subprocess.run([*pipcmd,'install','-q','--no-index','--no-deps',wheel],check=True,cwd=tmp)
            subprocess.run([*pipcmd,'check'],check=True,cwd=tmp,stdout=subprocess.PIPE)
            result=subprocess.check_output([commands[target],'--version'],text=True,cwd=tmp).strip()
            require(result=='Rootbit '+version,'entrypoint mismatch')
        for v in pins:
            install(v,v)
        report=run(folder,pins,commands)
        for v in (candidate,'3.7.3'):
            install('3.7.3',v)
        require(report==run(folder,pins,commands),'rollback drift')
        report.update(rollback=True,pip_sha256=digest(pip.read_bytes()),python=sys.version.split()[0])
        return report


if __name__=='__main__':
    print(json.dumps(verify(*(Path(a).resolve() for a in sys.argv[1:])),indent=2,sort_keys=True))
