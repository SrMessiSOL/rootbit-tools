"""Run against one source tree at a time with the chosen tree on PYTHONPATH."""
from rb.ir import encode
from rb.language import Program
from rb.compiler import Compiler

for expr in ('rate','rate + 0','rate - 0','rate * 1','rate / 1','rate | 0','rate ^ 0','(rate + 1) * 1'):
    source=f'program fees\ninput rate:u64\naccount config mut owned fee:u64\nconfig.fee = {expr}\naccept\n'
    elf,_=Compiler(Program(encode(source))).build()
    print(expr,len(elf))
