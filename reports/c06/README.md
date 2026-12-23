# C06 · Historical replay audit

Local preparation only. From the root of the trusted checkout run the following with TRACES pointing at the archived dev6 directories.

    python3 -B -m bench38.archive40 "$TRACES"

The [receipt](archive.json) records the 12 historical pins and integer CU totals. The audit checked ten input hashes, 120 trace hashes, case ordering, ELF sizes, 16,800,000 positive costs and all 168 operation means against [dev6](../4.0-dev6/operations.csv). The shared driver uses the label rootbit even for Crust. Identity depends on the archived receipt and provenance of its original run. This check cannot establish the executable identity independently or verify runtime state.

The archived Crust ELF measures 10,184 bytes. Before a new comparison, independently validate the 9,952-byte reference described in the [dev6 report](../4.0-dev6/README.md) under the same ABI and corpus rules. Preserve the historical pins. Evaluate reuse40 on training data before freezing a single candidate. Hold back ten new batches of 10,000 inputs per selector. Exclude prior seeds and repeated input keys. Retain per-entry receipts, ELF hashes and state checks. Require strictly fewer than 6,000 bytes, below 100 CU mean and 14 strict wins together.

## Fresh control

The [control report](control/README.md) records ten new batches against the historical Crust reference. C06 remains open. Replaying that build does not validate the new reference.
