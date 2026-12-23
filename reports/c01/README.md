# C01 · Canonical sources and migration

[Source registry](sources.json) pins commit and tree pairs, build hashes and the ownership decision for each of 51 differing shared paths. The inventory covers 1,166 paths including modes. It is a snapshot. Refresh it before changing a release pin.

| Surface | Authoritative source | Version and disposition |
|---|---|---|
| Public trunk, Astro site, docs, playground, 30 examples and SDK | SrMessiSOL/rootbit | README 3.5.0, private TS package 3.4.0. All eight SDK paths match dev. |
| Published CLI and editor | SrMessiSOL/rootbit-tools | DX 1.2, PyPI 3.7.3, GitHub VSIX 3.7.2. Distribution history only. |
| Preview compiler, CLI, starters, editor | candidate fa4642b in the tools lineage | [Component matrix](../../versions.json) at that commit. CLI 4.0.0.dev6, DX 1.3, local VSIX 3.8.0. |
| Research | SrMessiSOL/rootbit-dev | README 3.7.0. Preserve historical measurements and ABI draft material for C03. |

SrMessiSOL/rootbit is the single integration and future release source. Until reviewed integration, build the preview exclusively from the candidate. Each future distribution must reference a reviewed trunk commit. Never overlay repositories. Keep policies, workflows and repository metadata with their owners. Preserve public site outputs until regenerated from reviewed source. The candidate descends from the tools pin, retains its 135 paths and covers all compiler paths from both other repositories. Path coverage alone does not establish semantic equivalence.

## Reproduce the snapshot

Use a complete GitHub recursive tree response for the pinned public revision and trusted local Git mirrors for dev and tools (including the candidate). Export each tools revision separately. Follow the [offline build procedure](../consolidation/README.md) for each, using the corresponding tools/dx.py and empty output directories. Verify the [PyPI wheel](https://pypi.org/pypi/rootbit-solana/3.7.3/json) and [GitHub asset](https://github.com/SrMessiSOL/rootbit-tools/releases/tag/vscode-v3.7.2) against the registry. From the project root run in isolation

    python3 -ISB tools/reconcile.py main.json DEV TOOLS OLD/dist NEW/dist official.vsix > replay.json
    cmp replay.json reports/c01/sources.json

The public wheel rebuilt exactly. All eight preview hashes repeated. The public VSIX and local 3.7.2 have identical JS, grammar, snippets and language configuration. Packaging, license layout and publisher differ. The preview changes JS. Full public VSIX byte reproducibility and editor execution remain unverified.

## Upgrade and rollback

Keep 3.7.3 and its lockfile. Copy the project twice without build outputs. Use a separate pinned CLI per copy and confirm each with rootbit --version. Run rootbit check, rootbit test and rootbit build --manifest in each. Compare tests, ELF, binary IR, IDL and generated clients. Check the manifest compiler field separately. Recompile the old .rbb with the preview and compare the ELF. On any discrepancy retain the original project and CLI, discard preview outputs and investigate before switching. Never regenerate a lock to silence an integrity error.

For the exact [migration replay](migration.json), use a disposable offline Linux root with CPython 3.10, empty environment, writable temporary directory and no credentials. Copy both pinned wheels into /data, OLD/dx/starters into /data/starters and the migration tool into the root. Run python3 -ISB /migrate_c01.py /data and compare stdout bytewise with migration.json. Both published starters and a fresh 3.7.3 project matched across all seven outputs. Both CLIs rejected a modified vendored dependency. This covers those fixtures only. No deployment, SDK runtime or wallet is involved.
