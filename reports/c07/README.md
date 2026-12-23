# C07 · CPI and Token-2022

Local evidence on base db4db27. This track measures signed LiteSVM simulations including token calls. Its costs have a different scope from the C06 financial kernels. The C implementation is a separate program written by the Rootbit maintainers. No external team has attested to this implementation or reproduced these results. Publication is pending.

## Workloads and measurements

[Comparison](comparison.csv) · [Rootbit totals](root-summary.csv) · [C totals](c-summary.csv)

Each side uses six ELFs and seven workloads. The old and new schedules use the same epoch_fee ELF. The account fixtures change the activation epoch relative to the clock. No transaction is sent to a cluster.

| Workload | Accepted checks | Negative cases |
| --- | --- | --- |
| Swap, stake, repay, fill | Updated state and four balances after two SPL Token transfers, including a PDA signer | Zero input and minimum above the quote |
| Old and new fee schedules | Source, destination and withheld amount after TransferCheckedWithFee | Wrong decimals and zero quantity |
| Custody with fees | Source, destination and withheld amount with a PDA signer | Wrong decimals and wrong fee |

The [harness](../../bench38/src/main.rs) resets each simulation to the same starting state. Both builds use the same program ID and local synthetic payer, token ELFs and LiteSVM runner. For markets, quantity is 1 + (7919 i mod 100000), multiplied by ten for fill. Fee transfers use 1 + (7919 i mod 999983). The old rate is 325 basis points, the new rate 25, with an absolute cap of 100. The benchmark asserts the expected post-state before accepting a result. Only accepted cases contribute to CU means and maxima. Rejection checks require an error, without comparing error codes.

Each implementation completed 700,000 accepted cases and 14 rejection checks. Rootbit had a lower mean in all seven workloads in this fixture. The smallest difference was 16.04039 CU on the newer epoch schedule. This outcome depends on the selected programs, layouts and authority. The C reference uses the standard PDA search syscall. Rootbit tries high bump values via hash and curve checks before its fallback. The measured differences include account parsing and code generation as well as derivation. These comparisons do not isolate a single optimization.

## Reproduction

[Source pins](sources.txt) · [C ELF pins](c-pins.txt) · [Rootbit and runner pins](../4.0-dev6/cpi-pins.txt) · [Compiler pins](toolchain.txt)

Use the approved offline environment. Set WORK to an empty absolute scratch directory and LLVM to the Solana platform-tools v1.54 LLVM bin directory. From the project root run

    mkdir -p "$WORK"/{root,c,root-rebuild,rebuilt}
    for side in root root-rebuild
    do
        for f in bench38/programs/*.root verified/tokens/{epoch_fee,custody_fees}.root
        do
            python3 -B rootbit.py "$f" -o "$WORK/$side/${f##*/}.so"
        done
    done
    bash bench38/c07/build "$LLVM" "$WORK/c"
    bash bench38/c07/build "$LLVM" "$WORK/rebuilt"

Both C builds and both Rootbit builds must match byte for byte. The harness expects filenames ending in .root.so on each side. The directory and SHA-256 pins distinguish implementations. In each of root and c, stage the approved runner and two pinned SPL images. In isolated, network-disabled scratch environments containing only the executable, runtime libraries and required images, run each side separately with RAYON_NUM_THREADS=1 and capture stdout as summary.csv.

    ./runner 100000 swap stake repay fill epoch_old epoch_new custody_fees

The actual C run scheduled independent processes per operation. Each initializes a fresh VM. Back in the project root, run

    python3 -B -m bench38.c07_compare "$WORK"

The comparator checks runtime hashes, program rebuilds, case counts, maximum consistency and the historical Rootbit totals. Reproducing the exact pinned runner requires the archived build environment. The committed runner source matches the measured harness source after formatting.

## Limits

The [C implementation](../../bench38/c07/reference.c) is for the fixture layouts only. It requires exact lengths and extension offsets. Its guards do not establish identical behavior for arbitrary account layouts, extension combinations or malformed transactions. It is not a production token program. The measured account fields do not cover all account bytes, logs or CPI traces. No general language ranking, live network throughput or proof of functional equivalence follows from these totals. Keep this track separate from comparisons with independently maintained programs.

## Authority sensitivity

The [probe generator](../../bench38/c07/probe.py) wraps the same operations in a loop over 32 synthetic signing identities. Each identity uses a repeated byte from 1 through 32 as the local test seed. It records the canonical bump outside the metered simulation. The supplemental runner used local LiteSVM dependencies from the C03 debug build. Its outputs are kept separate from the main release-runner measurements. The same probe binary served both implementations. See [probe pins](probe-pins.txt).

Generate the probe source with the following command and compile it in a disposable copy of the pinned harness using the locked dependencies already available offline.

    python3 -B bench38/c07/probe.py > "$SCRATCH/src/main.rs"

For each program directory, use the same isolation as the main measurement. Capture the following command as root-sweep.csv or c-sweep.csv in the reporting directory.

    ./runner 32 swap stake repay fill epoch_old epoch_new custody_fees

Validate matched authorities, bumps, operation coverage and case counts.

    python3 -B -m bench38.c07_sweep reports/c07

The 32 authorities cover bumps 255 (18), 254 (10), 253 (3) and 250 (1). Each uses 32 accepted inputs and two rejection checks per workload. This yields 7,168 accepted cases and 448 rejections per implementation. These are repeated quantities across identities. The epoch cases do not use PDA signing. The bump there identifies the paired fixture only. The [sensitivity report](sensitivity.csv) counts wins by authority mean.

## Regression

Full offline discovery passed 89/89 tests. The new tests include an incomplete summary, repeated operation, wrong rejection counts and mismatched bumps.

    python3 -B -m unittest discover -s tests

Rootbit had the lower measured mean for all 224 workload and authority pairs. Swap ranged from 11,934 to 13,553 CU for Rootbit and 13,325 to 20,825 CU for this C reference. The difference between means increased from 1,391 CU at bump 255 to 7,272 CU at bump 250. The latter group has only one authority.

## Rust and Pinocchio follow-up

The [four-way report](four/README.md) extends these measurements with two additional maintainer-built references, repeated builds, a matched authority sweep and Token-2022 state and rollback checks. The methodology is ready for review. No report was published.
