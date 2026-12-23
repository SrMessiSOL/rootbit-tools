"""Deterministic local test expansion. No executable predicates or plug-ins."""
from .language import check

MAX_U64 = 2**64 - 1


def ranges(case):
    spec = case['generate']
    check(isinstance(spec, dict), 'expected generator object')
    if set(spec) == {'input','min','max','count','seed'}:
        check(isinstance(spec['input'], str), 'expected input name')
        bounds = {spec['input']: dict(min=spec['min'], max=spec['max'])}
    else:
        check(set(spec) == {'inputs','count','seed'}, 'expected inputs, count and seed')
        bounds = spec['inputs']
    check(isinstance(bounds, dict) and 1 <= len(bounds) <= 16, 'generate 1 to 16 inputs')
    check(isinstance(case.get('inputs'), dict) and bounds.keys() <= case['inputs'].keys(),
          'unknown generated input')
    for b in bounds.values():
        check(isinstance(b, dict) and set(b) == {'min','max'} and
              all(type(v) is int for v in b.values()) and 0 <= b['min'] <= b['max'] <= MAX_U64,
              'expected inclusive u64 bounds')
    return {k:bounds[k] for k in sorted(bounds)}


def concrete(case, values):
    rules = case.get('expect', {})
    check(isinstance(rules, dict), 'expected a state mapping')
    expected = {}
    for field, rule in rules.items():
        if isinstance(rule, dict):
            if set(rule) == {'scale','offset'} and len(values) == 1:
                terms = {next(iter(values)):rule['scale']}
            else:
                check(set(rule) == {'terms','offset'}, 'expected terms and offset')
                terms = rule['terms']
            check(isinstance(terms, dict) and terms and terms.keys() <= values.keys()
                  and all(type(v) is int for v in terms.values()) and type(rule['offset']) is int,
                  'expected integer coefficients for generated inputs')
            rule = sum(values[k]*v for k,v in terms.items()) + rule['offset']
        check(type(rule) is int, 'expected integer state')
        expected[field] = rule
    data = {k:v for k,v in case.items() if k != 'generate'}
    return dict(data, inputs={**case['inputs'], **values}, expect=expected)


def examples(case, iteration=None):
    check(isinstance(case, dict), 'expected a test object')
    if 'generate' not in case:
        check(iteration is None, '--iteration requires a generated case')
        yield None, case
        return
    bounds = ranges(case)
    count, seed = case['generate']['count'], case['generate']['seed']
    check(type(count) is int and 2 <= count <= 10000, 'count must be between 2 and 10000')
    check(type(seed) is int and 0 <= seed <= MAX_U64, 'expected u64 seed')
    check(iteration is None or 0 <= iteration < count, 'iteration out of range')
    for i in range(count):
        values = {}
        for axis,(key,b) in enumerate(bounds.items()):
            low, high = b['min'], b['max']
            if i < 2:
                values[key] = (low, high)[i]
            elif len(bounds) > 1 and i-2 < len(bounds):
                values[key] = high if axis == i-2 else low
            else:
                seed = (6364136223846793005 * seed + 1442695040888963407) & MAX_U64
                values[key] = low + ((seed * (high-low+1)) >> 64)
        if iteration is None or iteration == i:
            yield i, concrete(case, values)
            if iteration is not None:
                return


def shrink(case, sample, reproduces, limit=256):
    """Bounded coordinate descent. Every accepted point repeats the original diagnostic."""
    bounds = ranges(case)
    values = {k:sample['inputs'][k] for k in bounds}
    attempts = 0
    for k,b in bounds.items():
        low = b['min']
        probe = low
        while low < values[k] and attempts < limit:
            trial = dict(values)
            trial[k] = probe
            attempts += 1
            if reproduces(concrete(case, trial)):
                values = trial
            else:
                low = probe + 1
            probe = (low + values[k]) // 2
    return concrete(case, values), attempts
