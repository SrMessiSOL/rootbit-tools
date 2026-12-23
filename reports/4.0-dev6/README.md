# Rootbit v4.0.0.dev6 · finance and CPI

## Measured results

The [12-way comparison](results.json) covers 16.8 million accepted executions. Rootbit led 13 [operation means](operations.csv) and tied Vault Coverage at 50 CU. Compared with the cheapest peer for each input, the candidate won 1,244,499 times, tied 128,477 and lost 27,024. Receipt Claim accounts for 24,850 losses. All 140,000 mutations on the first seed returned status 1.

| Same ten seeds | Mean CU | P95 | Maximum | ELF bytes |
|---|---:|---:|---:|---:|
| dev5 | 107.23110 | 256 | 501 | 5,976 |
| dev6 | 106.95683 | 255 | 500 | 5,992 |

The additional 1.4 million dev5 executions support a [paired comparison](paired.csv) and [case counts](paired.json). Receipt Claim improved by 4.20675 CU on average, but Remove Liquidity regressed by 3.64037 CU and cost more on 87,428 withdrawals. Before promoting the profile, evaluate a Claim-only scaling path on a different corpus. No post-evaluation tuning is reflected here.

## Selection and code generation

We used [four profiles](selection.json) on a dedicated historical corpus of 10,000 accepted examples per operation. The optimizer minimizes mean CU with a 5,999-byte budget, then compares P95, peak and size. The winner and its digest were recorded before its first holdout replay. Input generation and execution of peers overlapped compiler development. Holdout scores were excluded from profile selection.

| Training profile | Mean CU | P95 | Max | Bytes |
|---|---:|---:|---:|---:|
| flow40 (dev5) | 107.21655 | 257 | 484 | 5,976 |
| compact44 | 107.14512 | 257 | 484 | 5,968 |
| blocks40 | 106.98344 | 256 | 483 | 5,968 |
| claim40 | 106.94471 | 256 | 483 | 5,992 |

The bounded optimizer compares two entire piecewise fee blocks. It proves equality over unsigned 64-bit inputs and ranks the layouts with low, plateau and high weights of 1, 1 and 8. Both sites use the selected layout. False rent transitions reuse the common zero-write path. Claim and withdrawal share a normalization factor on the wide path. This is a specialized pass for a pinned finance layout.

## Verification

The [settlement proof](proof.json) checks paired paths with the shared scale and the linked fee layout. The [division report](division.json) includes symbolic cuts spanning 109 wide slots, the short leaf expression, carry bounds and Euclidean contracts. It uses fixed instruction identities, separate mathematical lemmas, a positive divisor, the specified calling convention and the modeled sBPF semantics. The cut checks and lemmas do not constitute a single end-to-end machine proof for every execution of the compiler or Solana runtime.

[Vault search](vault.json) enumerates 15 checked reduction trees per side. All 225 pairs cost 50 instructions with the current loader, output layout and one guard per arithmetic operation. This is a bound within that search space. The existing implementation remains selected.

## Evaluation data

The [seeds](seeds) differ from dev5 and training. Each input key consists of the opcode and nine arguments. A duplicate discards its whole incoming seed before scoring. The [log](excluded.txt) lists seed, zero-based row and digest. [Trace hashes](receipts.txt), [baseline hashes](dev5.txt) and [first-seed export](shared.json) bind the corpus and ELF identities. Separate mutation results have their own [digest](rejections.txt).

The Crust ELF in this replay is the reviewed 10,184-byte version. The [9,952-byte receipt](https://github.com/Solizardking/Crust/blob/7cade47276e943fb672727f20284526325dda20c/native/receipts/finance-full-14-op-rematch.json) describes a different corpus and is excluded.

## Independent signed CPI simulations

[Seven workloads](cpi.csv) exercise six separate Rootbit programs and the SPL Token 3.5.0 and Token-2022 11.0.0 binaries from the checksum-verified LiteSVM 0.18.1 archive. Each case uses a signed simulated transaction against initialized state. Each workload runs 100,000 deterministic quantities plus two invalid cases. These are separate Rootbit-only integration measurements. They are neither randomized 12-way results nor measurements of live applications. The [program hashes](cpi-pins.txt) match the locally rebuilt programs. The epoch cases use the same program with different clock settings.

## Local checks

    python3 rootbit.py --finance40 claim40 bench38/finance.root -o candidate.so
    python3 -m rb.translation40 bench38/finance.root candidate.so
    python3 -c "from rb.wide40 import certify; print(certify(open('candidate.so','rb').read()))"
    python3 -m bench38.holdout40 reports/4.0-dev6 reports/4.0-dev5
    python3 -m unittest discover -s tests

With the local raw trace and tokenbench38 directories, use the paired checker and CPI validator.

    python3 -m bench38.paired40 TRACE_DIR reports/4.0-dev6 reports/4.0-dev5
    python3 -m bench38.cpi40 TOKEN_DIR
