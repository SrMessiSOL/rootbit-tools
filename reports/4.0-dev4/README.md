# Rootbit 4.0.0.dev4 finance evaluation

The [summary](results.json) and [operation table](operations.csv) cover 16.8 million accepted executions across 12 implementations. One grid-d5w ELF measured 5,984 bytes, 107.33757 mean CU, P95 255 and maximum 535. It led 13 operation means and tied Vault Coverage at 50 CU. Against the cheapest peer on each input it won 1,238,805 times, tied 128,851 and lost 32,344. Receipt Claim accounted for 29,911 losses. All 140,000 separate invalid inputs returned status 1.

## Selection before evaluation

The [screen](screen.json) includes 256 unique ELFs and 128 cases per operation from training seed 10443294274603112228. Eight bits select fee inlining, multiplier scaling, two zero exits, affine fees, single-word division, a zero-period bypass and a register optimization. The last bit combines an in-place two's complement subtraction for Claim with direct exponent passing for Fee Schedule.

The [three finalists](training.json) ran on 140,000 training cases with a strict 5,999-byte ceiling. A [follow-up comparison](selection.json) deferred zero initialization on the short division path shared by Claim and Remove Liquidity. This saved 0.00102 CU on average for eight extra bytes. The second minimum still applies when the numerator is zero. Both the grid and the follow-up used mean CU first, then P95, maximum and size. The winning ELF was pinned before drawing any evaluation seeds.

## Fresh inputs

Each of the [ten seeds](seeds) generates 10,000 accepted cases per operation using the joint generator. For each row we hash the comma-separated opcode and nine arguments with SHA-256. If any input repeats within the evaluation, the entire incoming seed is replaced before replay. The [exclusion log](excluded.txt) records the rejected seed, zero-based row and duplicate digest. All four replacements concerned Rent Transition. The final corpus has 1,400,000 distinct inputs. Earlier iterations used different seeds, so small mean differences across releases cannot establish an optimization gain.

The [receipts](receipts.txt) bind each seed and implementation to the ELF and trace digests. [First seed export](shared.json) supports joint replay. These are finance kernels in LiteSVM, excluding token CPIs. The [separate rejection trace digest](rejections.txt) covers mutations on the first seed only.

## Scope of verification

The [linked translation checks](proof.json) cover eight Claim and ten withdrawal paths, two affine fee splits, exponent handoff and the zero-period shortcut. The helper contracts, initial loader state and rollback assumptions are explicit. Full power-loop equivalence is outside this proof.

The [alternative vault calculation](vault.json) accumulates liabilities with two additions and two overflow guards, then compares and subtracts. That is six instructions per balance, equal to three guarded subtractions. The emitted version retains the original 50-CU path. This is a static comparison of two representations.

## Independent comparison

The pinned Crust program has 10,184 bytes. [Historical data](historical.csv) compares our training measurements with the 9,952-byte [Crust receipt](https://github.com/Solizardking/Crust/blob/7cade47276e943fb672727f20284526325dda20c/native/receipts/finance-full-14-op-rematch.json) transcribed from the [previous comparison](../4.0-dev3/power-crust.csv). Rootbit led ten means, tied Vault Coverage and trailed Claim, Remove Liquidity and Fee Schedule. Those reported numbers are excluded from the fresh evaluation.

## Rebuild and check

    python3 rootbit.py --finance40 grid-d5w bench38/finance.root -o candidate.so
    python3 -m rb.translation40 bench38/finance.root candidate.so
    python3 -m bench38.holdout40 reports/4.0-dev4 reports/4.0-dev3/power
