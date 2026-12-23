# C05 · Paired scaling experiments

The release configuration is unchanged. Both experiments use the C04 corpus for state checks and LiteSVM 0.18.1 without signature verification. [claim-only40](paired.json) adds a selector guard at slot 60 to the compiler's opt-in finance profiles. It skips the four scaling instructions for Remove Liquidity. The [terminal translation checks](translation.json) and [2,117 comparisons](routes.json) passed. On seed 40501 long Claim averaged 173.926 versus 172.926 CU, long withdrawal 179.394 versus 170.526. Keep this as an experimental control.

[Identity experiment](identity.json) independently replaces the guard in a temporary file. Both operations skip scaling when the high bit of the divisor is set. Z3 establishes floor((2^64−1)/d) = 1 in this range. Control otherwise reaches the original scaling code. This experiment has no release profile and has not received the full C04 translation proof. The guard saves three instructions where taken and adds one where it falls through.

| Seed | Long Claim, baseline → identity | Long withdrawal, baseline → identity |
|---|---|---|
| 40501 | 172.926 → 171.822 | 170.526 → 169.446 |
| 40502 | 173.074 → 172.114 | 170.382 → 169.446 |

Each seed uses 500 inputs per operation and denominator group. Short denominators are sampled uniformly in [1, 2^42), long in [2^42, 2^64). All withdrawal minimums are zero. The short means remained 98 and 95 CU. In the second seed 255 long claims and 258 long withdrawals were more expensive. The improvement in the mean is sensitive to the input distribution. Neither experimental ELF at 6,000 bytes satisfies the strict size target. No conclusions about the C06 benchmark population follow from this sample.

## Reproduction

Use the C04 offline environment, set an absolute CARGO_TARGET_DIR in an empty disposable directory and run from the project root. The first command builds the local VM runner there with the C03 lockfile.

    python3 -B tools/replay_c04.py
    runner="$CARGO_TARGET_DIR/debug/finance"
    python3 -B rootbit.py --finance40 claim40 bench38/finance.root -o base.so
    python3 -B rootbit.py --finance40 claim-only40 bench38/finance.root -o split.so
    python3 -B -m rb.translation40 bench38/finance.root split.so
    python3 -B tools/routes_c04.py "$runner" split.so
    python3 -B tools/compare_c05.py "$runner" base.so split.so
    python3 -B tools/identity_c05.py "$runner" base.so split.so

C05 stays open. Next steps include eliminating the extra slot, addressing the slower inputs on representative withdrawals and proving a reusable lowering outside the pinned finance program.
