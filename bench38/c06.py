"""Bind per-input CU measurements to the local C06 control and archived pins."""
import csv
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib
from .shared39 import SEED, PEER, require

REPORTS = Path(__file__).resolve().parents[1]/'reports'
TAGS = ('rootbit','crust','lean','rust','c','quasar','pinocchio','rattle',
        'typesol','assembly','sated','anchor')
ROW = struct.Struct('<12I')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pins():
    historical = json.loads((REPORTS/'c06/archive.json').read_bytes())['tags']
    historical['rootbit'] = json.loads((REPORTS/'c05/verified/reuse.json').read_bytes())['elf']
    require(set(historical)==set(TAGS))
    return historical


def index(seeds, lines, expected):
    require(len(seeds)==len(set(seeds))==10)
    require(all(s.isdecimal() and str(int(s))==s and int(s)<2**64 for s in seeds))
    excluded = {SEED}
    for file in REPORTS.glob('4.0-dev*/seeds'):
        excluded.update(file.read_text().split())
    require(not excluded.intersection(seeds))
    found = {}
    for line in lines:
        seed,tag,pin,digest = line.split()
        require(seed in seeds and tag in TAGS and expected[tag]==pin)
        require((seed,tag) not in found)
        found[seed,tag] = digest
    require(len(found)==120)
    return found


def inputs(data, seen):
    lines = data.splitlines()
    require(len(lines)==140000)
    for i,line in enumerate(lines):
        fields = line.split(b',')
        require(len(fields)==17 and fields[11]==b'1')
        require(int(fields[0])==i%10000 and int(fields[1])==1+i//10000)
        key = hashlib.sha256(b','.join(fields[1:11])).digest()
        require(key not in seen)
        seen.add(key)


def pack(folder, dst):
    expected = pins()
    seeds = (folder/'seeds').read_text().split()
    traces = index(seeds,(folder/'run.log').read_text().splitlines(),expected)
    report = json.loads((folder/'results.json').read_bytes())
    sizes = {r['sha256']:r['bytes'] for r in report['results']}
    require(len(report['results'])==12 and set(sizes)==set(expected.values()))
    require(set(seeds)==set(report['inputs']) and report['samples_per_operation']==100000)
    require(sha((folder/'candidate.so').read_bytes())==expected['rootbit'])
    seen = set()
    scores = [[0]*3 for _ in range(14)]
    totals = [[0]*12 for _ in range(14)]
    manifest = {}
    for seed in seeds:
        data = (folder/seed/'full.csv').read_bytes()
        require(sha(data)==report['inputs'][seed])
        inputs(data,seen)
        series = []
        for tag in TAGS:
            raw = (folder/seed/(tag+'.csv')).read_bytes()
            require(sha(raw)==traces[seed,tag])
            header,*lines = raw.splitlines()
            require(header==b'impl,group,operation,case,cu,bytes' and len(lines)==140000)
            label = ('rootbit' if tag=='crust' else tag).encode()
            size = sizes[expected[tag]]
            costs = []
            for i,row in enumerate(lines):
                name,group,op,case,cu,length = row.split(b',')
                require(name==label and group==b'full' and int(length)==size)
                require(int(op)==1+i//10000 and int(case)==i%10000 and int(cu)>0)
                costs.append(int(cu))
            series.append(costs)
        block = bytearray()
        for i,values in enumerate(zip(*series,strict=True)):
            fastest = min(values[1:])
            scores[i//10000][1+(values[0]>fastest)-(values[0]<fastest)] += 1
            block.extend(ROW.pack(*values))
        for op in range(14):
            for j,col in enumerate(series):
                totals[op][j] += sum(col[op*10000:(op+1)*10000])
        blob = zlib.compress(block,6)
        (dst/(seed+'.cu.z')).write_bytes(blob)
        manifest[seed] = dict(raw=sha(block),compressed=sha(blob),inputs=sha(data))
    with (folder/'operations.csv').open() as f:
        rows = list(csv.DictReader(f))
    labels = {r['sha256']:r['name'] for r in report['results']}
    for row,counts,values in zip(rows,scores,totals,strict=True):
        require([int(row[k]) for k in ('wins','ties','losses')]==counts)
        require(all(float(row[labels[expected[tag]]])==v/100000 for tag,v in zip(TAGS,values)))
    require(list(map(sum,zip(*scores)))==report['wins_ties_losses'])
    strict = sum(row[0]<min(row[1:]) for row in totals)
    require(strict==report['outright_operations'])
    return dict(columns=TAGS,elf=expected,batches=manifest,unique=len(seen),
                strict=strict,crust_target_sha256=PEER,crust_target_used=expected['crust']==PEER)


if __name__=='__main__':
    print(json.dumps(pack(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
