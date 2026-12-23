# C08 · Local preview review

The signed source under test is 7baf398ba25a141a088d46734d71ecac542d1baf. Two fresh git archives produced identical [hash inventories](SHA256SUMS). The seven packages are the Python CLI zipapp, Python wheel, VSIX, DX kit, grammar and two starter templates. The eighth entry is the internal checksum file. Local versions are compiler 4.0.0.dev6, DX 1.3, VSIX 3.8.0 and rootbit-abi-1 version 1.0. This is a preview. No stable distribution or registry state is certified.

## Reproduction

On Linux x86-64 use two empty source exports from the revision above and the offline C01 build inputs. Use CPython 3.10, setuptools 75.8.0, wheel 0.43.0 and packaging 24.2. Run in each export with no network, no credentials and no inherited outputs.

    python3 -ISB tools/dx.py
    python3 -ISB tools/check_versions.py
    SOURCE_DATE_EPOCH=1700000000 python3 -B -c 'import setuptools.build_meta as b; print(b.build_wheel("dist"))'

From the checkout containing this report set PYTHONPATH to the approved z3-solver 4.13.4.0 directory alone. The verification helper runs child compilers in an empty directory without site initialization.

    python3 -ISB tools/preview_c08.py "$FIRST/dist" "$SECOND/dist" > preview.txt
    cmp preview.txt reports/c08/SHA256SUMS

The helper checks archive integrity and duplicate members, compares both output sets and compiles all six C07 sources through both zipapps and both wheel imports. All 24 ELFs matched the pre-existing [runtime pins](../4.0-dev6/cpi-pins.txt). Without the verifier dependency the custody contract fails with the documented verify-extra diagnostic. Wheel import here does not test installation or executable shims. Editor execution and published package provenance require their own evidence.

## Draft review and recovery plan

- Review the [new CPI and Token-2022 evidence](../c07/four/README.md) and outstanding [C06 limitations](../c06/control/README.md). These changes add benchmark references, state checks and offline verifiers. They do not change default compiler semantics.
- Before a stable release, reconcile public channels with the intended release matrix, verify clean installation and editor execution, check final artifact signatures and repeat the two-export check on the actual release revision. Keep the prior release, dependency locks and verified manifests accessible.
- Test upgrading a copy of a project. Compare program state, ABI, clients and ELF against the previous deployment. Stop on unexplained drift. Restore the original lock and previous CLI and editor versions in an isolated copy and repeat the baseline tests. Treat deployed program upgrades as separate decisions.
- C06 remains deferred. C07 publication, review and the owner decision remain outstanding. No automatic merge, release or deployment follows from the local checks.

The final local regression passed all 90 tests with the preview checker present.
