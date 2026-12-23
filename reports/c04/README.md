# C04 · Normalization loop progress

Base 1e70208. In the isolated CPython 3.10 and Z3 4.13.4 environment run

    python3 -B rootbit.py --finance40 claim40 bench38/finance.root -o claim.so
    python3 -B tools/normalize_c04.py claim.so > normalization.json
    cmp normalization.json reports/c04/normalization.json

The ELF hash matches the [dev6 division receipt](../4.0-dev6/division.json). The [new check](../../tools/normalize_c04.py) requires identical instruction tuples at PCs 656–661. It models signed JSGE and JSGT and the intervening 64-bit additions. The counterexample queries in the [receipt](normalization.json) all returned unsatisfiable.

For initial unsigned high limb below the divisor and 0 < divisor < 2^63, the limb pair and divisor double exactly, preserving the upper bound. For iteration i, divisor ≥ 2^i implies the next value ≥ 2^(i+1). The signed continuation fails no later than the 63rd doubling. A separate integer identity preserves the Euclidean quotient with doubled remainder. These are modeled instruction semantics for the identified block. The caller preconditions, subsequent quotient corrections and complete paths through the financial program still need to be linked. C04 remains open.

## Integrated verification

Revision a1d60cae8f05bf638ff59ed24b14c2bffd20da78. The normalization section above records the initial milestone. The [composition receipt](composition.json) is specific to claim40, IR e02efffcc3f4895d021aba2a19bfb375e03ba9f76ba2a5dd21e5dde2a2acba7b and ELF 2f0be9f62c2bbb8255f87ade4891155ffe81cbc3f236014beb87d85f9f120c0a (5992 bytes). Reproduce offline in the source root with Python 3.10, Z3 4.13.4, Rust 1.99.1, the reviewed C03 Cargo cache and the local jsonschema dependency. Use a disposable build directory. Cargo must have its locked dependencies available offline.

    python3 -B rootbit.py --finance40 claim40 bench38/finance.root -o claim.so
    python3 -B tools/divisor_c04.py claim.so > composition.json
    cmp composition.json reports/c04/composition.json
    python3 -B tools/replay_c04.py
    python3 -B -m unittest discover -s tests

### Arithmetic and machine coverage

The [driver](../../tools/divisor_c04.py) runs the existing instruction cuts in rb/wide40.py, including all 109 slots at PC 598, and rb/range40.py for the short leaf at 717. It also checks the source IR and linked settlement paths in rb/translation40.py. Solver timeout or unknown fails the check. The [bridge](../../tools/bridge_c04.py) relates unsigned limb operations and the Euclidean certificates. PC numbers count eight-byte slots from the start of text.

* At PCs 598–624, the wrapped cross term is below its addend precisely on carry. Correcting the high limb and applying the ceiling bias yields the product represented by the two words. The upper limb reaching the divisor implies a quotient outside u64. The bad-ratio exit sets r5. Callers 93 and 100 explicitly check this exit.
* With unsigned high limb below divisor, PCs 625–655 partition native division, the 32/16/16 split and the normalized paths. The direct case has high limb zero. The append bounds and Euclidean equalities justify composing the three short digits. The loop at 656–661 establishes the normalized high bit as checked above.
* For the two 32-bit digits at 669 and 687, let D = H·B + L, B = 2^32. The estimate E is floor(R/H). The signed mathematical residual is A − P where A = (R mod H)·B + T and P = E·L. The earlier estimate lemma gives −2D ≤ A − P < D. The first decrement occurs exactly for a negative residual. The second uses the wrapped high addition, carry exit and adjusted low product. Its condition is equivalent to A − P + D < 0. The final residual is canonical, the digit fits one limb and two digits compose the quotient. The second digit need not materialize a residual.
* PCs 52/58 use the 21-bit split with multiplier ≤ denominator < 2^42. PCs 69/75 share exact scaling with k = floor(MAX/d). The paired validator checks the guards and paired outputs. PCs 93/100/118/125 and 324/379 have additional symbolic caller checks. The liquidity minimum bounds both inverse ceilings. When a limiting reserve is at most supply, the copied input equals the ceiling. When a reserve is zero, its contribution is zero.

### Scope of settlement claims

[Terminal checks](../../tools/settlement_c04.py) cover the five operations that reach the two division leaves. Claim and Remove Liquidity have 8 and 10 terminal paths. The two swaps and Add Liquidity have 14, 13 and 41 symbolic terminal paths respectively. Counts include syntactic branches with infeasible conditions. They are not counts of unique feasible inputs. The checks compare status and all six successful output words. The division, fee and reinvestment contracts are composed at explicit cut points. Rounded shares are monotone and reinvestment cannot exceed the available fee. The vault validator also runs as part of the paired checks.

Assumptions include the pinned IR, the reviewed source-to-equation mapping, the valid single-account loader after entry checks, unsigned words, modeled sBPF arithmetic and local-call register restoration, and transaction rollback. Branch summaries are hand specified. The arithmetic lemmas and terminal checks are compositional, not a single machine-checked semantics of the whole compiler. The remaining selectors do not call these two division leaves. No universal symbolic claim is made for those selectors, arbitrary programs, other optimization profiles, CPI, runtime signatures or Mainnet.

### Execution evidence

The [source interpreter](../../tools/routes_c04.py) reads the pinned source directly and evaluates the used subset with checked integer operations, independent of the compiler frontend. The [Rust runner](../../tools/finance_c04.rs) uses LiteSVM 0.18.1 with signature checks disabled, a fresh VM clone and a 48-byte account filled with 0xa5. It compares program status and account data with the interpreter and checks account owner and lamports. Seed 40401 gives 151 cases per selector plus three invalid selectors. All 2,117 comparisons matched twice, including 1,083 successes and 1,034 failures. See [input and state hashes](routes.json). This is finite differential evidence across 14 operations.

Permanent tests rebuild the pinned ELF, replay the symbolic driver, compare the source oracle to the stored state digest and require rejection of altered binaries and a false proof goal. The mutation checks test artifact identity. The live Rust replay remains a separate command.

Final offline regression on a1d60ca passed 78/78 in 153.529 s, including the linked checks and negative controls.
