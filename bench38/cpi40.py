"""Validate an independent tokenbench38 run and its locally rebuilt ELFs."""
from pathlib import Path
import csv
import sys
from .select40 import digest
from .shared39 import require

CASES=('swap','stake','repay','fill','epoch_old','epoch_new','custody_fees')


def check_run(folder,output):
    pins={name:pin for pin,name in (s.split() for s in (folder/'pins').read_text().splitlines())}
    for name in ('runner','spl_token-3.5.0.so','spl_token_2022-11.0.0.so'):
        require(pins[name]==digest(folder/name))
    with (folder/'summary.csv').open() as f:
        rows=list(csv.reader(f))
    require(len(rows)==len(CASES) and {r[0] for r in rows}==set(CASES))
    table=[]
    for name,n,total,maximum,errors in rows:
        program=('epoch_fee' if name.startswith('epoch_') else name)+'.root.so'
        require(digest(folder/program)==pins[program]==digest(folder/'rebuilt'/program))
        count=int(n)
        require(count==100000 and int(errors)==2 and 0<int(total)<=int(maximum)*count)
        table.append([name,program,count,int(total),int(total)/count,int(maximum),int(errors),pins[program]])
    writer=csv.writer(output,lineterminator='\n')
    writer.writerow(['operation','program','count','total','mean','maximum','rejected','sha256'])
    writer.writerows(sorted(table,key=lambda r:CASES.index(r[0])))


if __name__=='__main__':
    check_run(Path(sys.argv[1]),sys.stdout)
