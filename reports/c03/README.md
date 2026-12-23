# C03 · Native ABI 1.0

## Initial encoding smoke test

Starting from 70f2375, run python3 -ISB tools/interop_c03.py in an offline environment with Node 22 and rustc on PATH. The test generates both clients from a maintainer fixture. Python packs the expected bytes directly with a fixed layout independent of the IDL. Each client matched eight 41-byte instructions, including values above the JavaScript safe integer range and the maximum u64. SHA-256 of both 328-byte streams

    9b115785fb67c63adc5c17f4e45d2c6e0775089996939f13c23d51030b21222d

Both checked account ordering, signer and writable flags and duplicate rejection. JS also rejected five invalid arguments. JS uses stand-ins for web3 classes. The fixture covers packed encoding only. No program execution, state comparison, live RPC or external client certification.

## Local freeze

Reviewed revision dc2ca80e46668fedae75b1cf440cba8b28e87984. The [native profile](../../protocols/rootbit-abi-1/README.md) includes commands, [schema](../../protocols/rootbit-abi-1/schema.json), [semantic validator](../../protocols/rootbit-abi-1/check.py), [file pins](../../protocols/rootbit-abi-1/SHA256SUMS) and a locked Rust harness. The transfer fixture, vault source and initial checks originate in the maintainer research snapshot 4238011c7e32a4922df309674d36c92acb06b314. Only this reviewed subset enters the local kit. No external PR or third-party endorsement is included.

* Bytes. Python packs from validated manifest offsets. Generated JavaScript and Rust match it for all eight vault inputs. The independent Rust harness also reconstructs each 41-byte input without reading the manifest. Separate tests check ordered privileges and application errors. The reference supports sparse layouts. Generated clients are for packed source.
* Execution. LiteSVM 0.18.1 loaded the compiled ELF into a new VM for every invocation. Each of the three encoders drove three successes and five expected custom failures, including overlapping conditions. There are eight distinct cases, repeated across clients. The oracle supplies account metas independently. No RPC, transaction signatures or signature verification. No claim of signer authentication.
* State. After each local transaction the runner reloaded the vault and compared all data bytes, owner and lamports. It expected subtraction only on success and unchanged state for codes 16, 17 and 18. These guards fail before the store. This does not test rollback after a write, other programs, CPI or PDA resolution.

A second run in a clean export of the signed revision reproduced [execution.json](execution.json) byte for byte. The kit built and verified offline. Node 22.14.0, rustc 1.99.1 and CPython 3.10 were used. SHA-256

    2b671725a62a65aca23557288bf3c02361dadca3fa7f6fd02da20f3bd378ad8f  schema.json
    55312c595e71c5812284d5cab49f2855cf15c9c1fe706a5f984f35f9381847f3  execution.json

## Prior criteria

C01 source reconciliation regenerated the same registry from the four pinned trees and historical artifacts. The release asset is a GitHub VSIX. Public package reproduction in full and a live editor session were never established. C02 historical vector hashes still match. Earlier artifact pins refer to earlier revisions. A frozen local ABI does not change any public release.

Regression on the freeze revision passed 76/76 with python3 -B -m unittest discover -s tests in an offline environment with the local Z3 and jsonschema dependencies. The independent client and VM runs above are separate.
