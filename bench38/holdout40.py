"""Bind the selected training binary to a complete independent evaluation."""
from pathlib import Path
import csv
import json
from .shared39 import SEED, require


def audit(directory, previous):
    selection = json.loads((directory/'selection.json').read_text())
    profiles = selection['profiles']
    winner = min((p for p in profiles if p['bytes']<=selection['budget']),
                 key=lambda p: tuple(p[k] for k in ('mean','p95','maximum','bytes')))
    require(winner['profile']==selection['selected'])
    proof = json.loads((directory/'proof.json').read_text())
    report = json.loads((directory/'results.json').read_text())
    prior = json.loads((previous/'results.json').read_text())
    seeds = (directory/'seeds').read_text().split()
    require(len(seeds)==len(set(seeds))==10 and set(seeds)==set(report['inputs']))
    require(not set(seeds).intersection([SEED,*prior['inputs']]))
    require(len(set(report['inputs'].values()))==10)
    require(not set(report['inputs'].values()).intersection(prior['inputs'].values()))
    pins = {r['sha256']:r['name'] for r in report['results']}
    require(len(pins)==len(report['results'])==12)
    require(pins[proof['elf']]=='Rootbit' and proof['elf']==winner['sha256'])
    require(all(pins[r['sha256']]==r['name'] for r in prior['results'] if r['name']!='Rootbit'))
    traces = [r.split() for r in (directory/'receipts.txt').read_text().splitlines()]
    require(len(traces)==120)
    for seed in seeds:
        require({row[2] for row in traces if row[0]==seed}==set(pins))
    require(report['samples_per_operation']==100000)
    with (directory/'operations.csv').open() as f:
        rows=list(csv.DictReader(f))
    require(len(rows)==len(set(r['operation'] for r in rows))==14)
    totals=[0,0,0]
    outright=0
    for r in rows:
        counts=[int(r[k]) for k in ('wins','ties','losses')]
        require(min(counts)>=0 and sum(counts)==100000)
        totals=[a+b for a,b in zip(totals,counts)]
        outright+=float(r['Rootbit'])<min(float(r[n]) for n in pins.values() if n!='Rootbit')
    require(totals==report['wins_ties_losses'] and outright==report['outright_operations'])
    for result in report['results']:
        require(abs(sum(float(r[result['name']]) for r in rows)/14-result['mean'])<1e-8)
    return winner['sha256']


if __name__=='__main__':
    import sys
    print(audit(Path(sys.argv[1]),Path(sys.argv[2])))
