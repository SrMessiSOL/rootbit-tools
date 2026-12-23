"""Serialize the fixed-account local test ABI for LiteSVM, keeping u64 precision."""
from .dev import fields
from .language import check


def pack(program,case):
    check(not program.pdas and not any(w[0]=='invoke' for _,w in program.body),
          'Browser fixtures support fixed accounts without PDA or CPI.')
    inputs=bytearray(program.input_size)
    fields(inputs,0,program.inputs,case.get('inputs',{}))
    accounts=bytearray()
    for name,a in program.accounts.items():
        check(a.size is not None and a.flags<={'mut','owned','signer'} and a.size<65536,
              'Expected fixed data accounts')
        signed='signer' in a.flags and name not in case.get('unsigned',[])
        raw=bytearray(a.size+88)
        fields(raw,0,a.fields,case['accounts'][name])
        accounts.append(int(signed)+2*int('mut' in a.flags))
        accounts.extend(a.size.to_bytes(2,'little'))
        accounts.extend(raw[88:])
    return bytes(inputs),bytes(accounts)


def writable_state(program, state):
    """Encode successful simulator fields in instruction account order."""
    writes=[]
    for name,a in program.accounts.items():
        if 'mut' not in a.flags:
            continue
        raw=bytearray(a.size+88)
        fields(raw,0,a.fields,{k:state[name+'.'+k] for k in a.fields})
        writes.append((name,bytes(raw[88:])))
    return writes
