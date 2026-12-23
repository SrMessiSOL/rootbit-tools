# C06 control with the historical Crust ELF

Local run on signed base 73cd32f898af04bb4e86bebfc4495ce380ecbd63. This control does not qualify as a completed C06 comparison.

| Criterion | Observed | Met |
| --- | --- | --- |
| One Rootbit ELF under 6,000 bytes | 5,984 | Yes |
| Mean below 100 CU | 106.7203907143 | No |
| 14 strict operation wins | 13 plus one tie | No |
| 12 participants on ten new batches | 16,800,000 accepted simulations | Yes |
| New Crust artifact independently reproduced | Historical 10,184-byte build only | No |

[Full ranking](results.json) · [Operation scores](operations.csv) · [Program and trace hashes](receipts.txt) · [Per-entry index](manifest.json)

Rootbit used reuse40 throughout, selected before evaluation for the [mixed-width behavior](../../c05/verified/README.md). CU P95 was 254 and maximum 529. Vault Coverage tied Crust on all 100,000 inputs at 50 CU. Against the lowest other CU per input, Rootbit recorded 1,244,160 strict wins, 128,663 ties and 27,177 losses. Receipt Claim contributed 25,016 losses, Remove Liquidity 2,134 and Add Liquidity 27. Operation wins compare arithmetic means, not individual win counts.

## Crust provenance

The [Crust rematch receipt](https://github.com/Solizardking/Crust/blob/7cade47276e943fb672727f20284526325dda20c/native/receipts/finance-full-14-op-rematch.json) declares 9,952 bytes and SHA-256 ebf25f9bc57e8c9a041debb11b0ed428e2e4cecd97845fa6d37bd2cd8bde36b7. We verified the receipt fields, training fixture hash, counts and operation coverage. The Git tree and release inventory provided no matching ELF. The four GitHub Actions runs at that revision listed only one artifact, crust-ctc1-developer-preview. The earlier [request for reproduction steps](https://github.com/Solizardking/Crust/pull/193#issuecomment-7976970104) remains outstanding.

[Training only](training.csv) compares a new local measurement with those reported values on seed 10443294274603112228. Rootbit measured 106.74926 CU and Crust reported 110.40906 CU. Rootbit had ten lower means, three higher means (Claim, Remove Liquidity and Fee Schedule) and one tie. This is a comparison of receipts, not independent execution of that build. The 12-way control instead uses Crust SHA-256 b7cb6b158144b1ee0d9aa1c3425e6343d69e56125fb53b55f61df22e529cd3d1. No reported value was substituted into the control.

## Scope and reproduction

Each [seed](seeds) supplies 10,000 accepted cases per operation in ten batches of 1,000 alternating application and wide draws. The generator uses the joint corpus convention. The key comprises the opcode and nine arguments. One entire [batch](excluded.txt) was discarded before scoring due to a duplicate. All 1.4 million retained keys are distinct within this evaluation. Previous 4.0 seed lists and the training seed are excluded. This does not assert disjoint individual inputs across historical runs.

The offline runner loads each pinned sBPF image into LiteSVM separately. Signature checks are off. Each simulation starts with six output words filled with 0xff. The runner checks success and exact final bytes against the oracle including any header. Quasar and TypeSOL use a one-byte instruction prefix. Those two and Anchor have an eight-byte account header. The harness uses the internal label rootbit for the Crust ABI. Identities follow ELF pins. Results cover accepted kernels only, excluding rejection semantics, CPI and signed transactions.

The [environment pins](environment.txt) identify the local generator, harness and orchestration. Full re-execution needs those archived inputs and approved binaries. The compact files here allow offline score verification without any participant programs. Each SEED.cu.z is a zlib stream of 140,000 little-endian records, 12 unsigned 32-bit CU values in manifest column order. Zero-based row i denotes opcode 1 + floor(i/10000) and case i mod 10000. The verifier rebuilds the 120 CSV files in memory and compares hashes, means, P95, maxima and per-input outcomes. It cannot establish provenance or program correctness on its own.

    python3 -B -m bench38.c06_verify

To regenerate the compact files from an archived run directory containing candidate.so, seeds, run.log, results.json, operations.csv and all raw seed directories, set RUN and OUT to separate absolute paths and use an empty output directory.

    python3 -B -m bench38.c06 "$RUN" "$OUT" > "$OUT/manifest.json"

Keep this control fixed. A new Crust replay needs a separately reviewed artifact and new evidence. If tuning Rootbit against this sample, reserve a fresh holdout before making a new performance claim.

## Regression

The offline verifier reconstructed 120 original CSV digests from the compact files. Full discovery passed 86/86 with Z3, including four new replay tests. Earlier runs hit the 10-second timeout on the C04 terminal 3 obligation under load. Only the fixed-width terminal proof wall limit changed to 60 seconds. The formulas and requirement for UNSAT are unchanged.

    python3 -B -m unittest discover -s tests
