# What does a token CPI cost in Rootbit?

We compared four implementations of seven workloads in LiteSVM. The figures below include the token calls. The [financial kernel measurements](../c06/control/README.md) cover a different scope and should be read separately.

## Mean compute units per successful simulation

| Workload | Rootbit | C | Rust SDK | Pinocchio |
|---|---:|---:|---:|---:|
| Swap | 11,934 | 13,325 | 15,554 | 13,883 |
| Stake | 11,928 | 13,317 | 15,524 | 13,876 |
| Repay | 11,930 | 13,316 | 15,524 | 13,874 |
| Fill | 11,933 | 13,323 | 15,552 | 13,872 |
| Older fee schedule | 4,362.00 | 4,417.00 | 5,943.01 | 4,642.01 |
| Newer fee schedule | 4,401.96 | 4,418.00 | 5,945.08 | 4,644.08 |
| PDA custody | 4,553.04 | 5,842.04 | 7,441.04 | 6,154.04 |

Rootbit recorded the lowest mean in all seven workloads for these builds. The narrowest difference was 16.04 CU against C on the newer fee schedule. [Unrounded results and maxima](four/comparison.csv)

## How we measured

Each implementation used six binaries. Both fee schedules ran on the same binary with different epoch fixtures. Each workload used 100,000 successful simulations per implementation, for 2.8 million successful simulations across the four implementations. Rejections and the separate sweep of 32 authorities are excluded from these means.

The Token-2022 matrix checked 252 successful cases and 31 rejections per implementation. It compared mint and token account owners and data after success and rejection. The cases include rounding, caps, full drains and invalid transfers.

## What the results establish

Rootbit maintainers wrote the reference programs. Rust and Pinocchio share fixture arithmetic and account checks. Independent teams have yet to reproduce these measurements. The matrix allows two error representations and does not establish identical error codes, payer balances or transaction fees. No transactions were sent to a public cluster.

[Base fixtures and runner](README.md) · [Reference versions, hashes, coverage and reproduction](four/README.md)
