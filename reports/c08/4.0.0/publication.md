# Rootbit 4.0.0 · Publication record

## C07 · Public comparison

[Method, coverage and limitations](https://github.com/SrMessiSOL/rootbit-tools/blob/v4.0.0/reports/c07/public.md) · [Reproduction](../../c07/four/README.md) · [Public table](https://rootbit.org/4.0/#tokens)

The signed source includes seven signed-CPI workloads for Rootbit, C, Rust SDK and Pinocchio. The project maintains these adapters. The public comparison separates the authority sweep and Token-2022 state checks from accepted CU measurements. Independent third-party replication remains open. No new benchmark numbers were generated for publication.

## C08 · Distribution

The owner authorized publication and the two maintenance PRs subject to review and CI. The earlier [local review](README.md) describes the frozen inputs. The release source and both merged PRs are traceable through the signed merge bb2e5df926331fbe92cfceb0b6a5cce1630a37fd. GitHub verified 35 incoming commits in #6 and three in #7. Both passed 96 tests on their final heads. [Main CI](https://github.com/SrMessiSOL/rootbit-tools/actions/runs/51459977172) passed.

- [GitHub v4.0.0](https://github.com/SrMessiSOL/rootbit-tools/releases/tag/v4.0.0) points at that merge. Two clean offline builds reproduced [all eight hashes](SHA256SUMS). Downloaded all nine assets including SHA256SUMS.all and compared them byte for byte. The release includes DX 1.3 and VSIX 3.8.0 as previews. The frozen build channel label local-release identifies the original build inputs.
- [PyPI 4.0.0](https://pypi.org/project/rootbit-solana/4.0.0/) was published through [Trusted Publishing](https://github.com/SrMessiSOL/rootbit-tools/actions/runs/51460706697). The pypi environment allows exactly one branch, main. The wheel downloaded via pip matched the GitHub file with SHA-256 a3dddf53781897cf9d9b0471f77371314863cc112cd1368b87221b66126d9824.
- With Python 3.10.12 in a clean isolated environment, the downloaded wheel ran the release example offline. The default project compiled to a 456-byte ELF and the test returned status 0 with value 42. Installing units@0.9.0 populated Rootbit.lock and passed the dependency and doctor checks. The base wheel excludes optional Z3.

### Repeat the checks

In a fresh environment with all release assets downloaded to the current directory, run the following commands.

```sh
sha256sum -c SHA256SUMS.all
python -m pip download --only-binary=:all: --no-deps --dest registry rootbit-solana==4.0.0
cmp registry/rootbit_solana-4.0.0-py3-none-any.whl rootbit_solana-4.0.0-py3-none-any.whl
python -m pip install --no-index registry/rootbit_solana-4.0.0-py3-none-any.whl
rootbit --version
rootbit new my-vault
cd my-vault
rootbit doctor
rootbit check
rootbit build
rootbit test
rootbit install units@0.9.0
rootbit deps
rootbit doctor
```

### Website

[Website PR 39](https://github.com/SrMessiSOL/rootbit/pull/39) passed browser, regression and signature checks. GitHub Pages deployed signed merge 8d90298c7bd05eef85e5d1a16699bbf904818428. The public home page, guide, benchmark explorer, [4.0 installation page](https://rootbit.org/4.0/) and both downloadable CSVs matched the reviewed files byte for byte.
Chrome checked five routes at 1440, 390 and 320 CSS pixels, including mobile navigation, installation links and CSV downloads. No horizontal page overflow was observed.
