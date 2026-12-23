"""Export a single seed or compare two complete kernel replays, using data only."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from .shared39 import LABELS, require


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt(folder, seed):
    require(seed.isdecimal() and str(int(seed)) == seed and int(seed)<2**64)
    root = folder/seed
    inputs, results = root/'full.csv', root/'rootbit.csv'
    program = folder/'candidate.so'
    pin = sha(program)
    measured = sha(results)
    rows = [r.split() for r in (folder/'root.log').read_text().splitlines()]
    require([r for r in rows if r[0]==seed] == [[seed,'rootbit',pin,measured]])
    size = program.stat().st_size
    with inputs.open() as f:
        source = csv.reader(f)
        for i in range(140000):
            row = next(source)
            require(len(row)==17 and (int(row[0]),int(row[1]))==(i%10000,i//10000+1))
            require(row[11]=='1')
        require(next(source,None) is None)
    with results.open() as f:
        reader = csv.reader(f)
        require(next(reader)==['impl','group','operation','case','cu','bytes'])
        operations = []
        for opcode in range(1,15):
            costs = []
            for case in range(10000):
                tag,group,op,index,cu,length = next(reader)
                require((tag,group,int(op),int(index))==('rootbit','full',opcode,case))
                require(int(length)==size and 0<int(cu)<=1400000)
                costs.append(int(cu))
            costs.sort()
            operations.append(dict(opcode=opcode,count=len(costs),total=sum(costs),
                                   p95=costs[9499],maximum=costs[-1]))
        require(next(reader,None) is None)
    return dict(schema='rootbit/finance-replay/1',seed=seed,corpus=sha(inputs),
                elf=pin,bytes=size,measurements=measured,operations=operations)


def compare(a,b):
    require(a['schema']==b['schema']=='rootbit/finance-replay/1')
    require(a['seed']==b['seed'] and a['corpus']==b['corpus'])
    for doc in (a,b):
        require(len(doc['operations'])==14)
        for field in ('corpus','elf','measurements'):
            require(len(doc[field])==64 and bytes.fromhex(doc[field]).hex()==doc[field])
        for i,row in enumerate(doc['operations'],1):
            require(row['opcode']==i and row['count']==10000)
            for k in ('total','p95','maximum'):
                require(type(row[k]) is int and row[k]>0)
            require(row['p95']<=row['maximum']<=1400000)
            require(9499+500*row['p95']+row['maximum']<=row['total']
                    <=9500*row['p95']+500*row['maximum'])
    return {LABELS[i]: (x['total']-y['total'])/10000
            for i,(x,y) in enumerate(zip(a['operations'],b['operations']))}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(required=True,dest='action')
    export = subs.add_parser('export')
    export.add_argument('folder',type=Path)
    export.add_argument('seed')
    diff = subs.add_parser('compare')
    diff.add_argument('receipts',type=Path,nargs=2)
    args = parser.parse_args()
    if args.action == 'export':
        result = receipt(args.folder,args.seed)
    else:
        for p in args.receipts:
            require(p.stat().st_size<=65536)
        result = compare(*(json.loads(p.read_bytes()) for p in args.receipts))
    print(json.dumps(result,indent=2))
