# D02 · Parameterized simulations and source maps

This experiment is local to 4.1.0.dev4. The public D01 trial still runs 4.1.0.dev2. No generated results are included in D01.

## Example

Create a project with `rootbit quickstart my-vault` and enter the new directory. Replace tests/cases.json with this array.

```json
[
  {
    "inputs": {"amount": 21},
    "accounts": {"state": {"value": 41}},
    "generate": {"input": "amount", "min": 0, "max": 1000000, "count": 32, "seed": 41},
    "expect": {"state.value": {"scale": 2, "offset": 0}}
  }
]
```

Run the whole suite and then replay a single example.

```sh
rootbit test --locked
rootbit test --case 0 --iteration 11
rootbit debug --case 0 --iteration 11 --line 6
```

The portable CLI and the installed wheel produced identical JSON lines for all 32 iterations. Iteration 11 used amount 272937 and produced state.value 545874. The trace included program counter 24 for line 6. Changing the expected scale to 1 first fails at iteration 1 with amount 1000000. The JSON error on stderr includes the case index, iteration, seed and inputs. Reuse the same source, cases and version for exact replay.

## Scope

The first two iterations always exercise the endpoints. Remaining iterations apply a 64-bit linear congruential recurrence and scale the high bits to the inclusive range. A seed fixes the sequence. No probability or exhaustive coverage claim follows. Expected values use unbounded integer arithmetic without executing user expressions.

## Multiple inputs and counterexamples

Replace src/main.root with the following example.

```rootbit
program demo
input a:u64 b:u64
account state signer mut owned value:u64
state.value = a + b
accept
```

Use this case in tests/cases.json.

```json
[{"inputs":{"a":0,"b":0},"accounts":{"state":{"value":0}},"generate":{"inputs":{"a":{"min":0,"max":100},"b":{"min":0,"max":100}},"count":10000,"seed":41},"expect":{"state.value":{"terms":{"a":1,"b":1},"offset":0}}}]
```

Use 1–16 generated names from the input object. Keep bounds within the declared field widths. Other inputs stay fixed. Multi-input iteration starts with all minima, all maxima and one maximum at a time in sorted name order, up to the requested count. Remaining draws use that order. The legacy scalar sequence is unchanged.

Run `rootbit test --locked`. Change the coefficient of b to zero and repeat. Iteration 1 fails on (100, 100). The reducer reaches (0, 1) in nine attempts. Save the minimized object inside an array and pass that file to `rootbit test src/main.root tests/reduced.json`. It has concrete expectations and needs no generator. The original iteration remains available for replay with the original suite.

Reduction tries each lower bound then bisects in sorted order, recomputing the expected state each time. It accepts only the same diagnostic and stops after at most 256 trials. Nonmonotone predicates and interactions can leave smaller failing inputs undiscovered. The same diagnostic need not imply the same underlying cause.

## Mapping execution

Run `rootbit build --source-map` and `rootbit debug --case 0 --iteration 1 --line 4`. The adjacent main.so.map.json records the source basename, SHA-256 of the entry file and ELF, and half-open PC ranges in instruction slots. Keep the dependency lockfile for reproducible rebuilds. Generated sections, imported rows and unresolved expansions can have null line numbers. Section names retain the lowered line. Original lines start at 1. Loop iterations share the same source line. External register traces use the same mapping after an exact ELF check. The local interpreter covers fixed data accounts. Use LiteSVM for syscalls.

## Offline checks

For the two-input example the installed wheel and portable CLI produced byte-identical results, maps, ELF and failure output. SHA-256 values follow.

```text
9a22f2334b2ef7762d58fb5c6342254dbd562a2142eb0b62a13bda3e60ef0864  10000 results (JSONL)
36732bc38ed92ce06fdbeaa509341d60f79a0c5dc1df13b07930c5bd5e8694c9  main.so
c02268766bc3db6746bd438bb104ad35da9bee69f3c65c10d0dd1fb19554bada  main.so.map.json
b79b4617f67168c8e72fe1420b8140ff0695877f46dc05e94202318165a39816  failure (stderr)
```

Full offline regression passed 112/112 tests including eight property and debugging tests. Reproduce with `python3 -B -m unittest discover -s tests -v`.
