"""Render checked program metadata as portable Markdown."""
import json


def markdown(abi):
    rows = ['# '+abi['program'], '', f"ABI `{abi['format']}` · {abi['instructionBytes']} instruction bytes"]

    def fields(items):
        for f in items:
            rows.append(f"- `{f['name']}` · `{f['type']}` at byte {f['offset']}")
        if not items:
            rows.append('No declared fields.')

    rows.extend(['', '## Instruction data', ''])
    fields(abi['inputs'])
    rows.extend(['', '## Accounts in transaction order'])
    for index, acc in enumerate(abi['accounts']):
        rows.extend(['', f"### {index}. {acc['name']}", '',
                     ('Writable' if acc['writable'] else 'Read only')+
                     (' · signature required' if acc['signer'] else ' · no signature required')])
        if acc['flags']:
            rows.append('Flags – '+', '.join(acc['flags']))
        if acc['address']:
            rows.append('Address – `'+acc['address']+'`')
        rows.append('')
        fields(acc['fields'])
    for key in ('pdas','errors','ranges','rangeFields','enums','enumFields','arrays'):
        if abi.get(key):
            rows.extend(['','## '+key,'','```json',json.dumps(abi[key],indent=2,sort_keys=True),'```'])
    return '\n'.join(rows)+'\n'
