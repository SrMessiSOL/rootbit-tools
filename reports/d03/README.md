# D03 · Local development preview

Compiler 4.1.0.dev5 and VSIX 3.9.0. D03 is open. The founder authorized parallel development during D01 and withheld publication.

## Reproduce

1. Run `python3 -B -m unittest discover -s tests -p test_project41.py -v`. The suite exercises lock parsing, digest mismatches, alias navigation across two entry points, hover, completion, document updates, generated Markdown and simulated state.
2. Run `python3 -ISB tools/dx.py` and inspect the package matrix. Install the preview extension only in a trusted test project. Configure the matching CLI and open Rootbit.lock, the imported vendor files and the source together. The server resolves open documents without reading arbitrary filesystem paths. Closing the lock reverts to bundled pins only. Cross-project references, unopened files and full lexical shadowing are outside this implementation.
3. From a generated project run `rootbit build --locked --emit md`. Compare build/main.md between the portable executable and the installed wheel.
4. Launch `rootbit play`. Use the URL printed by the local CLI. In each example choose Run locally, check status 0, trace and documentation, then enter malformed JSON and verify that the stale ELF cannot be downloaded.

## Local evidence

- The portable and installed CLI generated identical Markdown for the starter. The installed playground returned the exact unsigned 64-bit maximum as a decimal string.
- Chrome passed the playground flow at 1440, 390 and 320 CSS pixels. The bounded quote returned 4985, the counter 7 and the fee example 25. There was no horizontal document overflow at these widths.
- The packaged extension script matched the source byte for byte and passed Node syntax checking. LSP tests used protocol messages. An interactive VS Code extension-host smoke test remains pending.
- The current playground runs in a browser backed by a loopback Python process. It supports single-file compilation, a concrete simulation with a bounded trace, ABI, JavaScript client, Markdown, source map, assembly, profile and ELF download. Standalone browser execution without a CLI remains pending.
- The local publisher is rootbit-local. Confirm the authorized Marketplace identity and test the final package before requesting a separate publication decision.

Local package SHA-256

```text
cd141461201b5f9a7c7523fdf405b379ac0cb8d3a608251f8bf16b252751793b  rootbit-3.9.0.vsix
7e103bd296bc53cc12432c0a300f701203dfa8294e22cc792ec41fc4c078ea93  rootbit_solana-4.1.0.dev5-py3-none-any.whl
```

Offline regression passed 117/117 tests in 119.502 seconds with `python3 -B -m unittest discover -s tests -v`.
