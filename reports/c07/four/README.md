# C07 · Four local implementations

Local extension of the [original experiment](../README.md) at dd6d2f9034a9f3633c5ba501cd1f4407a0437729. The [comparison](comparison.csv) lists mean and maximum CU for accepted cases and separate means for the authority sweep. Only the first four numeric columns are main-run means. The two added references use the modular Solana Rust SDK (entrypoint 2.3.0 and CPI 2.2.1) and Pinocchio 0.6.0. These are pinned versions available locally. The maintainers wrote both adapters and share one fixture-specific implementation of the arithmetic and account checks. The SDK entrypoint, account access, PDA derivation and signed invocation paths differ. This is not independent third-party reproduction or a ranking of all possible implementations.

## Measurement

The new runs cover 100,000 accepted signed LiteSVM simulations and two rejected instructions per workload per new reference. The existing Rootbit and C results are reused from C07 under the same runner, deterministic quantities, synthetic identity, token programs and post-state checks. Epoch variants share one ELF. The six binaries per adapter were each built twice in separate target directories and compared byte for byte. See the [Rust pins](rust-pins.txt), [Pinocchio pins](pinocchio-pins.txt) and [source hashes](sources.txt).

| Operation | Rootbit | C | SDK Rust | Pinocchio |
| --- | ---: | ---: | ---: | ---: |
| Swap | 11934 | 13325 | 15554 | 13883 |
| Stake | 11928 | 13317 | 15524 | 13876 |
| Repay | 11930 | 13316 | 15524 | 13874 |
| Fill | 11933 | 13323 | 15552 | 13872 |
| Older fee | 4362.00 | 4417.00 | 5943.01 | 4642.01 |
| Newer fee | 4401.96 | 4418.00 | 5945.08 | 4644.08 |
| PDA custody | 4553.04 | 5842.04 | 7441.04 | 6154.04 |

The separate authority sweep reuses the pinned probe with 32 payers, 32 accepted inputs and two rejections for each workload. The same fee quantities repeat across authorities. The bump affects the PDA workloads. Neither these samples nor the conformance cases contribute to the main CU means.

## Token-2022 state and rollback

The [additional runner](../../../bench38/c07/token_matrix.rs) executes transactions in a local VM. It checks the owner and every data byte of the mint, source and destination after both success and rejection. The expected fee uses a u128 product with ceiling division and a cap. The destination starts with a balance of 123 and 11 units already withheld.

Each of the two epoch paths and the PDA path covers seven rate and cap combinations and twelve quantities. These include zero fees, a zero cap, 100% fees, rounding boundaries, the cap and a full drain. Each reference passed 252 positive checks and 31 negative checks. Negative inputs cover wrong decimals, mint or authority, frozen source, missing fee extensions, withheld or balance overflow, zero quantity, insufficient balance and a mismatched custody fee. Each rejection must come from instruction zero as a custom program error or InvalidAccountData. Initial testing exposed a difference in error representation. The harness now accepts both and preserves each exact reason in the rejection logs. Runtime failures are excluded. Exact error equality, signer balance and total transaction fee equality are outside this test.

## Offline reproduction

Use the reviewed local environment with Solana platform-tools v1.54, Rust 1.89.0-dev, the [locked packages](../../../bench38/c07/native/Cargo.lock) and no network. Set PATH to include the platform Rust and LLVM binaries, WORK to a fresh absolute directory and CARGO_HOME to the offline dependency store. The local build used existing crate archives and already unpacked packages for missing archives. Rebuilding twice checks determinism with these inputs, not independent authentication of cached source.

    for side in rust pinocchio
    do
        for suffix in '' -repeat
        do
            mkdir -p "$WORK/$side$suffix"
            CARGO_TARGET_DIR="$WORK/target$suffix" bash bench38/c07/native/build "$side" "$WORK/$side$suffix"
        done
    done

Follow the [main runner and sweep procedure](../README.md) for each new side. Use WORK/side for the main run and WORK/sweep/side for the probe. Preserve the runner filenames and collect the summaries in summary.csv and sweep.csv respectively. The .root.so suffix is the harness filename convention for every language.

Build the new token-matrix binary in an isolated copy of bench38 with the pinned local LiteSVM dependencies. For this experiment rustc linked the existing C03 debug dependency artifacts with optimization enabled for the runner. Keep its [identity](matrix-pins.txt) separate from the main and probe binaries. Stage the runner in WORK/matrix and each WORK/matrix/side together with the corresponding epoch_fee and custody_fees ELFs and the pinned Token-2022 image. Run from each isolated directory and capture stdout and stderr separately as SIDE-matrix.csv and SIDE-rejections.txt.

    python3 -B -m bench38.c07_four
    python3 -B -m bench38.c07_four "$WORK"
    python3 -B -m unittest discover -s tests

The first command validates recorded rows and regenerates the table. The second also checks local binaries, rebuilds and the new main and probe records. Keep production publication and any claim of external replication pending.

The full local regression passed 90/90 tests. The matrix checks were also run against the saved rejection logs, including negative controls for duplicates, omissions, wrong instruction indices and failures to complete.

The authority sweep reproduced all 224 paired rows per side. Rootbit had the lowest mean for every authority and workload pair among these specific builds. The lowest margin in the main run was 16.04039 CU against C on the new fee schedule.
