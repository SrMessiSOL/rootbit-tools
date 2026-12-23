"""Offline smoke test for two trusted, clean preview exports."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def compare(left,right):
    def inventory(folder):
        result = {}
        for file in sorted(folder.iterdir()):
            if file.name!='rootbit' and file.name!='SHA256SUMS' and file.suffix not in {'.zip','.whl','.vsix'}:
                raise ValueError(file)
            if file.name!='SHA256SUMS':
                with ZipFile(file) as z:
                    if z.testzip() or len(z.namelist())!=len(set(z.namelist())):
                        raise ValueError(file)
            result[file.name]=sha256(file.read_bytes()).hexdigest()
        return result
    files=inventory(left)
    if left.resolve()==right.resolve() or files!=inventory(right) or len(files)!=8:
        raise ValueError('clean preview inventories differ or are incomplete')
    pins={name:h for h,name in (line.split() for line in
          (ROOT/'reports/4.0-dev6/cpi-pins.txt').read_text().splitlines())}
    sources=sorted((ROOT/'bench38/programs').glob('*.root'))+[
        ROOT/'verified/tokens'/name for name in ('epoch_fee.root','custody_fees.root')]
    if len(sources)!=6:
        raise ValueError('unexpected source inventory')
    with TemporaryDirectory() as tmp:
        for folder in (left.resolve(),right.resolve()):
            wheel,=folder.glob('*.whl')
            for command in ([str(folder/'rootbit')],['-c',
                    'import sys; sys.path.insert(0,sys.argv.pop(1)); import rootbit; rootbit.main()',str(wheel)]):
                for src in sources:
                    out=Path(tmp)/(src.name+'.so')
                    subprocess.run([sys.executable,'-SB',*command,str(src),'-o',str(out)],
                                   cwd=tmp,check=True,stdout=subprocess.PIPE,timeout=60)
                    if sha256(out.read_bytes()).hexdigest()!=pins[out.name]:
                        raise ValueError(src)
                    out.unlink()
    return files


if __name__=='__main__':
    for name,digest in compare(*map(Path,sys.argv[1:])).items():
        print(digest,name,sep='  ')
