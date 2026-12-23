# Rootbit 4.0.0rc1 · Local candidate

Candidate source 44ef109bddd895cf6fd2d2017a67fc2414e13f10. The signed commit pins compiler 4.0.0rc1, DX 1.3, editor 3.8.0 and ABI 1.0. No release tag, public upload, deployment or integration is authorized by this report.

## Draft release notes

- The compiler enforces the documented [language and binary behavior](../../c02/README.md). The [ABI](../../c03/README.md) includes a schema, validation and client interoperability tests.
- [Division and settlement evidence](../../c04/README.md) covers specific instructions and assumptions. [Ratio profiles](../../c05/verified/README.md) remain opt-in. The fastest historical configuration regressed on mixed-width cases.
- [C06](../../c06/control/README.md) measured 106.72 mean CU, 5,984 bytes and 13 strict wins for reuse40 against the older Crust build. The newer Crust artifact remains unverified. The separate [C07 report](../../c07/four/README.md) compares maintainer-built CPI implementations.
- Python 3.10 or later is required. Contract verification needs z3-solver 4.13.4.0. Keep the compiler in a dedicated environment. Use only trusted compiler paths with the editor.

## Candidate verification

[Hashes](SHA256SUMS) · [Migration](migration.json) · [Editor](editor.json) · [Channel snapshot](channels.json)

Two clean exports from the signed source reproduced the CLI, wheel, VSIX, two starters, grammar, DX kit and inner checksum file. The [C08 packaging instructions](../README.md) apply with this source revision and this directory's checksums. No older preview hashes were overwritten. Both CLI and wheel built six programs in both exports. All 24 hashes matched the C07 inputs.

In an isolated Linux environment, install_c08.py creates two disposable virtual environments, invokes pip from a pinned local wheel with no index or dependencies, checks package dependencies and runs the installed console scripts. Both exports gave identical receipts. The fresh project and both public starter templates passed check and test. Program ELF, IR, IDL, Rust, TypeScript, JavaScript and test output matched 3.7.3. The candidate accepted old IR, verified its own manifest identity, and rejected modified vendor content. After an in-place upgrade and downgrade, the same suite reproduced the original results. This sample cannot establish compatibility of every project.

    python3 -B tools/install_c08.py "$OLD_DIST" "$CANDIDATE_DIST" "$PIP_WHEEL"

OLD_DIST contains the reviewed public 3.7.3 wheel and DX 1.2 kit. PIP_WHEEL is the pinned pip 26.1.2 archive. Run the following command on Windows with Python 3.13 and VS Code installed per user.

    python.exe -I tools/windows_c08.py CANDIDATE_DIST

On Windows, Python 3.13.9 installed the wheel in a clean venv. The VS Code 1.105.1 extension test host loaded the unpacked VSIX payload from a disposable directory with its own settings and extensions path. It activated for a .root document and used the installed rootbit.exe. Invalid text yielded a diagnostic. Correcting it cleared the error. References, definition and completion worked. This covers the actual desktop host in a trusted context, not Marketplace installation, a user-profile upgrade or every editor feature. The publisher remains rootbit-local.

## Release decision and recovery

The three repository heads matched the C01 snapshot, including the default HEAD of rootbit-dev. GitHub and PyPI had the same CLI 3.7.3 wheel hash. The GitHub VSIX 3.7.2 hash matched the reviewed artifact. The public channels do not yet carry a coordinated 4.0 release.

1. Keep the current public artifacts, original projects, dependency locks and verification receipts. Review the signed source and the remaining C06 and C07 decisions. Obtain explicit authorization before any public action.
2. Prepare the final version matrix in a separate reviewed revision. Rebuild all artifacts twice from that exact revision and repeat installer, migration, editor and regression tests. A version change invalidates the RC hashes.
3. Stop on unexplained artifact drift, account-state mismatch, packaging errors or inconsistent registry identities. Restore the previous pinned CLI in an isolated environment and select the previous editor extension. Restore the saved project and lock, then compare its build against the original receipt. The Linux CLI downgrade was tested. Public registry recovery and the editor downgrade remain rehearsals to perform separately.
4. Treat on-chain upgrades as separate decisions. This candidate does not deploy programs or alter existing accounts.

## Final regression

The complete offline suite passed 92/92 with Z3 enabled. The roadmap readiness check still reports C06, C07 and C08 pending. This evidence is for candidate review only.
