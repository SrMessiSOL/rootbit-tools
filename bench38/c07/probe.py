"""Produce a local-only authority sweep from the unchanged tokenbench38 runner."""
from pathlib import Path
import sys

source = (Path(__file__).resolve().parents[1]/'src/main.rs').read_text()
loop = 'for name in std::env::args().skip(2) {'
payer = 'Keypair::new_from_array([7; 32]);'
end = '\n}\n\nfn market('
if any(source.count(marker)!=1 for marker in (loop,payer,end)):
    raise ValueError('runner structure changed')
source = source.replace(loop,'for seed in 1u8..=32 {\n    '+loop)
source = source.replace(payer,'''Keypair::new_from_array([seed; 32]);
        let (_, bump) = Address::find_program_address(&[b"vault",payer.pubkey().as_ref()], &pid);
        print!("{seed},{bump},");''')
sys.stdout.write(source.replace(end,'\n    }'+end))
