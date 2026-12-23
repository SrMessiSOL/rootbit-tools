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

The preview must compile each historical blob to its recorded ELF and emit identical IR for both retained starter sources. The fresh project is decode-and-compile coverage only. Preserve these fixtures when adding new formats. A change to encoding or default code generation needs an explicit compatibility review. Full language type rules, diagnostics and coverage of remaining constructs are pending.
