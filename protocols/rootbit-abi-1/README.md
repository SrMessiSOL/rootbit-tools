# rootbit-abi-1 · native instruction profile

Version 1.0 of the native profile, frozen locally for review. This document defines the native instruction subset of the compiler manifest. A conforming producer or consumer MUST implement the rules below. The profile does not claim support for every compiler extension. The fixture is an encoding example, not a deployed transfer program.

## Manifest

A document is UTF-8 JSON with unique object keys, format `rootbit-abi-1`, and one instruction named by `program`. Names are case sensitive ASCII identifiers. Each starts with a letter or underscore, followed by letters, digits or underscores. Arrays preserve order. Numbers in the manifest are integers. Validate the structure with [schema.json](schema.json) and the cross-field constraints in [check.py](check.py). Unknown formats and unsupported semantics MUST be rejected. Metadata outside this profile needs a separate agreement.

## Wire bytes

`instructionBytes` is the exact length. Start with zero bytes. Each input has a unique name and a zero-based byte offset. Regions MUST fit and MUST NOT overlap. Gaps and trailing padding remain zero. Native encoders MUST NOT prepend a discriminator, version, length, or program address. A client using an Anchor IDL with a discriminator is using a different encoding.

| Input | Bytes | Encoding |
|---|---:|---|
| u8 | 1 | Unsigned integer, 0 through 255 |
| u64 | 8 | Unsigned little-endian, 0 through 18446744073709551615 |
| pubkey | 32 | Raw bytes in supplied order |

Reject missing values, out-of-range integers, lossy numeric conversions and keys of the wrong length. Test vectors use canonical decimal strings for u64 and lower-case hexadecimal for keys. Parse the decimal string into an exact integer before passing it to a generated client. Compiler exports are packed. An adapter reading a sparse layout MUST respect the offsets or explicitly reject it.

## Accounts and errors

Emit one meta per account in array order. Use `signer` and `writable` booleans, never inferred privileges. If present, flags must agree with these fields. Require distinct names and distinct 32-byte keys. Address resolution, account storage, signing and PDA derivation are outside this profile. This profile uses externally supplied keys, null or absent addresses, and no PDA definitions. The profile accepts fixed account layouts. Fields have unique names other than `key` and `owner`, explicit byte offsets and nonoverlapping regions within the declared size. Field types follow the input width rules. The `owned` flag describes an ownership check and adds no transaction privileges. Program ID is supplied separately.

`errors` is an optional object mapping names to distinct compiler-defined custom codes in [16, 2147483647]. Preserve codes exactly. Never add 6000. Zero denotes success. Codes 1 through 15 are reserved by Rootbit. Preserve unrecognized numeric failures. Message-bearing lists and codes outside the custom range may be tested as adapter extensions but cannot be claimed as source round trips.

## Frozen limits and conformance

The schema and semantic checks together define validity. Instruction length and account size are bounded to 32767 bytes. Account and input names must be disjoint. A layout with no fields uses absent, null or zero size. The manifest validator accepts nonoverlapping sparse regions. The reference encoder writes zeroes into gaps. Generate SDKs from packed compiler source only. The positional Rust client assumes packed order. Unknown extensions require separate negotiation. Changes incompatible with this wire format require a new format identifier.

From the compiler source root with Python 3.10+, jsonschema and Node 22 available, set P=protocols/rootbit-abi-1 and run

    python3 "$P/check.py" --manifest "$P/transfer.idl.json"
    python3 "$P/check.py" --client
    python3 tools/interop_c03.py
    cargo build --offline --locked --manifest-path "$P/Cargo.toml" --target-dir /tmp/rootbit-c03
    python3 "$P/replay.py" /tmp/rootbit-c03/debug/execute

Use an empty private target directory and the reviewed offline crate cache. The last two steps require Rust and the locked LiteSVM dependencies. The archived kit includes the profile files. The full replay needs the compiler source checkout. The vault is a test of encoding and state transitions. It does not bind the owner argument to a signer or verify the bump. Do not deploy it as a custody program.

The reference encoder, JavaScript and Rust each provide instruction data. The Rust runtime oracle constructs ordered metas independently. The separate client test checks account order and privileges. No signature verification, PDA derivation or network interaction is included. Custom statuses and account bytes are checked separately. Thanks to Solizardking for proposing a pinned replay in [issue 27](https://github.com/SrMessiSOL/rootbit/issues/27).
