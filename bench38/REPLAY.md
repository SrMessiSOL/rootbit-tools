# Joint replay proposal v1

Keep compute kernels and signed transactions in separate reports. Pin each source revision, compiler, exact build command, program ELF SHA-256, loader configuration, LiteSVM version and fixture SHA-256. Use one ELF per implementation across all 14 financial kernels. Compare identical ordered case IDs and verify all outputs before ranking. Report mean, P95, maximum, ELF size, rejection classes and strict wins separately. A receipt is an attestation by its producer. Independent reproduction requires rebuilding and replaying the program.

For the shared first seed run the following from the repository root. The comparison reads data only. It checks the external receipt schema, seed, corpus, peer ELF identity and coverage, then checks the local ELF and measurement hashes against root.log.

    python3 bench38/shared39.py receipt.json replay-directory

## Signed CPI track

    python3 bench38/settlement39.py swap > swap.bin
    sha256sum swap.bin

Repeat for stake, repay and fill. Each stream contains 100,002 records of nine unsigned little-endian 64-bit words. The first 24 bytes are instruction data (tag, quantity, minimum). Word four indicates success. The final five words are expected state at offset 40 and four token balances in account order. Zero placeholders on rejected rows are ignored. The final two rows must reject zero quantity and excessive minimum respectively. Reset the VM snapshot per row.

Use LiteSVM 0.18.1 and SPL Token 3.5.0 as pinned in the [runtime manifest](../reports/3.8-dev2/runtime.sha256). The reference fixture is in src/main.rs, function market. Account order is signing user, writable vault PDA, four writable token accounts and read-only classic Token program. Derive the PDA using vault and user bytes under the fixture program. Compare the whole transaction including both transfers, the PDA signature, and swap fee accounting. Publish the VM configuration and raw measurements separately. Do not sign on a public network.

No cross-project agreement or peer execution is implied by this proposal.

## 4.0 accepted-kernel exchange

Each implementation may publish an independent receipt for seed 31960883445933814. Use the [Rootbit example](../reports/4.0-dev1/shared.json) as a data contract. Seed is a decimal string. Corpus, ELF and measurement hashes are lowercase SHA-256 hex. For each opcode in order, store the count, sum of CU, nearest-rank P95 and maximum as integers. Verify every accepted output before calculating statistics. Use one ELF for all operations. Commit the exact sources, build recipe and raw trace hashes. The comparator checks the schema and corpus and reports first minus second in CU. It cannot authenticate the peer, recover raw samples or establish independent execution.

    python3 -m bench38.receipt40 export REPLAY_DIR 31960883445933814 > local.json
    python3 -m bench38.receipt40 compare local.json peer.json

The local exporter expects candidate.so, root.log and SEED/{full,rootbit}.csv. The log contains seed, implementation, ELF digest and CSV digest separated by spaces. Hash the input and result files as emitted. A full comparison uses all ten evaluation seeds in the 4.0 report. The historical shared seed 10443294274603112228 is reserved for training in this experiment. The CPI track remains separate.
