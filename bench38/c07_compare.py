"""Validate two local LiteSVM summaries and bind each to the reviewed build pins."""
import csv
from pathlib import Path
import sys

from .cpi40 import CASES
from .select40 import digest
from .shared39 import require

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'reports/c07'
RUNTIME = ('runner','spl_token-3.5.0.so','spl_token_2022-11.0.0.so')


def program(case):
    return ('epoch_fee' if case.startswith('epoch_') else case)+'.root.so'


def read_rows(path):
    rows = {}
    with path.open() as f:
        for name,n,total,peak,errors in csv.reader(f):
            require(name in CASES and name not in rows)
            n,total,peak,errors = map(int,(n,total,peak,errors))
            require(n==100000 and errors==2 and 0<peak<=total<=peak*n)
            rows[name] = (n,total,peak,errors)
    require(set(rows)==set(CASES))
    return rows


def compare(work,output):
    pins = {name:sha for sha,name in (line.split() for line in
            (ROOT/'reports/4.0-dev6/cpi-pins.txt').read_text().splitlines())}
    builds = {name:sha for sha,name in (line.split() for line in
              (REPORT/'c-pins.txt').read_text().splitlines())}
    sides = {}
    for tag,repeat,expected in [('root','root-rebuild',pins),('c','rebuilt',builds)]:
        folder = work/tag
        for name in RUNTIME:
            require(digest(folder/name)==pins[name])
        for filename in set(map(program,CASES)):
            require(digest(folder/filename)==expected[filename]==digest(work/repeat/filename))
        sides[tag] = read_rows(folder/'summary.csv')
    with (ROOT/'reports/4.0-dev6/cpi.csv').open() as f:
        reference = {r['operation']:(int(r['total']),int(r['maximum'])) for r in csv.DictReader(f)}
    writer = csv.writer(output,lineterminator='\n')
    writer.writerow(['operation','accepted_each','rejected_each','rootbit_mean','c_mean',
                     'rootbit_max','c_max','rootbit_bytes','c_bytes','c_minus_rootbit'])
    for name in CASES:
        n,a,p,r = sides['root'][name]
        _,b,q,_ = sides['c'][name]
        require(reference[name]==(a,p))
        sizes = [(work/tag/program(name)).stat().st_size for tag in ('root','c')]
        writer.writerow([name,n,r,a/n,b/n,p,q,*sizes,(b-a)/n])


if __name__=='__main__':
    compare(Path(sys.argv[1]),sys.stdout)
