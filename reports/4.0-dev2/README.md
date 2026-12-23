# Rootbit 4.0.0.dev2 · Paired financial ratios

One 5,984-byte ELF averaged 108.46991 CU with P95 254 and maximum 539. The [paired comparison](changes.csv) uses the same inputs as dev1. The profile saved 7.65% mean CU at a cost of 16 bytes. It led 13 operation means and tied Vault Coverage. Against the minimum peer cost per case it recorded 1,213,413 wins, 129,109 ties and 57,478 losses.

## Reproduce the selection

Use the [training summary](training.json) and reserved historical seed 10443294274603112228. The training partitions and the ten evaluation seeds are disjoint. Evaluation uses the same ten seeds as dev1 for a paired regression comparison. They are not a new blind sample.

    python3 rootbit.py --finance40 paired-fast bench38/finance.root -o candidate.so
    python3 -m bench38.select40 TRAINING_DIR 5999 --all

The selection command reads the [dev1 export layout](../4.0-dev1/README.md) for all twelve candidates. Each candidate uses the same reference generator and the same ordered 140,000 training cases. Recompute the frontier over ELF size, mean, P95 and maximum. Select the lowest mean within the budget, then break ties by P95, maximum and size. Without --all the original three profiles remain available. Budget selection uses only measured training traces.

## Arithmetic and checks

The paired path checks Claim and Remove Liquidity separately and lowers them to two floor quotients under one denominator. Both establish a positive divisor and a multiplier no larger than the divisor. Only Remove Liquidity checks both minimum outputs. A scaled variant multiplies the common denominator and multiplier by the same positive integer. For large divisors, the shift variant doubles both operands, propagating the low-word carry. It terminates when the divisor has its top bit set. A separate two-digit experiment requires a divisor under 2^42 and a high word under 2^22. It falls back to normalization outside those bounds.

The selected paired-fast path uses the prior short division, shifted wide normalization and inlined fee splitting. The radix experiment reduced size further but increased mean cost. Tests exercise emitted arithmetic on 20,000 additional differential cases and use Z3 for the two-digit decomposition and scale invariance. The Vault Coverage proof runs after relocation. These are bounded checks and local proofs. They do not establish whole-compiler equivalence.

## Evaluation

[Seeds](seeds), [summary](results.json), [operation means](operations.csv), [binary and trace hashes](receipts.txt) and [first seed receipt](shared.json). One ELF per implementation across 14 operations, 100,000 accepted cases per operation. The eleven previously reviewed peers were replayed. Check the sorted peer receipts against dev1 before aggregating. All 140,000 [separate rejection cases](rejections.txt) returned compact error 1 with mean 56.7631 CU. No live assets, public transactions or token CPI costs are involved.

## Crust scope

The local matrix pins the 10,184-byte Crust ELF. The [upstream rematch](https://github.com/Solizardking/Crust/blob/45094ac0744f4fb3935d5db0d72f42301c099d78/native/receipts/finance-full-14-op-rematch.json) uses a different 9,952-byte artifact. Its input digest matches only our [training comparison](training-crust.csv). On that sample Rootbit led ten means, tied one and trailed three. This is an in-sample comparison with reported peer values. The current peer ELF has not been independently replayed. See the [exchange protocol](../../bench38/REPLAY.md).
