"""Run only in C01's offline disposable root with the pinned historical wheel."""
import hashlib
import json
from pathlib import Path
import sys

wheel = Path('/data/rootbit_solana-3.7.3-py3-none-any.whl')
if hashlib.sha256(wheel.read_bytes()).hexdigest() != '61888b9520187e9b197e7826af21c5f5b4e3123d92a8491fa39a6a65920a3d6a':
    raise ValueError('unexpected reference compiler')
sys.path.insert(0, str(wheel))
from rb import ir, codec

sources = [
'''program math
input x:u64 y:u64
account state mut owned amount:u64
fn plus(a,b) = a + b
invariant state.amount >= 0
ensures state.amount <= 99
let a = plus(x,y)
var b = (a - 1) * 2 / 3 % 4
require x != 0 else 23
if x == y
b = x & y | x ^ y
else
b = 18446744073709551615
end
prove x > 0
require b < 100
state.amount = b
accept
''',
'''program payment
account vault mut owned
callee dest "11111111111111111111111111111111"
pda vault = ["seed",vault.key]
invoke(dest,read(vault),u8(1))
accept
''',
'''program release
account vault mut owned
account receiver mut
close(vault,receiver)
accept
''',
'program old\n\ninput x:u8\nrequire x <= 255\naccept\n'
]
print(json.dumps([dict(source=s,ir=ir.encode(s).hex(),tokens=codec.encode(s).hex()) for s in sources],indent=2))
