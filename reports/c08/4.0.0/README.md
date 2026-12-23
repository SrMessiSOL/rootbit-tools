# Rootbit 4.0.0 · Local release review

Signed source revision 45335ffe8475a71bb9eb00adc389b2384d6e212f. The only change under rb/ since [RC1](../rc1/README.md) is the version in __init__.py. The CLI and wheel use 4.0.0. DX 1.3 remains a preview. The editor has its own version 3.8.0. The ABI stays at rootbit-abi-1 version 1.0.

## Release notes

- [Language and binary semantics](../../c02/README.md) and [ABI validation and clients](../../c03/README.md) document how to move projects between compiler versions.
- [Arithmetic and settlement checks](../../c04/README.md) cover specific models. [Ratio optimizations](../../c05/verified/README.md) remain opt-in. These proofs do not cover arbitrary programs.
- [CPI and Token-2022](../../c07/four/README.md) compare four maintainer implementations. Publish the methodology and limits separately under C07 once authorized.
- The [C06 replay](../../c06/control/README.md) rechecked 120 archived CSVs. The measured Rootbit configuration used 5,984 bytes and averaged 106.72 CU with 13 strict wins and one tie. This is historical evidence with the earlier Crust reference. No new benchmark was run. O04 in 4.4 retains the competitive targets and independent validation of the 9,952-byte Crust build.

## Verification

[Artifact hashes](SHA256SUMS) · [Upgrade and rollback](migration.json) · [Editor](editor.json) · [Public baseline](channels.json)

Two separate clean exports of the signed source used the same local toolchain offline. Run tools/dx.py and build the wheel in each export with the [RC1 procedure](../rc1/README.md). Compare both distributions and repeat the installer check for each one. Use Python 3.10+ and z3-solver 4.13.4.0 for the verification suite.

    python3 -ISB tools/preview_c08.py A/dist B/dist
    python3 -B tools/install_c08.py OLD_DIST A/dist PIP_WHEEL
    python3 -B tools/install_c08.py OLD_DIST B/dist PIP_WHEEL
    python.exe -I tools/windows_c08.py A/dist
    python3 -B -m bench38.c06_verify
    python3 -B -m unittest discover -s tests -v
    python3 -I tools/roadmap.py --require 4.0

All eight files matched byte for byte, including the checksum list. Both portable CLIs and both wheels reproduced six pinned C07 ELFs each. Both migration receipts were identical. Three 3.7.3 projects preserved source, rebuilt legacy IR and matched seven output types each after upgrade and rollback. Coverage is limited to these fixtures and this build toolchain.

The Windows Python 3.13.9 installation and the unpacked VSIX passed activation, diagnostics, correction, references, definition and completion in a temporary trusted VS Code profile. Marketplace installation and upgrades of existing profiles remain untested.

The offline regression suite passed 95 of 95 tests with Z3 enabled. An older mixed dist directory failed the embedded version check and was archived separately. Both clean exports and the refreshed staging directory passed the version check. Verify all eight entries with this report’s SHA256SUMS from inside dist. The inner checksum file covers only the DX build.

## Hold for owner decision

The last command must fail while C07 and C08 remain open. The three GitHub heads still match the baseline. PyPI and GitHub agree on the 3.7.3 wheel hash. The reviewed public VSIX 3.7.2 digest also matches. Before distribution:

1. Obtain explicit owner approval for integration and publication. Review signatures and required checks again. Publish the C07 methodology separately and reconcile documentation across repositories.
2. Review the publisher identity (currently rootbit-local) and the PyPI workflow (currently pinned to 3.7.3). Never run the old workflow for 4.0.0. Any changed package inputs require two new builds, updated hashes and repeated tests.
3. Verify the authorized GitHub assets against the signed manifest before any registry transfer. Check downloaded bytes, clean installs and the website before closing C08.
4. Stop on any mismatch. Keep original project sources and dependency locks. Restore the pinned 3.7.3 wheel in an isolated environment and select the prior VSIX. Preserve receipts and issue a new patch version for any published correction.
