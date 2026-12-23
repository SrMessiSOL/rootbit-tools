"""C07 offline cross-checks. Main trials and authority sensitivity stay separate."""
import csv
import re
import sys
from pathlib import Path

from .c07_compare import CASES, REPORT, RUNTIME, program, read_rows
from .c07_sweep import sweep
from .select40 import digest
from .shared39 import require

SIDES = ('root','c','rust','pinocchio')
FOUR = REPORT/'four'
TOKEN = CASES[4:]
NEGATIVES = ('decimals','wrong_mint','wrong_authority','frozen','no_config',
             'missing_amount','withheld_overflow','balance_overflow','zero','insufficient')


def matrix(folder,side):
    with (folder/f'{side}-matrix.csv').open() as f:
        require(list(csv.reader(f))==[[op,'84',str(10+(op=='custody_fees'))] for op in TOKEN])
    expected = {(op,reason) for op in TOKEN for reason in NEGATIVES}
    expected.add(('custody_fees','fee_mismatch'))
    for line in (folder/f'{side}-rejections.txt').read_text().splitlines():
        name,case,error = line.split(',',2)
        require((name,case) in expected)
        expected.remove((name,case))
        require(re.fullmatch(r'InstructionError\(0, (Custom\([0-9]+\)|InvalidAccountData)\)',error))
    require(not expected)


def trial(side):
    return REPORT if side in ('root','c') else FOUR


def check_builds(work):
    runtime = {name:h for h,name in (s.split() for s in
               (REPORT.parent/'4.0-dev6/cpi-pins.txt').read_text().splitlines())}
    matrix_pin = (FOUR/'matrix-pins.txt').read_text().split()[0]
    require(digest(work/'matrix/runner')==matrix_pin)
    for side in SIDES:
        folder = work/'matrix'/side
        pins = runtime if side=='root' else {name:h for h,name in (s.split() for s in
                    (trial(side)/f'{side}-pins.txt').read_text().splitlines())}
        require(digest(folder/'runner')==matrix_pin)
        require(digest(folder/'matrix.csv')==digest(FOUR/f'{side}-matrix.csv'))
        require(digest(folder/'err')==digest(FOUR/f'{side}-rejections.txt'))
        require(digest(folder/RUNTIME[2])==runtime[RUNTIME[2]])
        for op in TOKEN:
            require(digest(folder/program(op))==pins[program(op)])
        if side in ('root','c'):
            continue
        main = work/side
        probe = work/'sweep'/side
        for name in RUNTIME:
            require(digest(main/name)==runtime[name])
            if name!='runner':
                require(digest(probe/name)==runtime[name])
        require(digest(probe/'runner')==(REPORT/'probe-pins.txt').read_text().split()[0])
        for name in set(map(program,CASES)):
            require(digest(main/name)==digest(work/(side+'-repeat')/name)==pins[name]==digest(probe/name))
        require(read_rows(main/'summary.csv')==read_rows(FOUR/f'{side}-summary.csv'))
        require(sweep(probe/'sweep.csv')==sweep(FOUR/f'{side}-sweep.csv'))


def compare(out):
    for side in SIDES:
        matrix(FOUR,side)
    rows = [read_rows(trial(s)/f'{s}-summary.csv') for s in SIDES]
    probes = [sweep(trial(s)/f'{s}-sweep.csv') for s in SIDES]
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow(['operation',*SIDES,*[s+'_max' for s in SIDES],
                     *[s+'_sweep_mean' for s in SIDES],'root_lower_authorities'])
    for name in CASES:
        values=[]
        for seed in range(1,33):
            entries = [p[seed,name] for p in probes]
            require(len({b for b,_ in entries})==1)
            values.append([v for _,v in entries])
        writer.writerow([name,*[r[name][1]/100000 for r in rows],*[r[name][2] for r in rows],
            *[sum(col)/1024 for col in zip(*values)],sum(v[0]<min(v[1:]) for v in values)])


if __name__=='__main__':
    if len(sys.argv)==2:
        check_builds(Path(sys.argv[1]))
    compare(sys.stdout)
