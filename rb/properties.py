"""Deterministic local test expansion. No executable predicates or plug-ins."""
from .language import check

MAX_U64 = 2**64 - 1


def examples(case, iteration=None):
    check(isinstance(case, dict), 'expected a test object')
    if 'generate' not in case:
        check(iteration is None, '--iteration requires a generated case')
        yield None, case
        return
    spec = case['generate']
    check(isinstance(spec, dict) and set(spec) == {'input','min','max','count','seed'},
          'generate requires input, min, max, count and seed')
    key = spec['input']
    check(isinstance(key, str) and isinstance(case.get('inputs'), dict)
          and key in case['inputs'], 'unknown generated input')
    low, high, count, seed = (spec[k] for k in ('min','max','count','seed'))
    check(all(type(v) is int for v in (low, high, count, seed)), 'integer parameters required')
    check(0 <= low <= high <= MAX_U64 and 0 <= seed <= MAX_U64, 'expected u64 range and seed')
    check(2 <= count <= 10000, 'count must be between 2 and 10000')
    check(iteration is None or 0 <= iteration < count, 'iteration out of range')
    expectations = case.get('expect', {})
    check(isinstance(expectations, dict), 'expected a state mapping')
    for i in range(count):
        if i < 2:
            value = (low, high)[i]
        else:
            # Fixed recurrence for replay across Python versions. Scale high bits.
            seed = (6364136223846793005 * seed + 1442695040888963407) & MAX_U64
            value = low + ((seed * (high - low + 1)) >> 64)
        if iteration is not None and iteration != i:
            continue
        expected = {}
        for field, rule in expectations.items():
            if isinstance(rule, dict):
                check(set(rule) == {'scale','offset'} and all(type(n) is int for n in rule.values()),
                      'expected integer scale and offset')
                rule = value * rule['scale'] + rule['offset']
            expected[field] = rule
        data = {k:v for k,v in case.items() if k != 'generate'}
        data.update(inputs={**case['inputs'],key:value}, expect=expected)
        yield i, data
