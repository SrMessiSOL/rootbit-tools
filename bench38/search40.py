"""Screen all 256 profiles, then compare the three finalists on the full training set."""
import argparse
import csv
import json
from pathlib import Path
from rb.profiles40 import SEARCH
from .select40 import digest, select
from .shared39 import SEED, CORPUS, require


def screen(folder, training, budget=5999):
    corpus = training / SEED / 'full.csv'
    require(digest(corpus) == CORPUS)
    with corpus.open('rb') as f:
        sample = b''.join(line for i,line in enumerate(f) if i % 10000 < 128)
    logs = (folder / 'train.log').read_text().splitlines()
    require(len(logs) == len(SEARCH))
    profiles = []
    for name in SEARCH:
        program = folder / (name+'.so')
        raw = folder / name / 'rootbit.csv'
        require((raw.parent/'full.csv').read_bytes() == sample)
        pin = digest(program)
        require(f'{name} rootbit {pin} {digest(raw)}' in logs)
        size = program.stat().st_size
        costs = []
        with raw.open() as f:
            rows = csv.reader(f)
            require(next(rows)==['impl','group','operation','case','cu','bytes'])
            for i,(tag,group,op,case,cu,length) in enumerate(rows):
                require((tag,group,int(op),int(case))==('rootbit','full',1+i//128,i%128))
                require(int(cu)>0 and int(length)==size)
                costs.append(int(cu))
        require(len(costs)==1792)
        profiles.append(dict(profile=name,bytes=size,mean=sum(costs)/len(costs),
                             p95=sorted(costs)[1702],maximum=max(costs),sha256=pin))
    require(len({row['sha256'] for row in profiles})==len(SEARCH))
    eligible = [p for p in profiles if p['bytes']<=budget]
    eligible.sort(key=lambda p:(p['mean'],p['p95'],p['maximum'],p['bytes']))
    require(len(eligible)>=3)
    return dict(seed=SEED, cases_per_operation=128, budget=budget, profiles=profiles,
                finalists=[p['profile'] for p in eligible[:3]])


def finish(folder,training):
    result=screen(folder,training)
    winner=select(training,result['budget'],result['finalists'])
    for row in winner['profiles']:
        require(row['sha256']==digest(folder/(row['profile']+'.so')))
    return winner


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('screen','finish'))
    parser.add_argument('folder',type=Path)
    parser.add_argument('training',type=Path)
    args=parser.parse_args()
    func=screen if args.stage=='screen' else finish
    print(json.dumps(func(args.folder,args.training),indent=2))
