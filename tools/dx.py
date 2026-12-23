"""Assemble the DX kit from reviewed project files without network access."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT/'dist'


def pack(name, files):
    path = DIST/name
    with ZipFile(path,'w') as z:
        for member,src in sorted(files.items()):
            info = ZipInfo(member)
            info.external_attr = (0o100755 if member=='rootbit' else 0o100644)<<16
            z.writestr(info, (ROOT/src).read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(path) as z:
        if z.testzip() is not None:
            raise ValueError(name)
    return path


def main():
    versions = json.loads((ROOT/'versions.json').read_text())
    subprocess.run([sys.executable,'-ISB','tools/package.py'],cwd=ROOT,check=True)
    version = json.loads((ROOT/'editor/package.json').read_bytes())['version']
    vsix = 'rootbit-'+version+'.vsix'
    files = {name:name for name in ('LICENSE','LANGUAGE.md','BINARY.md','dx/README.md','dx/SPEC.md',
        'protocols/rootbit-abi-1/README.md','dx/linguist/README.md','dx/linguist/languages.yml')}
    files.update({'rootbit':'dist/rootbit',vsix:'dist/'+vsix})
    files['rootbit.cmd']='dx/rootbit.cmd'
    for name in ("SHA256SUMS","schema.json","check.py","check.mjs","transfer.root","transfer.idl.json","vectors.json","vault.root","execute.rs","Cargo.toml","Cargo.lock","replay.py"):
        path = "protocols/rootbit-abi-1/" + name
        files[path] = path
    extras = []
    for project in ('amounts','bounded'):
        base = 'dx/starters/'+project+'/'
        paths = ['.gitignore','LICENSE','README.md','Rootbit.json','Rootbit.lock','src/main.root','tests/cases.json']
        for digest in json.loads((ROOT/base/'Rootbit.lock').read_text()).values():
            if len(digest)!=64 or set(digest)-set('0123456789abcdef'):
                raise ValueError('invalid vendor digest')
            path = 'vendor/'+digest+'.root'
            if hashlib.sha256((ROOT/base/path).read_bytes()).hexdigest()!=digest:
                raise ValueError('changed package')
            paths.append(path)
        extras.append(pack('rootbit-'+project+'-template.zip',{p:base+p for p in paths}))
        files.update({'starters/'+project+'/'+p:base+p for p in paths})
    extras.append(pack('rootbit-grammar.zip',{'LICENSE':'LICENSE',
        'syntaxes/rootbit.tmLanguage.json':'editor/rootbit.tmLanguage.json'}))
    files.update({'samples/Rootbit/'+Path(p).name:p for p in ('verified/swap.root','protocols/pyth.root')})
    for p in ('grammar.js','tree-sitter.json','README.md','LICENSE.tree-sitter','queries/highlights.scm',
              'test/corpus/core.txt','src/parser.c','src/node-types.json','src/grammar.json',
              'src/tree_sitter/alloc.h','src/tree_sitter/array.h','src/tree_sitter/parser.h'):
        files['tree-sitter-rootbit/'+p]='tree-sitter-rootbit/'+p
    files.update({p.name:p for p in extras})
    for asset in ('rootbit.lua','zed/extension.toml','zed/languages/rootbit/config.toml',
                  'zed/languages/rootbit/highlights.scm','linguist/candidates.py','linguist/snapshot.py'):
        files['dx/'+asset]='dx/'+asset
    for name in ('classic', 'fees', 'mint', 'burn', 'custody_classic', 'custody_fees', 'epoch_fee'):
        path = 'verified/tokens/'+name+'.root'
        files[path] = path
    files['versions.json']='versions.json'
    kit = pack('rootbit-dx-'+versions['dx']+'.zip',files)
    subprocess.run([sys.executable,'-ISB','tools/check_versions.py'],cwd=ROOT,check=True)
    artifacts = [kit,DIST/'rootbit',DIST/vsix,*extras]
    (DIST/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in artifacts))


if __name__=='__main__':
    main()
