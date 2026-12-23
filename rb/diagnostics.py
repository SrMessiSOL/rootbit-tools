"""Stable first-error interface for the default Rootbit compiler."""
import re
from . import ir, project
from .language import Program
from .compiler import Compiler

CODES = {'source':'RB200', 'lower':'RB201', 'binary':'RB202',
         'declaration':'RB203', 'compile':'RB204'}


def diagnose(path):
    stage = 'source'
    try:
        if path.suffix == '.rbb':
            blob = path.read_bytes()
        else:
            text = project.source(path)
            stage = 'lower'
            blob = ir.encode(text)
        stage = 'binary'
        from .codec import decode
        decode(blob)
        stage = 'declaration'
        program = Program(blob)
        stage = 'compile'
        Compiler(program).build()
    except (ValueError, OSError, RecursionError, SyntaxError, IndexError,
            TypeError, AttributeError, OverflowError) as exc:
        message = str(exc)
        match = re.search(r'\bline (\d+):', message)
        return dict(code=CODES[stage], stage=stage, message=message,
                    line=int(match[1]) if match else None)
    return None
