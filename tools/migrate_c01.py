"""C01 historical migration replay. Run in the disposable offline root described in reports/c01."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

PINS = {
    '3.7.3':'61888b9520187e9b197e7826af21c5f5b4e3123d92a8491fa39a6a65920a3d6a',
    '4.0.0.dev6':'789f560afe892ebe173dceec04b71ed8ab0a6ff9ee81af2b1ce3baa487528b62',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sources(folder):
    return {str(p.relative_to(folder)): digest(p.read_bytes())
            for p in sorted(folder.rglob('*')) if p.is_file()
            and p.relative_to(folder).parts[0]!='build'}


def run(root, pins=PINS, installed=None):
    public, candidate = pins
    wheels = {v:root/f'rootbit_solana-{v}-py3-none-any.whl' for v in pins}
    for version, wheel in wheels.items():
        require(digest(wheel.read_bytes()) == pins[version], 'wheel pin mismatch')
        with ZipFile(wheel) as archive:
            require(not archive.testzip(), 'corrupt wheel')

    def cli(version, directory, *args, negative=False):
        boot = 'import sys; sys.path.insert(0,sys.argv.pop(1)); import rootbit; rootbit.main()'
        command = ([installed[version]] if installed else
                   [sys.executable,'-ISB','-c',boot,str(wheels[version])])
        child = subprocess.run([*command,*args],
                               cwd=directory, env={'PATH':'/usr/bin:/bin','HOME':'/nonexistent'},
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        if negative:
            require(child.returncode != 0 and b'integrity' in child.stderr.lower(),
                    'expected package integrity rejection: '+repr(child.stderr))
        elif child.returncode:
            raise ValueError((version,args,child.stderr.decode()))
        return child.stdout

    report = {'wheel_sha256':pins,'projects':{}}
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        cli(public,t,'new','fresh')
        for project in ('amounts','bounded','fresh'):
            source = t/project if project=='fresh' else root/'starters'/project
            initial = sources(source)
            baseline = {}
            results = {}
            for version in (public,candidate):
                target = t/version/project
                shutil.copytree(source,target)
                require(cli(version,target,'--version').decode().strip()=='Rootbit '+version,'version')
                cli(version,target,'check')
                test = cli(version,target,'test')
                cli(version,target,'build','--manifest')
                build = target/'build'
                manifest = json.loads((build/'main.so.manifest.json').read_text())
                require(manifest['compiler']==version, 'wrong compiler identity')
                outputs = {'test':test,'so':(build/'main.so').read_bytes()}
                for fmt in ('rbb','idl','ts','mjs','rs'):
                    cli(version,target,'build','--emit',fmt)
                    outputs[fmt] = (build/('main.'+fmt)).read_bytes()
                require(all(outputs.values()),'missing output')
                require(sources(target)==initial,'source drift')
                if version==public:
                    baseline=outputs
                else:
                    (build/'old.rbb').write_bytes(baseline['rbb'])
                    cli(version,target,'build','build/old.rbb','-o','build/from-old.so')
                    require((build/'from-old.so').read_bytes()==outputs['so'],'IR migration')
                results[version]={k:digest(v) for k,v in outputs.items()}
                if project=='amounts':
                    vendor=next((target/'vendor').glob('*.root'))
                    vendor.write_bytes(vendor.read_bytes()+b'\n')
                    cli(version,target,'check',negative=True)
            require(baseline==outputs,'migration output drift')
            require(sources(source)==initial,'original project modified')
            report['projects'][project]=dict(inputs=initial,artifacts=results,
                differences=[k for k in baseline if baseline[k]!=outputs[k]],
                legacy_ir_rebuild=True,source_preserved=True)
    return report


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
