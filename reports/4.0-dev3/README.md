# Rootbit 4.0.0.dev3 · Finance profile search

## Results

Each row covers 100,000 accepted inputs per operation over 14 operations in one ELF. The two dev3 runs share 15.4 million peer executions.

| Profile | Mean CU | P95 | Maximum | ELF bytes |
|---|---:|---:|---:|---:|
| dev2 paired-fast | 108.46991 | 254 | 539 | 5,984 |
| grid-15 | 107.51004 | 254 | 535 | 5,984 |
| grid-15p | 107.42972 | 254 | 536 | 5,992 |

Both dev3 profiles led 13 operation means and tied Vault Coverage at 50 CU. Against the cheapest pinned peer per input, both recorded 1,238,107 wins, 129,109 ties and 32,784 losses. Receipt Claim accounted for 30,424 losses. Each binary rejected all 140,000 separate invalid cases with status 1 at 56.68161 mean CU.

[Changes by operation](changes.csv) show the largest savings in Fee Schedule and Receipt Claim. Add Liquidity was flat and Remove Liquidity regressed by 0.04348 CU. Choose grid-15p for mean cost or grid-15 for size and peak cost. The [power seed receipt](power/shared.json) records the first evaluation seed.

## Selection

[Screening](screen.json) evaluates 64 different ELFs using the first 128 accepted rows for each opcode on historical seed 10443294274603112228. The six bits of grid-00 through grid-3f select inline fee splitting, common multiplier scaling, short and long zero exits, affine fee splitting and early single-word division. The short and long exits preserve the minimum check on Remove Liquidity. Even when the second result is zero, a positive minimum must still reject.

The [three finalists](training.json) under 6,000 bytes were compared on all 140,000 training cases. The selector minimizes mean, breaking ties by P95, maximum and size. grid-15 won. A [follow-up](power.json) compared it to grid-15p, which adds a zero-exponent shortcut. This subsequent experiment is reported separately. Both programs were replayed on the same ten evaluation seeds as the last two iterations. These are controlled regression measurements, not a fresh blind trial.

    python3 rootbit.py --finance40 grid-15 bench38/finance.root -o grid-15.so
    python3 rootbit.py --finance40 grid-15p bench38/finance.root -o grid-15p.so
    python3 -m rb.translation40 bench38/finance.root grid-15p.so
    python3 -m bench38.search40 screen GRID TRAINING
    python3 -m bench38.search40 finish GRID TRAINING

For each profile X in the grid, provide GRID/X.so, GRID/X/full.csv and GRID/X/rootbit.csv plus GRID/train.log. Each log line contains X, rootbit, the ELF digest and the result digest separated by spaces. TRAINING contains SEED/full.csv and X.csv plus X.log for each finalist. The training log uses the seed instead of X in its first column. Place X.40.so beside the TRAINING directory. Both stages validate inputs, coverage and hashes. Generate the measurements in an isolated environment using the pinned decision harness. Raw traces and binaries are excluded.

## Verification scope

[grid-15](translation.json) and [grid-15p](power-proof.json) are linked to the canonical IR digest. The checker replays the paired branch and result instructions over symbolic inputs after validated loader checks. The short and wide helpers are identified by code digest and modeled by their floor-quotient contracts. Tests include a deliberate change in the second withdrawal minimum guard. The fee proof checks the two emitted affine instruction sequences and the integer identity above 10 million. For zero periods the original price is unchanged because the scaled factor is exactly 10^18. This is local translation verification, not a proof of every opcode, helper or runtime.

Vault Coverage uses 20 loader instructions, nine input loads, one dispatch, six checked subtractions with one comparison each, six writes and two return instructions. The success path still costs 50 CU. No account check was removed or zero return register assumed. The count applies to this representation.

## Replays and peer coverage

The [operation table](operations.csv), [summary](results.json), [receipts](receipts.txt) and [first seed](shared.json) cover grid-15. The [power table](power/operations.csv), [power summary](power/results.json) and [power receipts](power/receipts.txt) cover grid-15p. Each uses the same 11 independently rerun peer traces over the [ten seeds](seeds). The 140,000 rejection cases per Rootbit binary are separate from accepted means. No token CPIs are included in the finance kernels.

The 12-way replay pins the previously reviewed 10,184-byte Crust ELF. The [upstream rematch](https://github.com/Solizardking/Crust/blob/7cade47276e943fb672727f20284526325dda20c/native/receipts/finance-full-14-op-rematch.json) reports a different 9,952-byte ELF. Its corpus matches the training seed only. [grid-15](training-crust.csv) and [grid-15p](power-crust.csv) each led ten training means, tied one and trailed three against those reported values. No independent execution of the 9,952-byte binary is claimed.
