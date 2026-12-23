# C03 · Native ABI smoke test

Starting from 70f2375, run python3 -ISB tools/interop_c03.py in an offline environment with Node 22 and rustc on PATH. The test generates both clients from a maintainer fixture. Python packs the expected bytes directly with a fixed layout independent of the IDL. Each client matched eight 41-byte instructions, including values above the JavaScript safe integer range and the maximum u64. SHA-256 of both 328-byte streams

    9b115785fb67c63adc5c17f4e45d2c6e0775089996939f13c23d51030b21222d

Both checked account ordering, signer and writable flags and duplicate rejection. JS also rejected five invalid arguments. JS uses stand-ins for web3 classes. The fixture covers packed encoding only. No program execution, state comparison, live RPC or external client certification. Draft 2 remains open pending schema, validator, wider fixtures and execution evidence.
