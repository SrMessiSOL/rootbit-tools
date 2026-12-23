# D02 · First parameterized simulations

This experiment is local to 4.1.0.dev3. The public D01 trial still runs 4.1.0.dev2. No generated results are included in D01.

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

This first pass covers a single unsigned scalar input, constant or affine expected fields, fixed data accounts and the existing section labels. It does not implement automatic shrinking, multi-input generators, syscall simulation or full source maps. D02 remains open.

Offline full regression passed 107/107 tests including three new property and replay tests. Reproduce with `python3 -B -m unittest discover -s tests -v`.
