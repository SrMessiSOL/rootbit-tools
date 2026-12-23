"""Check the ordered roadmap and, on request, require a completed milestone."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PHASES = {'4.0': ('C', 8), '4.1': ('D', 3), '4.2': ('S', 3), '4.3': ('V', 3),
          '4.4': ('O', 3), '4.5': ('A', 2), '4.6': ('I', 2), '5.0': ('P', 3)}


def inspect(root):
    root = root.resolve()
    phases = {}
    phase = None
    for line in (root/'ROADMAP.md').read_text(encoding='utf-8').splitlines():
        if line.startswith('## '):
            phase = line[3:].split(' ', 1)[0]
            if phase in phases:
                raise ValueError(f'Duplicate milestone {phase}')
            if phase in PHASES:
                phases[phase] = {}
        if not line.startswith('- ['):
            continue
        item = re.fullmatch(r'- \[([ x])\] ([A-Z]\d\d) ([^|]+?)(?: \| (.+))?', line)
        if not item or phase not in phases:
            raise ValueError(f'Invalid checklist entry {line}')
        mark, key, _, evidence = item.groups()
        if key in phases[phase]:
            raise ValueError(f'Duplicate criterion {key}')
        if mark == 'x':
            if not evidence or Path(evidence).is_absolute():
                raise ValueError(f'{key} needs an evidence path')
            path = (root/evidence).resolve()
            if not path.is_relative_to(root) or not path.is_file() or not path.stat().st_size:
                raise ValueError(f'{key} missing local evidence')
        phases[phase][key] = mark == 'x'
    if list(phases) != list(PHASES):
        raise ValueError('Missing or reordered milestone')
    pending = {}
    for name, (prefix, count) in PHASES.items():
        items = phases[name]
        if list(items) != [f'{prefix}{i:02}' for i in range(1, count+1)]:
            raise ValueError(f'Missing or reordered criteria in {name}')
        if pending and any(items.values()):
            raise ValueError(f'{name} marked ahead of {next(iter(pending))}')
        if not all(items.values()):
            pending[name] = [key for key, done in items.items() if not done]
    return pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require', choices=PHASES)
    args = parser.parse_args()
    try:
        pending = inspect(ROOT)
    except ValueError as exc:
        parser.error(str(exc))
    active = next(iter(pending), None)
    if active:
        print('Active', active, '· Pending', ', '.join(pending[active]))
    else:
        print('Roadmap complete')
    if args.require in pending:
        raise SystemExit(f'{args.require} is not ready')


if __name__ == '__main__':
    main()
