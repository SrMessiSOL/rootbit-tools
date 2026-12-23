"""Offline C07/C08 cross-check. Never execute a workflow or extract packages."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bench38.c07_four import compare

REPORT = ROOT / 'reports/c08/4.0.0'
WORKFLOW = '19cbdfda8801b3d81f637157fdd659938fc25deab150f9fa4a81af9422c53bc5'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def workflow(data, new, old):
    require(data.count(new.encode()) == 1 and data.count(b'4.0.0') == 2, 'release pins')
    baseline = data.replace(new.encode(), old.encode()).replace(b'4.0.0', b'3.7.3')
    require(digest(baseline) == WORKFLOW, 'unexpected workflow change')


def review(bundle, candidate):
    table = io.StringIO()
    compare(table)
    require(table.getvalue().encode() == (ROOT/'reports/c07/four/comparison.csv').read_bytes(), 'C07 table')
    page = ROOT/'reports/c07/public.md'
    displayed = [line.split('|')[2:6] for line in page.read_text().splitlines()
                 if line.startswith('| ')][1:]
    rows = list(csv.DictReader(io.StringIO(table.getvalue())))
    require(len(displayed) == len(rows) == 7, 'workload count')
    for cells, row in zip(displayed, rows):
        for cell, side in zip(cells, ('root', 'c', 'rust', 'pinocchio')):
            require(float(cell.replace(',', '')) == round(float(row[side]), 2), row['operation'])
    expected, filename = (REPORT/'bundle.sha256').read_text().split()
    require(bundle.name == filename and digest(bundle.read_bytes()) == expected, 'bundle')
    pins = {name: h for h, name in (line.split() for line in
            (REPORT/'SHA256SUMS').read_text().splitlines())}
    with ZipFile(bundle) as archive:
        files = archive.namelist()
        require(len(files) == len(set(files)), 'duplicate entry')
        require(sorted(f for f in files if f.startswith('dist/')) ==
                sorted('dist/'+name for name in pins) and len(pins) == 8, 'inventory')
        for name, h in pins.items():
            require(digest(archive.read('dist/'+name)) == h, name)
        for path in (ROOT/'reports/c07').rglob('*'):
            if path.is_file() and path != page:
                require(archive.read(path.relative_to(ROOT).as_posix()) == path.read_bytes(), path)
    old = json.loads((REPORT/'channels.json').read_bytes())['wheel']
    workflow(candidate.read_bytes(), pins['rootbit_solana-4.0.0-py3-none-any.whl'], old)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    review(args.bundle, args.candidate)
    print('C07 evidence, 8 release files and workflow match the local review.')
