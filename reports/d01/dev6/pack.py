"""Reproduce the bilingual beta kit with the reviewed wheel, using Python 3.10."""
import hashlib
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

root = Path(__file__).resolve().parent
wheel = Path(sys.argv[1])
pins = dict(line.split()[::-1] for line in (root/'kit-files.sha256').read_text().splitlines())
files = {'start.html': (root/'start-en.html').read_bytes(),
         'inicio.html': (root/'start.html').read_bytes(), wheel.name: wheel.read_bytes()}
if wheel.suffix != '.whl' or hashlib.sha256(files[wheel.name]).hexdigest() != pins.get(wheel.name):
    sys.exit('unexpected wheel')
files['SHA256SUMS'] = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n'
                             for name, data in sorted(files.items())).encode()
with ZipFile('Rootbit-D01-4.1.0.dev6.zip', 'w') as archive:
    for name, data in sorted(files.items()):
        archive.writestr(ZipInfo(name), data)
