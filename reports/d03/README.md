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

## 4.1.0.dev6 · Standalone browser and project indexing

This preview supersedes the dev5 limitations on browser execution and unopened files. D03 remains open for Marketplace publication.

Build the static directory with the official Pyodide 0.27.7 npm tarball. The builder checks the SHA-512 pin before unpacking a fixed list of assets. Use a new output directory.

```sh
python3 -ISB tools/browser/build.py /path/to/pyodide-0.27.7.tgz dist/playground
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist/playground
```

Open http://127.0.0.1:8080/ in Chrome. Any static server can supply these files. The browser runs the Python compiler in a WebAssembly worker. No compiler service or local Python installation is needed by the visitor. The initial page and assets require a static origin. After initialization, compilation and simulation work offline in the loaded tab. Offline reload is not guaranteed. The local CLI still provides its separate loopback mode. Before any public distribution review runtime licensing and third-party notices.

With Chrome and playwright-core available, run `node tools/browser/check.cjs dist/playground OUTPUT_DIRECTORY` using a fresh empty results directory. The test intercepts static requests locally, disconnects after initialization, checks all three examples at 1440, 390 and 320 CSS pixels and exports the final cases. On the tested build each ELF and complete simulation object matched native Python compile_text with the same inputs. Coverage is limited to the three included single-file programs and fixed accounts.

The local VSIX was unpacked and its extension.js, indexer.js and package.json compared to the sources. The Windows VS Code 1.105.1 extension development host loaded these files with the 4.1.0.dev6 wheel in an isolated Python environment. An initial untrusted test workspace prevented activation. A fresh disposable test process with workspace trust disabled for that invocation used the maintainer-created fixture only. The normal editor profile was untouched. With only main.root open, references included a nested source and the pinned vendor declaration. Definition, hover, completion, live diagnostics and removing the nested file from the index passed. This does not test Marketplace installation.

Index scope is documented in editor/README.md. The server accepts disk snapshots from the extension. Open documents override disk snapshots until closed. Other clients must implement the same notifications for unopened files.

Offline full regression passed 118/118 in 136.790 seconds. Local hashes follow.

```text
e9809e384b0001fb2416189c8ea5b20aa652c53f874d8351bbec7a94ed4806cb  rootbit-3.9.1.vsix
822c2315dd9cf47215b78fc4cb7ddc33119d643810b839daac46378e3cf93229  rootbit_solana-4.1.0.dev6-py3-none-any.whl
```
