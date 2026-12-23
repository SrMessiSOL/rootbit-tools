"""Check compact C06 receipts offline, without loading any Solana programs."""
from collections import Counter
import csv
import json
from pathlib import Path
import zlib

from .c06 import REPORTS, ROW, TAGS, index, pins, sha
from .shared39 import PEER, require


def check_block(blob, item):
    require(sha(blob)==item['compressed'])
    decoder = zlib.decompressobj()
    data = decoder.decompress(blob, ROW.size*140000+1)
    require(decoder.eof and not decoder.unused_data and len(data)==ROW.size*140000)
    require(sha(data)==item['raw'])
    return data


def verify(root):
    manifest = json.loads((root/'manifest.json').read_bytes())
    report = json.loads((root/'results.json').read_bytes())
    expected = pins()
    require(manifest['columns']==list(TAGS) and manifest['elf']==expected)
    require(manifest['unique']==1400000 and report['samples_per_operation']==100000)
    seeds = (root/'seeds').read_text().split()
    receipts = index(seeds,(root/'receipts.txt').read_text().splitlines(),expected)
    require(set(seeds)==set(manifest['batches'])==set(report['inputs']))
    results = {r['sha256']:r for r in report['results']}
    require(len(report['results'])==12 and set(results)==set(expected.values()))
    hist = [Counter() for _ in TAGS]
    totals = [[0]*12 for _ in range(14)]
    outcomes = [[0]*3 for _ in range(14)]
    for seed in seeds:
        item = manifest['batches'][seed]
        require(item['inputs']==report['inputs'][seed])
        data = check_block((root/(seed+'.cu.z')).read_bytes(),item)
        for i,values in enumerate(ROW.iter_unpack(data)):
            best = min(values[1:])
            outcomes[i//10000][1+(values[0]>best)-(values[0]<best)] += 1
            for j,v in enumerate(values):
                totals[i//10000][j] += v
                hist[j][v] += 1
        # Recreate each original CSV exactly, including the harness alias.
        for j,col in enumerate(zip(*ROW.iter_unpack(data))):
            tag = TAGS[j]
            label = 'rootbit' if tag=='crust' else tag
            size = results[expected[tag]]['bytes']
            rows = ''.join(f'{label},full,{i//10000+1},{i%10000},{v},{size}\n'
                           for i,v in enumerate(col))
            require(sha(('impl,group,operation,case,cu,bytes\n'+rows).encode())==receipts[seed,tag])
    for j,tag in enumerate(TAGS):
        row = results[expected[tag]]
        require(min(hist[j])>0 and max(hist[j])==row['maximum'])
        require(sum(v[j] for v in totals)/1400000==row['mean'])
        threshold = 1330000
        for v,n in sorted(hist[j].items()):
            threshold -= n
            if threshold<=0:
                require(v==row['p95'])
                break
    with (root/'operations.csv').open() as f:
        for row,counts,values in zip(csv.DictReader(f),outcomes,totals,strict=True):
            require([int(row[k]) for k in ('wins','ties','losses')]==counts)
            for tag,v in zip(TAGS,values):
                require(float(row[results[expected[tag]]['name']])==v/100000)
    require(list(map(sum,zip(*outcomes)))==report['wins_ties_losses'])
    strict = sum(row[0]<min(row[1:]) for row in totals)
    require(strict==manifest['strict']==report['outright_operations'])
    require(manifest['crust_target_sha256']==PEER)
    require(manifest['crust_target_used']==(expected['crust']==PEER))
    return dict(verified_csv=120, strict=strict, target_crust=expected['crust']==PEER)


if __name__=='__main__':
    print(verify(REPORTS/'c06/control'))
