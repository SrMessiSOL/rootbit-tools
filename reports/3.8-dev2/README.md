# Rootbit 3.8.0.dev2 · Local replay

## Financial kernels

One 6,376-byte ELF averaged 107.93529 CU across 14 equally weighted operations. It led 13 operation means outright and tied Vault Coverage at 50 CU. Across individual inputs it beat the cheapest peer 1,244,502 times, tied 130,539 times and lost 24,959 times. The under-105 target and the sweep remain open.

Build from the repository root with Z3 4.13.4.0 installed.

    python3 rootbit.py --finance38 bench38/finance.root -o candidate.so
    python3 -m unittest discover -s tests

The opt-in profile matches an exact compiler layout, shares quotient code, uses compact errors and sets the return value explicitly. It checks the Vault Coverage path with Z3 at build time under the valid single-account loader model. This covers arithmetic guards and six writes on success. Other operations have differential coverage.

[Results](results.json) pin the input files and all 12 ELFs. [Operation means](operations.csv) cover 100,000 distinct accepted inputs per operation, 16.8 million executions in total. The first ten [seeds](seeds.txt) contribute 10,000 per operation each. For seed 26450739821190115 one duplicate rent input at zero-based row 108734 was replaced with reserve row 100000 from the last seed, preserving its case ID. [Receipts](receipts.txt) list seed, implementation, ELF SHA-256 and measurement CSV SHA-256. Peer measurements were reused across compiler variants with unchanged inputs and artifacts. To aggregate raw replay exports, place the first ten seeds in seeds, receipts in run.log and full.csv and implementation CSVs under each seed directory alongside the top-level candidate.so. Run bench38/aggregate.py with Python assertions enabled. Raw traces and third-party binaries are excluded.

Separately, 140,000 mutations of the first corpus were rejected by Rootbit with compact error 1. This is outside the accepted means.

## Shared corpus with Crust

Crust's [new receipt](https://github.com/Solizardking/Crust/blob/525475b5278988cf9bb112825371aff859171c20/native/receipts/finance-full-14-op-rematch.json) describes a 9,952-byte binary. The local 12-way replay pins the older 10,184-byte ELF. On shared seed 10443294274603112228 the accepted corpus hashes match. [Measured Rootbit versus reported Crust](crust-shared-seed.csv) gives 107.9656 versus 110.4091 CU, nine lower means, one tie and four higher means. Rebuilding and independently replaying the newer Crust ELF is pending. Rejection distributions differ.

## Signed settlement in LiteSVM 0.18.1

[Runtime results](runtime.csv) record total and maximum transaction CU and negative controls separately. Build the harness with cargo build --release --locked from bench38 in a trusted isolated environment. Compile verified/tokens and bench38/programs examples with rootbit.py build, naming outputs NAME.root.so. Place them alongside the two LiteSVM token fixtures in the working directory and run

    tokenbench38 100000 classic fees mint burn custody_classic custody_fees epoch_old epoch_new swap stake repay fill

Each simulation starts from fixture state. Amounts vary deterministically. These are signed local transactions with fixed accounts and reserves. The four market programs include token CPIs and PDA custody. Only nine implementations have compatible settlement artifacts. Crust, Rattle and Sated have no matching pinned artifact here. These costs are separate from the financial kernels.

The six static token examples check IR and compiled behavior before and after optimization under a modeled token callee. The epoch example has a fee arithmetic proof and runtime checks on both sides of the epoch transition. Dynamic extension parsing and arbitrary Token-2022 programs remain outside that equivalence proof.
