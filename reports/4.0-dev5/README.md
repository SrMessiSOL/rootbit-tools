# Rootbit 4.0.0.dev5 · paired finance evaluation

## Results

The [12-way summary](results.json) and [operation table](operations.csv) cover 16.8 million accepted executions. Rootbit led 13 means and tied the reviewed Crust binary at 50 CU for every Vault Coverage case. Against the cheapest peer on each input, Rootbit recorded 1,238,737 wins, 128,986 ties and 32,277 losses. Receipt Claim accounts for 29,837 losses. All 140,000 separately mutated inputs returned status 1.

| Same ten seeds | Mean CU | P95 | Maximum | ELF bytes |
|---|---:|---:|---:|---:|
| dev4 | 107.30361 | 254 | 552 | 5,984 |
| dev5 | 107.16075 | 254 | 552 | 5,976 |

The [paired comparison](paired.csv) uses another 1.4 million dev4 executions. Both swaps and Compute Budget save one CU per case. Wallet Allowance costs one more. The other ten operations are unchanged. The [paired totals](paired.json) reflect equal operation weights.

## Compiler changes

[Profile selection](selection.json) used only the historical 140,000 accepted examples from seed 10443294274603112228. The same 5,999-byte budget applied to all four profiles.

| Profile | Mean CU in training | Bytes |
|---|---:|---:|
| grid-d5w (dev4) | 107.35941 | 5,984 |
| range40 | 112.94233 | 5,952 |
| native40 | 107.55569 | 5,976 |
| flow40 | 107.21655 | 5,976 |

The experimental range40 backend splits the 128-bit dividend into two base-2^32 digits for small divisors and scales larger non-normalized divisors with a single integer multiplier. Native40 tests for a zero upper limb immediately after checking overflow. Both remain available for experiments. The selected flow40 keeps dev4 division.

Flow40 computes register liveness over the main control-flow graph, treats local calls conservatively and coalesces a copy across the Compute Budget branches. A bounded superoptimizer searches lists of unsigned comparisons for selectors 0 through 4. It minimizes length then weighted branch count and requires Z3 equivalence, including rejection of selector 0. The default weights are equal for operations 1 through 4. This search covers a small dispatch region, not arbitrary sBPF.

## Verification boundary

[Arithmetic certificates](division.json) cover the Euclidean decomposition, intermediate bounds, carry and quotient calculations. The exact linked short leaf expression is checked against the arithmetic model. The wide helper is pinned by digest. A complete instruction-level proof of every wide path is still open. [Translation checks](proof.json) cover paired settlement paths and selected fee operations under stated assumptions. The regression suite also compares linked leaf results for three profiles to arbitrary-precision arithmetic, including limb boundaries.

## Reproduction

    python3 rootbit.py --finance40 flow40 bench38/finance.root -o candidate.so
    python3 -m rb.translation40 bench38/finance.root candidate.so
    python3 -c "from rb.range40 import linked; print(linked(open('candidate.so','rb').read()))"
    python3 -m bench38.holdout40 reports/4.0-dev5 reports/4.0-dev4
    python3 -m unittest discover -s tests

The [ten new seeds](seeds) generated 1,400,000 unique opcode and argument tuples. The [exclusion log](excluded.txt) identifies two entire batches replaced for duplicate inputs before measurement. Input generation and baseline execution overlapped compiler development. Evaluation scores were withheld from selection. The selected SHA-256 was fixed before its first evaluation run. Each participant used a single ELF. These LiteSVM finance kernels exclude token CPIs.

The [trace digests](receipts.txt), [dev4 digests](dev4.txt) and [first seed export](shared.json) support comparison. The paired checker accepts a raw trace directory followed by this directory and the dev4 directory. Raw traces are local. Separate [invalid input measurements](rejections.txt) use 140,000 mutations of the first seed.

The Crust ELF is the reviewed 10,184-byte build. The [9,952-byte upstream receipt](https://github.com/Solizardking/Crust/blob/7cade47276e943fb672727f20284526325dda20c/native/receipts/finance-full-14-op-rematch.json) uses another corpus and is excluded.
