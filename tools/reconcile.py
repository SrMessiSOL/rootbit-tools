"""Offline, read-only C01 source reconciliation. Supply a GitHub recursive tree and two trusted mirrors."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys

MAIN = 'fdb0087ef4365a396e550215db443188def74143'
TREE = 'dbc9e968cccdfdb7ad0cea63e44cedfd31b038e5'
DEV = '4238011c7e32a4922df309674d36c92acb06b314'
TOOLS = '8cd901838207b2b9f94cba523917ac97d9954cfa'
LOCAL = 'fa4642bcaedb16b268b77323641c2061ac149e59'


def require(value):
    if not value:
        raise ValueError('C01 inventory mismatch')


def public(raw):
    require(raw['sha'] in (MAIN,TREE) and raw['truncated'] is False)
    folders = defaultdict(list)
    blobs = {}
    trees = {'': TREE}
    seen = set()
    for item in raw['tree']:
        path = item['path']
        parent, _, name = path.rpartition('/')
        require(name and path not in seen)
        seen.add(path)
        mode, oid = item['mode'], item['sha']
        directory = item['type']=='tree'
        folders[parent].append((name.encode()+ (b'/' if directory else b''),
            mode.lstrip('0').encode()+b' '+name.encode()+b'\0'+bytes.fromhex(oid)))
        if directory:
            trees[path] = oid
        else:
            blobs[path] = (mode,oid)
    require(set(folders)<=set(trees))
    for folder, expected in trees.items():
        data = b''.join(row for _,row in sorted(folders[folder]))
        require(hashlib.sha1(b'tree '+str(len(data)).encode()+b'\0'+data).hexdigest()==expected)
    return blobs


def local(repo, rev):
    def git(*args):
        return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*args])
    files = {}
    for entry in git('ls-tree','-rz',rev).split(b'\0')[:-1]:
        header,name = entry.decode().split('\t',1)
        mode,_,oid = header.split()
        files[name] = (mode,oid)
    return files,git('rev-parse',rev+'^{tree}').decode().strip()


def reconcile(raw,dev,tools):
    main = public(raw)
    development,d = local(dev,DEV)
    release,t = local(tools,TOOLS)
    candidate,c = local(tools,LOCAL)
    subprocess.run(['git','--no-replace-objects','-C',str(tools),'merge-base',
                    '--is-ancestor',TOOLS,LOCAL],check=True)
    require(release.keys()<=candidate.keys())
    require(all(p in candidate for p in main.keys()|development.keys() if p.startswith('rb/')))
    sdk = {p:v for p,v in main.items() if p.startswith('sdk/')}
    require(len(sdk)==8 and sdk=={p:v for p,v in development.items() if p.startswith('sdk/')})
    trees = dict(rootbit=main,dev=development,tools=release,candidate=candidate)
    counts = Counter()
    rows = []
    for path in sorted(set().union(*trees.values())):
        # Canonical ownership is a decision record, never a file overlay.
        if path in ('AGENTS.md','.gitignore','README.md','CHANGELOG.md','SHA256SUMS') or path.startswith(('.github/','hooks/')):
            owner='repository-specific'
        elif path.startswith(('website/','site/','docs/','sdk/','examples/','playground/')) and path in main:
            owner='rootbit'
        elif path in candidate:
            owner='candidate'
        elif path in main:
            owner='rootbit'
        else:
            owner='dev-reference'
        counts[owner]+=1
        rows.append([path,owner,*[tree.get(path) for tree in trees.values()]])
    return dict(revisions=dict(rootbit=[MAIN,TREE],dev=[DEV,d],tools=[TOOLS,t],candidate=[LOCAL,c]),
                files={k:len(v) for k,v in trees.items()},ownership=dict(counts),
                columns=['path','owner',*trees],rows=rows)



def receipt(inventory, old, new, official):
    from zipfile import ZipFile
    def sha(data):
        return hashlib.sha256(data).hexdigest()
    def package(path):
        with ZipFile(path) as z:
            return {name:sha(z.read('extension/'+name)) for name in (
                'extension.js','rootbit.tmLanguage.json','language-configuration.json','snippets.json')}
    rows = inventory.pop('rows')
    inventory['rows_sha256'] = sha(json.dumps(rows,separators=(',',':')).encode())
    inventory['divergent_shared_paths'] = sum(len({v for v in row[2:] if v})>1 for row in rows)
    inventory['decisions'] = {p:o for p,o,*values in rows if len({v for v in values if v})>1}
    inventory['release_root'] = 'SrMessiSOL/rootbit'
    inventory['channels'] = {
        'rootbit': 'public SDK 3.4.0 (private package), site, examples, docs',
        'dev': 'rootbit-dev research only',
        'tools': 'rootbit-tools CLI 3.7.3 DX 1.2 VSIX 3.7.2',
        'candidate': 'local compiler 4.0.0.dev6 DX 1.3 VSIX 3.8.0'}
    inventory['official_vsix'] = sha(official.read_bytes())
    require(inventory['official_vsix']=='dae258e994c69f1eb8456702b31a2ce81b69503ee49c5cbf3ca95d3c762011bb')
    resources = package(official)
    require(resources == package(old/'rootbit-3.7.2.vsix'))
    inventory['official_resources'] = resources
    inventory['preview_resources'] = package(new/'rootbit-3.8.0.vsix')
    for key, folder in [('tools_build',old),('candidate_build',new)]:
        inventory[key] = {p.name:sha(p.read_bytes()) for p in sorted(folder.iterdir()) if p.is_file()}
    return inventory


if __name__=='__main__':
    src,dev,tools,old,new,official = map(Path,sys.argv[1:])
    data = reconcile(json.loads(src.read_bytes()),dev,tools)
    print(json.dumps(receipt(data,old,new,official),sort_keys=True,indent=2))
