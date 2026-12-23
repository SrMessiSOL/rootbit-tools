"""Compare accepted cases to a pinned external receipt without loading peer code."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

SEED = '10443294274603112228'
CORPUS = '69e890f630112e8590df69e14b05b6e64feaa6d627d9d322d6f1aa667716d2b1'
PEER = 'ebf25f9bc57e8c9a041debb11b0ed428e2e4cecd97845fa6d37bd2cd8bde36b7'
LABELS = ('Wallet', 'Claim', 'Swap (input fee)', 'Swap (output fee)',
          'Add Liquidity', 'Remove Liquidity', 'Pump Curve', 'Fee Schedule',
          'Vesting', 'Vault Coverage', 'Rent Transition', 'Compute Budget',
          'Priority Cost', 'Block Fit')


def require(condition):
    if not condition:
        raise ValueError('incompatible replay or incomplete coverage')


def compare(receipt, folder, output):
    require(receipt.stat().st_size <= 1000000)
    doc = json.loads(receipt.read_bytes())
    require(doc['schema'] == 'crust/native-finance-rematch/v1')
    require(str(doc['seed']) == SEED and doc['corpus_sha256'] == CORPUS)
    require(doc['crust'] == dict(elf_sha256=PEER, elf_bytes=9952))
    data = folder / SEED
    require(hashlib.sha256((data/'full.csv').read_bytes()).hexdigest() == CORPUS)
    peer = {}
    for row in doc['accepted']['per_operation'].values():
        number, cost = row['opcode'], row['crust']['mean']
        require(type(number) is int and number not in peer and row['count'] == 10000)
        require(math.isfinite(cost) and cost > 0)
        peer[number] = cost
    require(set(peer) == set(range(1, 15)))
    size = (folder/'candidate.so').stat().st_size
    digests = [r[2:] for r in map(str.split,(folder/'root.log').read_text().splitlines())
               if r[:2] == [SEED,'rootbit']]
    require(digests == [[hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (folder/'candidate.so', data/'rootbit.csv')]])
    sums = [0]*14
    with (data/'rootbit.csv').open() as source:
        rows = csv.reader(source)
        require(next(rows) == ['impl','group','operation','case','cu','bytes'])
        for i in range(140000):
            tag, group, op, case, cu, length = next(rows)
            require((tag,group,int(op),int(case)) == ('rootbit','full',1+i//10000,i%10000))
            require(int(length) == size and int(cu)>0)
            sums[i//10000] += int(cu)
        require(next(rows,None) is None)
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(['operation','Rootbit measured','Crust reported'])
    for i,name in enumerate(LABELS):
        writer.writerow([name,sums[i]/10000,peer[i+1]])


if __name__ == '__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]),sys.stdout)
