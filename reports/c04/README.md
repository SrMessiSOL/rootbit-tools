# C04 · Normalization loop progress

Base 1e70208. In the isolated CPython 3.10 and Z3 4.13.4 environment run

    python3 -B rootbit.py --finance40 claim40 bench38/finance.root -o claim.so
    python3 -B tools/normalize_c04.py claim.so > normalization.json
    cmp normalization.json reports/c04/normalization.json

The ELF hash matches the [dev6 division receipt](../4.0-dev6/division.json). The [new check](../../tools/normalize_c04.py) requires identical instruction tuples at PCs 656–661. It models signed JSGE and JSGT and the intervening 64-bit additions. The counterexample queries in the [receipt](normalization.json) all returned unsatisfiable.

For initial unsigned high limb below the divisor and 0 < divisor < 2^63, the limb pair and divisor double exactly, preserving the upper bound. For iteration i, divisor ≥ 2^i implies the next value ≥ 2^(i+1). The signed continuation fails no later than the 63rd doubling. A separate integer identity preserves the Euclidean quotient with doubled remainder. These are modeled instruction semantics for the identified block. The caller preconditions, subsequent quotient corrections and complete paths through the financial program still need to be linked. C04 remains open.
