# C01 · Local candidate evidence

Base f848857 with the changes in the commit adding this report. Use that commit for reproduction. Scope is Linux x86-64, CPython 3.10, CLI 4.0.0.dev6, DX 1.3 and the local extension 3.8.0. The public release pin is unchanged.

Two exports of the staged source produced the same eight entries in [SHA256SUMS](SHA256SUMS), including the inner checksum file. Both used clean output directories, no network, an empty inherited environment and existing offline build tools. The wheel used setuptools 75.8.0, wheel 0.43.0 and packaging 24.2 with SOURCE_DATE_EPOCH=1700000000. The CLI and wheel contained the same 93 files for rootbit.py and rb/, all byte-identical. The matrix checker validates the wheel configuration only. The wheel contents were checked separately.

## Reproduction

In each clean export with the above build tools available offline, run the following from the source directory. Keep the two output directories independent. Compare the complete file lists as well as the hashes.

```sh
python3 -ISB tools/dx.py
python3 -ISB tools/check_versions.py
SOURCE_DATE_EPOCH=1700000000 python3 -B -c 'import setuptools.build_meta as b; print(b.build_wheel("dist"))'
(cd dist && sha256sum -c ../reports/consolidation/SHA256SUMS)
```

## Migration rehearsal

Keep the existing CLI, project, pinned dependencies, settings and build artifacts intact. Use a clean project copy and an absolute path to the candidate. Run both CLIs in separate copies. Review differences in ABI, program addresses, serialization, test results, binary hashes and compute profiles before switching tooling. Preserve the old extension and restore its compiler path if a check fails. No on-chain upgrade is implied.

```sh
export PATH="$PWD/dist:$PATH"
rootbit --version
rootbit new my-vault
cd my-vault
rootbit check
rootbit build
rootbit test
rootbit verify --against build/main.so
```

For this fresh example the test returned status 0 and state.value 42. The 456-byte ELF had SHA-256 `c0a64d22b911aaaef4c9701e3e65fb32cdda371bbdbf23573fa79d40e2c29145`. Without Z3, verification correctly reported an inconclusive result. With Z3 4.13.4 it reported proved for successful modeled IR paths and an identical rebuild. Check the reported scope and assumptions. This smoke test does not establish migration compatibility for existing deployed programs.

The clean source export passed all 60 tests with Z3 available and networking disabled using `python3 -B -m unittest discover -s tests`.

## Remaining evidence

Reconcile public release revisions with the local candidate, test upgrades from the public 3.7.3 package, validate SDK and editor compatibility and repeat the build independently on another host. C01 and C08 remain open. This report does not authorize a release.
