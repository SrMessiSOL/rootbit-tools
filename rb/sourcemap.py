"""Optional line provenance. PC values are instruction slots, end exclusive."""
from hashlib import sha256
import re


def track(rows, output, origins, pending=()):
    if origins is None:
        yield from rows
        return
    before = origins.copy()
    origins.clear()
    for i,row in enumerate(rows):
        start = len(output)
        queued = len(pending)
        yield row
        synthetic = max(0, queued-len(pending))
        origins.extend([None] * synthetic)
        origins.extend([before[i]] * (len(output)-start-synthetic))


def transformed(old, new, origins):
    # Opaque expansion passes only preserve unchanged prefix and suffix lines.
    if origins is not None and old != new:
        a, b = old.splitlines(), new.splitlines()
        n = min(len(a),len(b))
        left = right = 0
        while left < n and a[left] == b[left]:
            left += 1
        while left+right < n and a[-1-right] == b[-1-right]:
            right += 1
        origins[left:len(a)-right] = [None]*(len(b)-left-right)
    return new


def location(section, origins):
    match = re.match(r'line (\d+) ', section)
    if match:
        i = int(match[1])
        if 0 < i <= len(origins):
            return origins[i-1]
    return None


def sidecar(path, source, binary, compiler, origins):
    labels = {pc:name for name,pc in compiler.sections if pc < len(compiler.insns)}
    starts = sorted(labels)
    ends = starts[1:] + [len(compiler.insns)]
    return dict(format='rootbit-map-1', file=path.name, sourceSha256=sha256(source).hexdigest(),
                elfSha256=sha256(binary).hexdigest(),
                ranges=[dict(pc=start, end=end, section=labels[start],
                             line=location(labels[start], origins))
                        for start,end in zip(starts, ends)])
