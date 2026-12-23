# C05 · Paired division and dispatch

Base 5b63fbc. The pinned dev6 build remains the default. These profiles are explicit experiments. The [initial split](../README.md) isolates withdrawal scaling. The new variants separate arithmetic from selector priority.

| Profile | Bytes | Receipt Claim CU | Remove Liquidity CU |
| --- | ---: | ---: | ---: |
| dev5 | 5976 | 134.65090 | 164.85190 |
| dev6 claim40 | 5992 | 130.44415 | 168.49227 |
| [reuse40](reuse.json) | 5984 | 129.44395 | 166.76615 |
| [balanced-bands40](balanced.json) | 5960 | 128.03317 | 162.50491 |
| [bands40](paired.json) | 5960 | 126.03317 | 160.50491 |

The ten dev6 batches supply 100,000 accepted cases per selector. The replay checks input and historical trace SHA-256 values before comparing each new LiteSVM result to the expected state. Each totals vector lists improvements, ties and regressions in that order. The proof and replay files identify each ELF by SHA-256.

* With priority, all 200,000 cases cost less than dev6. Against dev5, Claim improved on all inputs and withdrawal improved on 52,134 and tied on 47,866.
* With original dispatch, 147,864 improved and 52,136 tied against dev6. Relative to dev5, 24,850 claims and 50,004 withdrawals still cost more.
* [Priority](dispatch.json) costs 566 extra CU in aggregate over 1,083 accepted C04 inputs across 14 operations. 857 cost more. [Original dispatch](balanced-dispatch.json) saves 156 there with 20 improvements and 1,063 ties. The first two fields per selector are CU totals, followed by the three counts. Both pass 2,117 [route](routes.json) and [state](balanced-routes.json) checks including rejections.
* Each dispatch file also covers 6,000 paired examples from seeds 40501, 40502 and 40504 against dev6. Neither variant lost on those samples. These inputs were used for development. Results do not predict fresh C06 scores or prove CU dominance. In particular, skipping scaling for intermediate denominators can leave more normalization work for wide products.

## Profile decision

The [mixed-width suite](boundary.json) uses 504 additional cases around powers of two. Both band profiles are experimental for bounded workloads. They lose on 72 of these inputs against dev6. For example, withdrawal with a = 2^41, b = c = 2^64−1 and d = 2^42 takes 414 CU with priority versus 166 CU in dev6. The two products can require long normalization even though d is in the intermediate band. Do not promote either band profile for unrestricted inputs.

For unrestricted evaluation use reuse40 as the conservative candidate. It saves an instruction slot, keeps dispatch unchanged, improves 480 and ties 24 mixed-width cases, and has no losses against dev6 in the historical paired sample. Its [dispatch audit](reuse-dispatch.json) improves 13 accepted cases with 1,070 ties and its [route check](reuse-routes.json) matches C04. This choice does not recover all dev5 withdrawals. The historical regression fix in bands40 and the broad-domain fallback are separate profiles. Never combine their scores.

## Correctness boundary

With positive d and 0 ≤ a ≤ d, k = floor(MAX/d) classifies d below 2^42 and 2^48 exactly. Multiplying both a and d by k preserves the quotient and fits u64. Reuse avoids recomputing k and skips identity. Both band variants also skip scaling in [2^42,2^48). Only bands40 moves selectors 6 and 2 earlier.

The [seven obligations](../../../rb/scaleproof40.py) include the two thresholds, cancellation, both correction rules and two literal specializations. Under the [C04 estimate bounds](../../c04/README.md), the signed trial A − P lies in [−2D,D). For a negative trial the first wrapped add is at least D exactly when a second decrement is required. The low digit tests the same condition via P − A > D. The regression checks the relocated C04 prefix and the exact shared suffix. The [paired validator](../../../rb/translation40.py) checks the call sites under pinned floor contracts, register restoration and rollback. These are conditional arithmetic and translation checks. The other selectors have differential coverage without a new end-to-end proof.

Outside finance, --ratio40 enables the same corrected digits on modern specialized builds and folds bounded literal floor and ceiling ratios using quotient and remainder. The input expression still executes for zero and identity. The tests use 900 variable cases against Python integers plus literal and error cases.

## Offline reproduction

Use the [C04 environment](../../c04/README.md) and set TRACES to the archived dev6 seed directories with full.csv, dev5.csv and rootbit.csv. Missing archives prevent the historical comparison.

    python3 -B tools/replay_c04.py
    runner="$CARGO_TARGET_DIR/debug/finance"
    python3 -B rootbit.py --finance40 claim40 bench38/finance.root -o base.so
    for p in reuse40 balanced-bands40 bands40
    do
        python3 -B rootbit.py --finance40 "$p" bench38/finance.root -o "$p.so"
        python3 -B -m rb.translation40 bench38/finance.root "$p.so"
        python3 -B tools/paired_c05.py "$TRACES" "$runner" "$p.so"
        python3 -B tools/routes_c04.py "$runner" "$p.so"
        python3 -B tools/check_bands40.py "$runner" base.so "$p.so"
    done
    python3 -B tools/boundary_c05.py "$runner" base.so reuse40.so balanced-bands40.so bands40.so
    python3 -B -m unittest discover -s tests

## Regression

Signed implementation 4cde98996d92b43e0e35bfc5918db057cc6b45c0. Full isolated discovery with Z3 passed 82/82, zero skips. The first run exposed JSON key coercion in the new test and a timeout on C04 terminal 3 in suite order. The receipt check now compares JSON representations. Each terminal proof uses a fresh QF_BV context with unchanged formulas, 10-second limit and UNSAT requirement.
