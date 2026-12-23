# Rootbit Developer Experience 1.1

For Rootbit 3.7.1. Python 3.10 or newer runs the portable CLI. A Solana installation, wallet or network connection is unnecessary for this walkthrough. Formal verification requires z3-solver 4.13.4.0 in the interpreter used by the CLI.

## First project

Unpack the developer kit and use the absolute path to its rootbit file. From a trusted source checkout, run `python3 tools/dx.py` first, then start in dist. In a POSIX shell use these commands.

```sh
export PATH="$PWD:$PATH"
rootbit new my-vault
cd my-vault
rootbit doctor
rootbit check
rootbit build
rootbit test
rootbit verify --against build/main.so
rootbit play
```

If the archive tool did not preserve executable permissions, use `python3 /absolute/path/to/rootbit` instead. The generated program bounds an amount at one million, proves that its double fits within two million, and writes to a signed program-owned account. The fixture expects 42 for 21. The verify command checks the declared proof obligation and compares the rebuilt ELF. It does not certify arbitrary on-chain behavior.

The playground starts on a random loopback port. Open the printed address, choose Bounded quote, Counter or Fee range, then compile with Ctrl+Enter or Cmd+Enter. Inspect the assembly, cost profile, interface or JavaScript SDK. The download is an ELF. The playground does not sign or deploy transactions.

## Packages and templates

Run `rootbit packages` for the bundled catalog. Try `rootbit install units@0.9.0` from a project, followed by `rootbit deps` and `rootbit doctor`. The diagnostic checks all locked content, including unused entries. Use `rootbit restore` for missing bundled sources. Review digests separately before trusting other registries. The lockfile records SHA-256 rather than mutable version names. Dependency declarations have no installation scripts.

The bounded and amounts folders under starters (dx/starters in the source tree) are complete projects. Each separate template archive can be extracted at the root of a GitHub repository. After review, enable Template repository in its settings. The amounts template demonstrates integer SOL and lamport conversions, including the u64 maximum.

## Editing and testing

Install the VSIX using VS Code's Install from VSIX command. Point the machine setting rootbit.compiler at your trusted executable. Open trusted projects only. Try rbcounter, rbguard and rbpost snippets. Hover shows the declaration in the current buffer. Navigation and diagnostics do not resolve cross-file dependencies. Use rootbit check for the full project. Editors with LSP support can launch `rootbit lsp` over stdio.

Use the language guide and specification included with this kit. The generated Tree-sitter parser provides editor structure. The compiler remains authoritative. The TextMate grammar is the syntax-highlighting asset for VS Code and the proposed GitHub integration.

## Formatting and diagnostics

Use Python 3.10 or later on Linux and macOS with the portable rootbit executable. On Windows use rootbit.cmd with the Python launcher. The wheel installs the rootbit command on all three platforms. These builds require Python.

From a project directory, check formatting with `rootbit fmt --check`, then apply it with `rootbit fmt`. Formatting checks encoded IR equality before replacing the file. Run `rootbit lint --json` for style diagnostics and compiler checks. Both commands default to src/main.root and accept multiple explicit .root paths. A nonzero exit signals a diagnostic or failure.
