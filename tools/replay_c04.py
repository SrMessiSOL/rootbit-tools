"""Build the unsigned LiteSVM oracle offline, then compare the pinned receipt."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]


def run():
    abi=ROOT/'protocols/rootbit-abi-1'
    with tempfile.TemporaryDirectory() as folder:
        work=Path(folder)
        for name in ('Cargo.lock','execute.rs'):
            shutil.copyfile(abi/name,work/name)
        shutil.copyfile(ROOT/'tools/finance_c04.rs',work/'finance.rs')
        (work/'Cargo.toml').write_text((abi/'Cargo.toml').read_text()+
            '\n[[bin]]\nname="finance"\npath="finance.rs"\n')
        subprocess.run(['cargo','build','--offline','--locked','--bin','finance'],cwd=work,check=True)
        image=work/'finance.so'
        subprocess.run([sys.executable,'-B','rootbit.py','--finance40','claim40',
                        'bench38/finance.root','-o',image],cwd=ROOT,check=True)
        import os
        target=Path(os.environ.get('CARGO_TARGET_DIR',work/'target'))
        if not target.is_absolute():
            raise ValueError('use an absolute target directory')
        result=subprocess.check_output([sys.executable,'-B','tools/routes_c04.py',
                                        target/'debug/finance',image],cwd=ROOT)
        if json.loads(result)!=json.loads((ROOT/'reports/c04/routes.json').read_bytes()):
            raise ValueError('different finance receipt')
        print(result.decode())


if __name__=='__main__':
    run()
