# Rootbit 3.7 source and tooling specification

DX 1.0 targets the 3.7 compiler. [Language reference](../LANGUAGE.md) describes supported constructs and [binary format](../BINARY.md) describes the encoded representation. This document fixes the starter subset and project conventions. It does not define all compiler extensions.

## Starter subset

Sources are UTF-8 text in .root files. Use one statement per line, case-sensitive names and # comments. The following grammar describes the portable project examples. Braces denote repetition, brackets optionality and quoted text literal syntax. A final line may omit its newline.

```ebnf
program = "program" name EOL { import EOL } { declaration EOL }
          { statement EOL } "accept" [ EOL ] ;
import = "use" name [ "as" name ] ;
declaration = "input" field { field }
            | "account" name "signer" "mut" "owned" field { field } ;
field = name ":" "u64" ;
statement = ("require" | "prove") expression comparison expression
          | name "." name "=" expression ;
comparison = "==" | "!=" | "<" | "<=" | ">" | ">=" ;
expression = term { ("+" | "-") term } ;
term = atom { ("*" | "/" | "%") atom } ;
atom = decimal | name [ "." name ] | "(" expression ")"
     | name "(" expression { "," expression } ")" ;
name = letter { letter | digit | "_" } ;
decimal = digit { digit } ;
```

In this subset letters are ASCII A through Z or a through z. Use decimal digits 0 through 9. Reserved words cannot be identifiers. Operators at each precedence level associate to the left. All quantities in these examples are unsigned 64-bit integers. Overflow, underflow and division by zero reject execution. Division rounds down. A failed require rejects the instruction. A prove statement is a compile-time obligation and must be established on supported paths. The checked result must be the same regardless of initial output contents for the two starter programs.

## Interface and reproducibility

Inputs follow declaration order. A native u64 occupies eight little-endian bytes. The starter does not prepend a framework discriminator. Account constraints require signature, writability, program ownership and the declared layout. On rejection no state update commits. See the [native ABI](../protocols/rootbit-abi-1/README.md) for other types and metadata. Runtime instruction costs depend on the selected profile and execution environment.

The project root contains Rootbit.json, Rootbit.lock and src/main.root. Vendor paths use lowercase SHA-256 digests. Test inputs are JSON objects in tests/cases.json. Each case supplies inputs, accounts, an optional numeric status (default zero), and expected post-state by dotted name. Test execution uses the local simulator. Production integration requires separate runtime testing.
