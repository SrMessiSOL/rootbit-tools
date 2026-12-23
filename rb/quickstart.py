"""Create, compile and test a fresh project without changing the process cwd."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

from . import __version__, ir, project
from .compiler import Compiler
from .dev import simulate
from .language import Program, check


def create(folder):
    started = perf_counter()
    project.create(folder)
    deps = project.check_lock(folder)
    source = folder / 'src/main.root'
    compiler = Compiler(Program(ir.encode(project.source(source))))
    elf, _ = compiler.build()
    cases = json.loads(project.read(folder / 'tests/cases.json'))
    check(isinstance(cases, list) and cases, 'empty test suite')
    for case in cases:
        simulate(compiler, elf, case)
    target = folder / 'build/main.so'
    target.parent.mkdir()
    with target.open('xb') as output:
        output.write(elf)
    return {
        'compiler': __version__, 'elf': str(target), 'bytes': len(elf),
        'sha256': sha256(elf).hexdigest(), 'tests_passed': len(cases),
        'dependencies': deps,
        'command_ms': round((perf_counter() - started) * 1000),
    }


def run(argv):
    parser = argparse.ArgumentParser(prog='rootbit quickstart',
        description='Create a new project, build its ELF and run local tests offline.')
    parser.add_argument('directory', type=Path, help='new directory, e.g. my-vault')
    parser.add_argument('--json', action='store_true', help='print a machine-readable result')
    args = parser.parse_args(argv)
    try:
        result = create(args.directory)
    except (OSError, ValueError) as exc:
        message = str(exc)
        if isinstance(exc, FileExistsError):
            message = f'{exc.filename} already exists. Choose a new directory.'
        if args.json:
            print(json.dumps({'error': message}))
            raise SystemExit(1) from None
        parser.error(message)
    if args.json:
        print(json.dumps(result))
    else:
        print(f"Built {result['elf']} ({result['bytes']} bytes)")
        print(f"Local tests passed: {result['tests_passed']}")
        print(f"Edit {args.directory / 'src/main.root'}, then run rootbit build and rootbit test inside {args.directory}.")
