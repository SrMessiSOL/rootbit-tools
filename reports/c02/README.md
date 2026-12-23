# C02 · RB 6.1 compatibility baseline

The wire version is independent of the CLI release. [Vectors](ir61.json) are lowercase hex from the 3.7.3 wheel in the [C01 replay](../c01/README.md). To regenerate, retain build/main.rbb immediately after the public build --emit rbb for each project and hex-encode the bytes. Keep the original C01 hashes as independent expectations. Run the checks with python3 -B -m unittest discover -s tests -p test_ir61.py.

## Layout

All integers are unsigned little-endian, without padding. The four bytes 52 42 06 01 identify this grammar. A u16 count precedes the symbol pool. Each entry is a u16 byte length followed by UTF-8. References are zero-based u16 indices. The encoder interns on first use after frontend and wide lowering. The complete blob is limited to 1 MiB.

Records run to EOF. Each starts with opcode u8, line u32, prefix count u16, suffix count u16 and expression flag u8 (0 or 1). Prefix and suffix symbol references appear in that order before the optional prefix-encoded expression. Lines are one-based, strictly increasing and at most 1,048,576. Missing lines decode as empty rows.

Statement opcodes in order from zero

    program input account callee pda fn require if else end let var invoke accept STORE close prove invariant ensures

An assignment uses STORE with a prefix through the equals sign. let, var, pda and fn also carry a prefix through equals. These five and require, if, invoke, close, prove, invariant and ensures require an expression. Only require can carry a suffix (else and its operands). invoke and close encode the entire named call. Decoding precedes program type checking.

| Tag | Payload in wire order |
|---|---|
| 1 | u64 integer |
| 2, 3 | string or name reference |
| 4 | attribute reference, base expression |
| 5 | u8 length, elements |
| 6 | u8 argument count, callee, arguments |
| 16–29 | left and right expressions |

Binary tags increase in this order

    + - * / % & | ^ == != < <= > >=

Each expression permits up to 256 nodes and depth 128 counting the root at zero. The legacy RB 05 token stream has a separate decoder. Unknown versions have no implicit upgrade. The tests pin rejection of unknown versions, incomplete symbols, invalid line numbers and missing symbol references.

## Scope

The preview must compile each historical blob to its recorded ELF and emit identical IR for both retained starter sources. The fresh project is decode-and-compile coverage only. Preserve these fixtures when adding new formats. A change to encoding or default code generation needs an explicit compatibility review. See the default profile below for type rules, stable diagnostics and the complete wire table exercise.

## Default profile and reproduction

Revision e96071c9e61d52a6d862f4d504e90cdbbec26681. See [language rules](../../LANGUAGE.md#40-default-compiler-semantics), [diagnostics](../../rb/diagnostics.py) and [tests](../../tests/test_semantics.py). The compatibility boundary covers the default Python compiler. The external ABI, formal arithmetic proofs and benchmark-specific optimizations have separate roadmap criteria.

Use the C01 offline root with only the pinned public wheel and run python3 -ISB /vectors_c02.py from [this generator](../../tools/vectors_c02.py). Compare stdout bytewise with [wire.json](wire.json). The four source strings are wire fixtures, including syntax-only cases. The suite compares bytes with the old encoder, walks the records independently and checks decoding and truncation. It covers all 19 statement tags, six expression primitives, 14 binary operators and the legacy token table. The RB 05 layout starts with 52 42 05. One-byte token indices start at one in the order in test_legacy_table. Zero ends each line. Tags 253 and 255 prefix identifiers and UTF-8 strings with a one-byte length. Tag 254 precedes a little-endian u64. No guarantee extends to unknown future tags or every possible byte sequence.

SHA-256 of historical IR fixtures

    972316908fe2e2c1a2b3a50e28ec08d70a1444225c1bba222bd5a4d8c4f2bb1d  ir61.json
    963b5e7629621905ebeca512064c09e78726d0b66f7d9414814379ddd199f7a6  wire.json

In an isolated Linux environment with CPython 3.10 and the pinned Z3 dependency run

    python3 -B -m unittest discover -s tests
    python3 -I tools/roadmap.py

The scalar oracle checks 8 operations × 24 input pairs × 2 optimization modes against exact Python integers and rollback expectations. Additional checks exercise u8, range and wide boundaries, user and compact errors, all five diagnostic stages and CLI output. The instruction simulator covers local fixed accounts. These results do not assert syscall execution, exhaustive mathematical equivalence or Mainnet behavior.

Two clean exports built using the [C01 procedure](../consolidation/README.md) matched on all eight [artifact hashes](SHA256SUMS). Both portable executables diagnosed the bounded starter successfully. This local build retains the preview version. Identify it by revision and hash, since the new diagnostic interface changes the wheel relative to C01.

Final regression on this revision passed 74/74 tests. Repeating the isolated C01 migration with the candidate hash replaced in a temporary copy of the replay tool and expected receipt reproduced all 21 comparisons. The original C01 pins remain unchanged.
