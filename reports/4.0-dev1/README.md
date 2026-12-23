# Rootbit 4.0.0.dev1 · Financial replay

The compact candidate is 5,968 bytes and averaged 117.45274 CU across 1,400,000 accepted cases. P95 was 297 and maximum was 542. The previous preview measured 6,192 bytes and 108.25471 CU on a different corpus. Keep the older profiles available. This version trades compute for size.

## Profile selection

[Training results](training.json) cover three variants for one shared historical seed. Only compact met the strict byte budget. The selector evaluates mean, P95, maximum and ELF size. It rejects dominated candidates and minimizes mean within budget. This is selection over three measured implementations, not an exhaustive optimization. From the repository root use

    python3 -m bench38.select40 TRAINING_DIR 5999

TRAINING_DIR contains 10443294274603112228/full.csv and NAME.csv plus NAME.log for each profile. Its parent contains NAME.40.so. The selector checks the input and measurement digests, the binary hash and the operation and case order. Keep the measured artifact identical throughout evaluation.

The compact route scales a nonzero high limb with a small divisor into the normalized wide path. The split route divides the small case in two digits. The speed route retains the prior bounded path. All three share a quotient digit function. Tests check the two-correction estimate bound in Z3 and exercise emitted arithmetic on 74,000 cases. This does not prove the complete compiler.

## Held-out replay

Rootbit led 13 means outright and tied Vault Coverage at 50 CU. Against the lowest-cost peer on each individual input it won 1,177,996 cases, tied 137,992 and lost 84,012.

[Seeds](seeds), [receipt hashes](receipts.txt), [operation means](operations.csv) and [summary](results.json) cover 12 implementations including Rootbit. Each seed contributes 10,000 accepted cases for each of 14 operations. Each input tuple was checked for uniqueness across the ten seeds. This run uses the established mixed-width generator and LiteSVM decision harness. The 11 peer binaries come from the previously reviewed set. The separate [rejection receipt](rejections.txt) covers 140,000 Rootbit mutations on the first evaluation seed, all returning compact error 1, mean 58.142 CU.

A lower operation mean is a win. Per-case wins compare Rootbit with the minimum of all peer costs on precisely that case. For aggregation place the receipts in run.log next to candidate.so, seeds and the per-seed directories. Run bench38/aggregate.py with Python assertions enabled. The raw CSV files and ELFs are not embedded.

## Crust and interoperability

The pinned local Crust ELF is 10,184 bytes. The [published Crust receipt](https://github.com/Solizardking/Crust/blob/45094ac0744f4fb3935d5db0d72f42301c099d78/native/receipts/finance-full-14-op-rematch.json) identifies a 9,952-byte ELF. Its accepted corpus matches the training corpus only. On that [historical comparison](training-crust.csv), Rootbit compact has eight lower means, one tie and five higher means. Treat this as in-sample evidence. There is no local replay of that newer binary. See the [first held-out receipt](shared.json) and [exchange protocol](../../bench38/REPLAY.md).

## Token-2022

[Scoped verifier output](epoch.json) checks the canonical epoch fee ELF, including its transfer descriptor and error propagation. Z3 checks arithmetic and conservation under the stated successful transfer model. The verifier assumes valid accounts and the standard token callee. Hooks, custom extensions, arbitrary programs and a proof of the callee itself remain outside this scope. The kernel benchmark does not include token CPI costs.
