"""Independent checked-integer interpreter for the pinned finance source subset."""
import ast
from functools import lru_cache
from hashlib import sha256
import json
import operator
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MAX = 2**64-1
SCALE = 10**18
OPS = {ast.Add:operator.add, ast.Sub:operator.sub, ast.Mult:operator.mul,
       ast.Div:operator.floordiv, ast.Mod:operator.mod, ast.Eq:operator.eq,
       ast.Lt:operator.lt, ast.LtE:operator.le, ast.Gt:operator.gt, ast.GtE:operator.ge}


class Reject(Exception):
    pass


def checked(x):
    if not 0 <= x <= MAX:
        raise Reject
    return x


def value(node,env):
    if isinstance(node,ast.Name):
        return env[node.id]
    if isinstance(node,ast.Constant):
        return checked(node.value)
    if isinstance(node,ast.Compare):
        return OPS[type(node.ops[0])](value(node.left,env),value(node.comparators[0],env))
    if isinstance(node,ast.BinOp):
        return checked(OPS[type(node.op)](value(node.left,env),value(node.right,env)))
    if not isinstance(node,ast.Call):
        raise ValueError(ast.dump(node))
    args = [value(arg,env) for arg in node.args]
    if node.func.id == 'pow_scaled':
        power,k = args
        result = SCALE
        while k:
            if k&1:
                result = result*power//SCALE
            power = power*power//SCALE
            k >>= 1
        return result
    x,y,d = args
    bias = {'muldiv':0,'muldiv_up':d-1,'muldiv_strict':-1}[node.func.id]
    return checked((x*y+bias)//d)


@lru_cache(None)
def parse(text):
    return ast.parse(text,mode='eval').body


def program():
    rows = (ROOT/'bench38/finance.root').read_text().splitlines()[3:]
    start,end = rows.index('for j in 0..2'),rows.index('done')
    return rows[:start]+rows[start+1:end]*2+rows[end+1:]


def oracle(rows,inputs):
    env = dict(zip(['op',*'abcdefghi'],inputs))
    active = [True]
    try:
        for row in rows:
            if row.startswith('if '):
                active.append(active[-1] and value(parse(row[3:]),env))
            elif row=='else':
                active[-1] = active[-2] and not active[-1]
            elif row=='end':
                active.pop()
            elif active[-1]:
                if row.startswith('require '):
                    if not value(parse(row[8:]),env):
                        raise Reject
                elif row=='accept' and len(active)==1:
                    return [0]+[env['out.'+n] for n in ('status',*'pqrst')]
                else:
                    lhs,rhs = row.split(' = ')
                    env[lhs.split()[-1]] = value(parse(rhs),env)
    except (Reject,ZeroDivisionError):
        return [1]+[0xa5a5a5a5a5a5a5a5]*6
    raise ValueError('missing accept')


def cases(seed):
    rng = random.Random(seed)
    bases = [[10**7,1,10000,25,50],[1,2,1,MAX],
             [5000,10000,10,10,100,500000,3000],[5000,10000,10,10,100,890000000,3000],
             [50,60,10,20,30,1],[1,MAX,100,3,1,1],[MAX,91492610144],
             [2,500000,65535,1,200,0,65535,100,100],[0,2,3,4,5,20],
             [12,3,4,5,30,1,1,1],[10,10,10,20,2000,1],[0,500,1000,32768,2,1],
             [1,2,3,4,5,6,7,8,9],[1,2,3,4,5]]
    for op,base in enumerate(bases,1):
        base += [0]*(9-len(base))
        yield [op]+base
        for n in [0,1,2**32-1,2**42-1,2**42,2**63,MAX]:
            yield [op]+[n]*9
            for i in range(9):
                yield [op]+base[:i]+[n]+base[i+1:]
        for _ in range(80):
            yield [op]+[rng.randrange(1<<rng.choice((1,8,32,64))) if rng.randrange(3)==0 else x for x in base]
    for op in [0,15,MAX]:
        yield [op]+[0]*9


def replay(runner,image):
    seed = 40401
    rows = program()
    inputs = list(cases(seed))
    data = ''.join(' '.join(map(str,row))+'\n' for row in inputs).encode()
    result = subprocess.check_output([runner,image],input=data,timeout=120)
    counts = {}
    for row,line in zip(inputs,result.splitlines(),strict=True):
        actual = list(map(int,line.split()))
        expected = oracle(rows,row)
        if actual != expected:
            raise ValueError((row,actual,expected))
        counts.setdefault(str(row[0]),[0,0])[actual[0]] += 1
    return dict(seed=seed,elf=sha256(Path(image).read_bytes()).hexdigest(),cases=len(inputs),
                accepted_rejected=counts,inputs=sha256(data).hexdigest(),states=sha256(result).hexdigest())


if __name__=='__main__':
    print(json.dumps(replay(*sys.argv[1:]),indent=2))
