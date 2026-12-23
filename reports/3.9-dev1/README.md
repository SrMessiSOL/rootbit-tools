# Rootbit 3.9.0.dev1 · Compact financial replay

## Local results

The opt-in size profile averaged 108.25471 CU (P95 265, maximum 558), up from 107.93529 CU. Size fell by 184 bytes. Rootbit led 13 operation means and tied Vault Coverage. Against the cheapest peer per input it won 1,244,003 times, tied 130,725 times and lost 25,272 times.

See [measurements](results.json), [operation means](operations.csv) and [ELF and CSV hashes](receipts.txt). The same [seeds and rent-case replacement](../3.8-dev2/README.md) were used for a controlled comparison. We reran every implementation and matched all 110 peer CSV hashes after sorting by seed and implementation. The 12-way matrix pins the older 10,184-byte Crust binary. All 140,000 separately mutated Rootbit cases returned compact error 1 (56.0278 mean CU).

The 6,192-byte ELF shares the fee split, reuses quotient normalization for large claims and shares result stores. Pump Curve uses the minimum budget for both lower bounds. The fee rounding test exhausts all 2,045 residues of the cash period. Advancing one period adds 2,000 to the initial base and 39 and 6 to the two fees. The spend function rises by one to three per step. Two decrements suffice and the resulting unused cash is at most two.

Vault Coverage stays at 50 instructions on success. Under the current lowering these comprise 20 loader checks and loads, nine input loads, one dispatch branch, six comparisons, six subtractions, six writes and two return instructions. The compiler runs the scoped vault proof again after relocation. This accounting does not establish a global lower bound.

## Peer receipt

[Shared corpus](crust-shared-seed.csv) compares 10,000 accepted cases per operation from the first seed to [Crust's published rematch](https://github.com/Solizardking/Crust/blob/525475b5278988cf9bb112825371aff859171c20/native/receipts/finance-full-14-op-rematch.json). The 9,952-byte peer ELF is reported by its authors. Independent replay remains pending. Rootbit averages 108.2765 versus 110.4091 CU, with ten lower means, one tie and three higher means. Pump Curve improved from 100.5571 to 93.4719 CU. Claim, both swaps and Fee Schedule cost more than 3.8 on this seed.

## Verification scope

The epoch verifier pins the example ELF, checks five TLV field accesses and the epoch branch, and proves local cursor bounds, selection and capped arithmetic with Z3. It assumes the canonical loader, clock and matching TransferFeeConfig record. It does not establish whole-program equivalence for arbitrary Token-2022 extensions, CPI effects or malformed layouts. The [joint protocol](../../bench38/REPLAY.md) exports four sets of 100,000 successful settlement fixtures and two rejection controls per operation. Those are fixture checks, separate from the 14 financial kernels.
