"""Build a static site from a verified Pyodide npm archive, without npm."""
import base64
import hashlib
from pathlib import Path
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
PIN = 'RUSVJlhQdfWfgO9hVHCiXoG+nVZQRS5D9FzgpLJ/VcgGBLSAKoPL8kTiOikxbHQm1kRISeWUBdulEgO26qpSRA=='


def build(archive, dest):
    if hashlib.sha512(archive.read_bytes()).digest() != base64.b64decode(PIN):
        raise ValueError('Expected official pyodide-0.27.7.tgz')
    dest.mkdir(parents=True,exist_ok=False)
    with tarfile.open(archive) as package:
        for name in ('pyodide.js','pyodide.asm.js','pyodide.asm.wasm','python_stdlib.zip','pyodide-lock.json'):
            (dest/name).write_bytes(package.extractfile('package/'+name).read())
    with zipfile.ZipFile(dest/'compiler.zip','w') as bundle:
        for path in sorted((ROOT/'rb').glob('*.py')):
            bundle.writestr(zipfile.ZipInfo('rb/'+path.name),path.read_bytes(),zipfile.ZIP_DEFLATED)
        bundle.writestr(zipfile.ZipInfo('LICENSE'),(ROOT/'LICENSE').read_bytes())
    for name in ('worker.js','runtime.js'):
        (dest/name).write_bytes(Path(__file__).with_name(name).read_bytes())
    html=(ROOT/'rb/play.html').read_text().replace('LOCAL PLAYGROUND','WEBASSEMBLY').replace(
        'Local compiler','Browser compiler').replace('<script>', '<script src="runtime.js"></script>\n<script>')
    (dest/'index.html').write_text(html)


if __name__ == '__main__':
    build(*map(Path,sys.argv[1:]))
