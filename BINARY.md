# Rootbit compiler 1.0

Write readable .root source, save the intermediate program as .rbb, or display its bytes as .bits. The compiler emits an sBPFv3 ELF for the Solana runtime. There is no on-chain Rootbit interpreter.

~~~sh
python3 rootbit.py examples/vault.root --emit rbb
python3 rootbit.py examples/vault.rbb --emit asm
python3 rootbit.py examples/vault.rbb --emit json
python3 rootbit.py examples/vault.rbb --emit so
~~~

## Binary layout

The [encoder and decoder](rb/ir.py) define the experimental format. All multibyte integers are little endian. The header is 52 42 06 01 in hex. A u16 symbol count precedes a sequence of UTF-8 strings, each prefixed by its u16 byte length. Records follow until EOF.

Each record contains a u8 statement opcode, u32 source line, two u16 counts for prefix and suffix symbols, and a u8 expression flag. Zero-based u16 symbol references follow in prefix then suffix order. The optional expression follows those references. Opcodes 0 through 14 represent program, input, account, callee, PDA, function, require, if, else, end, let, var, invoke, accept and store. Declarations and assignment targets retain symbolic syntax. Expression trees use numeric operations directly.

Expression tags 1 through 6 represent u64, string reference, name reference, attribute reference followed by its base, list and call. Lists and calls encode a u8 argument count, then the callee for calls, then child expressions. Tags 16 through 29 encode two children in prefix order for +, -, *, /, %, &, |, ^, ==, !=, <, <=, > and >=.

The frontend tokenizes source with the old lexer. The backend accepts both formats. The new path folds safe integer constants, reuses identical sibling expressions, discards unused simple immutable bindings, allocates spare account registers to top-level immutable locals in programs without CPI and uses dominating input comparisons to prove some overflow or zero-divisor checks redundant. Other expressions keep runtime checks.

## Backend changes in 0.7

The [scheduler](rb/schedule.py) specializes fixed-layout, single-account programs with scalar inputs and no PDA, calls to user functions or CPI. It uses a constant loader base, checks account and instruction lengths before access, ranks immutable inputs by whole-program use frequency, and retains frequently read inputs across branches. Backward liveness over the forward control-flow graph allows a final arithmetic result to reuse a register whose original value is dead on all successor paths. This pass only rewrites eligible sequences ending in a store. Other shapes use the general backend.

For trees with proven safe bounds, the compiler evaluates heavier subtrees first, uses immediates and schedules scratch registers by expression depth. Interval analysis includes bitwise operators and immutable snapshots of bounded fields. Unknown or possibly trapping operations keep their checks. Field bounds are invalidated at writes and control flow boundaries.

For eligible PDAs, the backend builds the canonical seed list with the bump, program ID and ProgramDerivedAddress suffix. It uses runtime SHA-256 and curve-validation syscalls. It accepts only the first off-curve result and compares all 32 address bytes. Bumps 255 and 254 have inline attempts. A compiler-generated bounded loop tests 253 down to 1. Only exhaustion falls through to the canonical runtime syscall. The static profiler allows 252 extra traversals. Source-level loops remain unsupported. The general search syscall remains available for programs with high stack use. The vault grew from 3,328 to 3,904 bytes.

Use trusted source and binaries only. This is a development compiler with experimental serialization and no independent security audit.

## Version 0.8

The frontend lowers fixed layouts, enum constants, constant-index arrays, bounded loops and standard operations into scalar declarations and checked instructions. Record 15 encodes close with a call expression. Token-2022 is an account modifier. program_id() can supply a pubkey payload for account creation. The existing header is retained. Older readers may reject programs using the new instructions. Static profiles and editor diagnostics refer to lowered lines when expansion changes source positions.

The fixed-layout path uses up to six registers for immutable arguments and locals, reserves three expression temporaries, and schedules proven-safe arithmetic over both registers and frame slots. Range facts for immutable locals follow branch scope and are restored at joins.

## Backend changes in 0.9

The scheduler records comparisons between immutable values as branch-local facts. A dominating x >= y guard allows a safe x - y with lower bound zero. Each branch gets a copy of its incoming facts, register assignments and free registers. A reverse walk of the statement tree merges reads from successor paths, allowing a dead register to hold a new local after its expression is evaluated. Seven registers are available on eligible paths. When r4 is live the scheduler restricts expression scratch space and preserves r4 during checked multiplication.

The existing IR also carries the new mint2022 and clockvar modifiers and TLV calls. Only a pair of adjacent, terminal classic SPL transfers with fixed signer and writable roles may use two CPIs. The compiler restores the instruction pointer after the first call. Other CPI sequences retain the earlier restrictions. This rule relies on the pinned classic Token Program preserving account layouts during Transfer.

The 1.0 backend carries frame addresses between adjacent immediate stores during CPI construction. Dynamic account lengths retain independent address calculations.
