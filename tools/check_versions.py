"""Check local DX archives without loading the packaged compiler or extension."""
import hashlib
from configparser import ConfigParser
from io import BytesIO
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def require(ok, label):
    if not ok:
        raise ValueError('Inconsistent candidate version in ' + label)


def verify(root):
    versions = (root/'versions.json').read_bytes()
    v = json.loads(versions)
    cfg = ConfigParser()
    cfg.read(root/'setup.cfg')
    require(cfg['metadata']['version'] == 'attr: rb.__version__', 'wheel configuration')
    compiler = (root/'rb/__init__.py').read_bytes()
    require(compiler.decode().strip() == f'__version__ = "{v["compiler"]}"', 'compiler')
    docs = (root/'dx/README.md').read_bytes()
    for page in (docs, (root/'README.md').read_bytes()):
        require(page.decode().startswith(
            f'# Rootbit Developer Experience {v["dx"]} preview\n\nFor Rootbit {v["compiler"]}.'),
            'documentation')
    dist = root/'dist'
    filename = f'rootbit-{v["vsix"]}.vsix'
    with ZipFile(dist/f'rootbit-dx-{v["dx"]}.zip') as kit:
        require(kit.read('versions.json') == versions, 'embedded matrix')
        require(kit.read('dx/README.md') == docs, 'kit documentation')
        abi = kit.read(f'protocols/{v["abi"]}/README.md').decode()
        require(abi.startswith(f'# {v["abi"]} ·') and f'\nVersion {v["abi_version"]} ' in abi, 'ABI')
        directory = "protocols/" + v["abi"] + "/"
        for line in kit.read(directory+"SHA256SUMS").decode().splitlines():
            digest, name = line.split()
            require(hashlib.sha256(kit.read(directory+name)).hexdigest()==digest, "ABI "+name)
        app = kit.read('rootbit')
        require(app == (dist/'rootbit').read_bytes(), 'CLI')
        with ZipFile(BytesIO(app)) as archive:
            require(archive.read('rb/__init__.py') == compiler, 'CLI version')
        vsix = kit.read(filename)
        require(vsix == (dist/filename).read_bytes(), 'VSIX')
        with ZipFile(BytesIO(vsix)) as archive:
            package = json.loads(archive.read('extension/package.json'))
            identity = ET.fromstring(archive.read('extension.vsixmanifest')).find('.//{*}Identity')
            require(package['version'] == v['vsix'] == identity.get('Version'), 'VSIX identity')
            require(package == json.loads((root/'editor/package.json').read_bytes()), 'extension metadata')
    return v


if __name__ == '__main__':
    print(json.dumps(verify(ROOT), sort_keys=True))
