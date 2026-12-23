"""Grouped CLI for exact, content-pinned project dependencies."""
import argparse
import json
from pathlib import Path

from . import project, registry
from .dev import packages


def run(argv):
    parser = argparse.ArgumentParser(prog='rootbit pkg',
        description='Manage declaration libraries and Rootbit.lock. Uses the bundled catalog by default.')
    commands = parser.add_subparsers(dest='action', required=True)
    for action, help_text in (
        ('search', 'find available packages by name'),
        ('install', 'install an exact name@version'),
        ('add', 'pin a local .root library'),
        ('remove', 'remove a pin and keep its cached file'),
        ('list', 'show locked dependencies'),
        ('verify', 'validate every locked dependency offline'),
        ('restore', 'recover missing files without changing the lock'),
    ):
        cmd = commands.add_parser(action, help=help_text)
        cmd.add_argument('--json', action='store_true')
        if action in ('search', 'install', 'restore'):
            cmd.add_argument('--registry', default='builtin', help='builtin, directory or HTTPS URL')
        if action == 'install':
            cmd.add_argument('spec')
            cmd.add_argument('--sha256', help='trusted digest, required for HTTPS')
        elif action == 'search':
            cmd.add_argument('query', nargs='?', default='')
        elif action == 'remove':
            cmd.add_argument('name')
        elif action == 'add':
            cmd.add_argument('file', type=Path)

    args = parser.parse_args(argv)
    try:
        root = Path.cwd()
        if args.action == 'search':
            result = {key: h for key, h in registry.index(args.registry).items()
                      if args.query.lower() in key.split('@')[0]}
        elif args.action == 'verify':
            result = project.check_lock(root)
        elif args.action == 'restore':
            result = packages(True, args.registry, quiet=True)
        else:
            if args.action == 'install':
                registry.install(root, args.registry, args.spec, args.sha256, quiet=True)
            elif args.action == 'add':
                project.change(root, source=args.file)
            elif args.action == 'remove':
                project.change(root, remove=args.name)
            result = project.lock(root)
    except (OSError, ValueError, RecursionError) as exc:
        if args.json:
            print(json.dumps({'error': str(exc)}))
            raise SystemExit(1) from None
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, sort_keys=True))
    elif not result:
        print('No matches.' if args.action == 'search' else 'No locked dependencies.')
    else:
        for key, digest in sorted(result.items()):
            print(key, digest)
