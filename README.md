# Rootbit Developer Experience 1.3 preview

For Rootbit 4.1.0.dev6. Python 3.10 or newer runs the portable CLI. A Solana installation, wallet or network connection is unnecessary for this walkthrough. Formal verification requires z3-solver 4.13.4.0 in the interpreter used by the CLI.

[Binding roadmap](ROADMAP.md) · [Current milestone and versions](STATUS.md) · [Canonical sources and migration](reports/c01/README.md)

## First project

In this development build, run `rootbit quickstart my-vault` to create a new project, compile its ELF and run the starter test offline. Use a new directory. The command never replaces an existing project. Add `--json` for the ELF hash and test count. The reported command time excludes installation and user input.

For the published 4.0.0 compiler, follow the individual steps below.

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

## Package commands in the 4.1 development build

From a project directory, try the following offline workflow.

```sh
rootbit pkg search units
rootbit pkg install units@0.9.0
rootbit pkg list --json
rootbit pkg verify
rootbit check --locked
rootbit build --locked
rootbit test --locked
```

Commit Rootbit.json and Rootbit.lock. The lock maps library names to content hashes. Keep local libraries available in vendor or a matching registry. Use `rootbit pkg restore` to fetch missing files by their locked content. It leaves modified files untouched and fails on mismatches. The bundled catalog is the default. An explicit HTTPS install needs a separately trusted `--sha256` pin.

Use `rootbit pkg add library.root` for a local library and `rootbit pkg remove library` to unpin it. Removal keeps the cached bytes. Run one package writer at a time. Lock updates replace the file atomically. The lock format stays compatible with 4.0. The optional `--locked` checks every entry, including unused packages, and requires the source under the current project's src directory. It never restores dependencies.

## Replay a generated test (development only)

In the quickstart project, keep the generated account and input fixture in tests/cases.json. Add this field to the first case and replace its expect mapping with the one shown.

```json
{
  "generate": {"input":"amount","min":0,"max":1000000,"count":32,"seed":41},
  "expect": {"state.value":{"scale":2,"offset":0}}
}
```

Run `rootbit test --locked`. Each JSON result identifies the case, iteration, seed and inputs. The first two iterations use the inclusive minimum and maximum. Subsequent values use a fixed deterministic sequence. A scale and offset compute the expected value from the generated input using integer arithmetic. Literal expectations still work. Supply an unsigned 64-bit range and seed, and a count from 2 through 10,000.

Replay one sample with `rootbit test --case 0 --iteration 11` or inspect the simulated instructions with `rootbit debug --case 0 --iteration 11`. Indices start at zero. For multiple inputs, use `"generate":{"inputs":{"a":{"min":0,"max":100},"b":{"min":0,"max":100}},"count":32,"seed":41}` with both names in the case inputs. Check a sum with `"expect":{"state.value":{"terms":{"a":1,"b":1},"offset":0}}`. The local simulator supports fixed data accounts. Use LiteSVM for CPI and PDA syscalls.

On failure, save the JSON error's `minimized` object inside a one-element array in a separate cases file. Replay with `rootbit test src/main.root tests/reduced.json`. The reducer retries up to 256 times and preserves the diagnostic. It may find a local minimum.

Run `rootbit build --source-map` to write `build/main.so.map.json` alongside the ELF. Check its ELF and source SHA-256 before use. Each range covers instruction slots from pc inclusive to end exclusive. Match `rootbit debug --case 0 --iteration 11 --line 6` to one-based original source lines. A null line indicates generated or unresolved code.

## Packages and templates

Run `rootbit packages` for the bundled catalog. Try `rootbit install units@0.9.0` from a project, followed by `rootbit deps` and `rootbit doctor`. The diagnostic checks all locked content, including unused entries. Use `rootbit restore` for missing bundled sources. Review digests separately before trusting other registries. The lockfile records SHA-256 rather than mutable version names. Dependency declarations have no installation scripts.

The bounded and amounts folders under starters (dx/starters in the source tree) are complete projects. Each separate template archive can be extracted at the root of a GitHub repository. After review, enable Template repository in its settings. The amounts template demonstrates integer SOL and lamport conversions, including the u64 maximum.

## Editing and testing

Install the VSIX using VS Code's Install from VSIX command. Point the machine setting rootbit.compiler at your trusted executable. Open trusted projects only. Try rbcounter, rbguard and rbpost snippets. Hover shows the declaration in the current buffer. Diagnostics use the active buffer only. Use rootbit check for the full project. Editors with LSP support can launch `rootbit lsp` over stdio. In an LSP client, Find References lists uses in the open buffer, including qualified fields such as `config.fee`. It skips comments, quoted text and ambiguous declarations. This is lexical navigation within a single file.

Use the language guide and specification included with this kit. The generated Tree-sitter parser provides editor structure. The compiler remains authoritative. The TextMate grammar is the syntax-highlighting asset for VS Code and the proposed GitHub integration.

## Editor preview

VS Code and LSP clients offer formatting, references, rename and keyword suggestions. Format edits require the same encoded IR. Rename applies only to unambiguous declarations in standalone, compiling programs and validates the edited buffer. Review edits before saving. In a project with a bundled package, open the matching vendor file as well as src/main.root to jump to definitions and complete names such as `sol::slot_age`. The server checks the open vendor bytes against the bundled digest. It does not read workspace files or resolve arbitrary dependencies.

Load dx/rootbit.lua from a trusted Neovim 0.11+ configuration. For Zed, use Install Dev Extension with dx/zed for experimental syntax highlighting. Zed needs access to the pinned grammar repository. The local VSIX uses rootbit-local and is a development build.

## Solana library preview

Run `rootbit install solana@0.1.0` in a project and place the following in src/main.root. Run `rootbit check` and `rootbit build` before adapting the fixture.

```text
program ledger
use solana as sol
input balance:u64 reserve:u64
account state signer mut owned value:u64
state.value = sol::spendable(balance,reserve)
accept
```

The library also provides after_transfer(balance,quantity,fee), slot_age(current,observed) and slot_deadline(start,duration). These use checked u64 arithmetic. The caller supplies actual amounts and slots. These helpers neither transfer funds nor query the network.

## Formatting and diagnostics

Use Python 3.10 or later on Linux and macOS with the portable rootbit executable. On Windows use rootbit.cmd with the Python launcher. The wheel installs the rootbit command on all three platforms. These builds require Python.

From a project directory, check formatting with `rootbit fmt --check`, then apply it with `rootbit fmt`. Formatting checks encoded IR equality before replacing the file. Run `rootbit lint --json` for style diagnostics and compiler checks. Both commands default to src/main.root and accept multiple explicit .root paths. A nonzero exit signals a diagnostic or failure.

## Observatory 1.1

Run the following in a trusted project. Inspect and scan use read-only public RPC. Verification needs the optional verifier and a program with proof obligations.

```sh
rootbit build --manifest
rootbit inspect --network devnet --program "$PROGRAM_ID"
rootbit verify --network devnet --program "$PROGRAM_ID"
rootbit scan --network devnet > baseline.json
rootbit scan --network devnet --previous baseline.json > next.json
```

Use mainnet-beta for Mainnet. Retain each successful snapshot and compare consecutive scans to index additions, upgrades and disappearances. A missing ID may have changed formats. Polling cannot recover short-lived changes between scans. Never replace a known-good snapshot with a failed scan.

The adjacent .manifest.json records CLI arguments (review paths before sharing), compiler version and source, IR and executable hashes. Keep the source revision, lockfile and compiler artifact for independent reconstruction. The manifest is a local declaration. Only an exact comparison against a trusted rebuild confirms matching bytes. No code is uploaded and the deployed ELF is unchanged.

The detector checks the upgradeable loader, executable pointer, full 120-byte ELF header, code length and zero padding. It does not identify a unique language. The snapshot covers only currently visible matching accounts. RPC filtering, size limits and scan timing affect coverage.

For repeated indexing use `rootbit index --network devnet --directory snapshots --interval 1800`. Use a single writer per network. Omit the interval for one pass. The indexer keeps per-slot history and atomically replaces the cluster JSON after a successful scan. Run once for each network, then review the two current files before copying them to docs/explore in the website repository. Failed scans stop the process. No uploads or background services are enabled by default.

### Activity and authorship

Use `rootbit activity snapshots/mainnet-beta.json --limit 10` to sample the latest finalized signatures referencing each candidate. Only transactions with a matching invocation log count. Truncation and unavailable history can hide activity. Fees, payers and compute units belong to whole transactions. A payer can represent many users. A transaction can appear under several programs.

For a voluntary declaration, run the following with your actual deployment and source revision.

```sh
rootbit claim --network mainnet-beta --program "$ID" --repository "$REPO" --commit "$SHA" > message.json
rootbit claim --network mainnet-beta --program "$ID" --repository "$REPO" --commit "$SHA" --signature "$PUBLIC_SIGNATURE"
```

Review the exact JSON, then use your own compatible authority wallet to sign those UTF-8 bytes without a newline as a detached Ed25519 message. The second command requires the attest extra and the base64 signature. It validates against current finalized authority, slot and executable hash. Share only the resulting public declaration. No key is requested. Immutable programs and authorities without direct signing support cannot use this mechanism. A signature proves control at verification time. It does not prove identity or reproducibility.

An independent reviewer should rebuild the pinned source in isolation with the recorded compiler and options and run `rootbit verify --network mainnet-beta --program "$ID"` for programs with proof obligations. Record the revision, compiler artifact, network, deployment slot and matching executable hash separately from declarations.

## Checked token operations in the 3.8 preview

The examples in verified/tokens use positional arguments. Amounts are base units and decimals are a u8 input. Use declared identifiers for every parameter.

| Helper | Account model | Example |
|---|---|---|
| solana.spl_transfer_checked | Classic SPL Token | classic.root |
| solana.token2022_transfer_checked | Token-2022 with explicit expected fee | fees.root |
| solana.token2022_mint_checked | Token-2022 mint and wallet | mint.root |
| solana.token2022_burn_checked | Token-2022 mint and wallet | burn.root |

Pin the callee with solana.token_program or solana.token2022_program. The checked fee helper requires the caller to supply the expected fee. The token program checks its current fee configuration. The epoch_fee.root example selects the older or newer schedule using clock.epoch and computes a capped, rounded fee. It requires the supported transfer fee extensions and excludes transfer hooks. The custody examples use a PDA signer. See [runtime measurements and proof boundaries](reports/3.8-dev2/README.md).

Run `rootbit verify verified/tokens/fees.root` with the verification extra. The SMT report includes a per-mint equation for successful modeled token paths. Balance changes plus newly withheld fees equal changes to modeled mint supply. It assumes distinct accounts, valid layouts and successful token CPIs. Paths containing custom interfaces omit this check. This does not prove that the external program will accept the transfer or that an arbitrary executable matches the IR.

## 3.9 compact finance preview

Build the fixed financial suite with Z3 installed.

    python3 rootbit.py --finance39 bench38/finance.root -o candidate.so

The profile checks the exact 3.8 layout before rewriting it. It prioritizes ELF size and keeps the explicit success return. Compare the [measured tradeoffs](reports/3.9-dev1/README.md) before selecting it. The [joint replay proposal](bench38/REPLAY.md) includes portable signed-settlement fixtures and a reader for the pinned shared finance receipt.

## 4.0 experimental finance compiler

Use the canonical financial source and an interpreter with Z3 installed.

    python3 rootbit.py --finance40 claim40 bench38/finance.root -o candidate.so
    python3 -m rb.translation40 bench38/finance.root candidate.so
    python3 rootbit.py build verified/tokens/epoch_fee.root -o epoch.so
    python3 -m rb.epoch40 epoch.so

The 256-profile search varies fee splitting, paired division, zero exits and single-word division. The search also varies zero-period handling and register use for Claim and exponentiation. The claim40 profile scales both wide ratios once, selects a verified fee layout and shares the false rent exit. The flow40 backend uses the grid-d5w arithmetic with a synthesized dispatch and global register liveness. The experimental range40 and native40 profiles change the division strategy. These profiles depend on the pinned finance layout. The translator checks specific paths under documented helper contracts. The epoch verifier covers the pinned example under a successful SPL transfer model.

See the [measurement report](reports/4.0-dev6/README.md) and [joint replay format](bench38/REPLAY.md) for the comparison scope.

## Project tools in 4.1.0.dev6

- Run `rootbit build --locked --emit md` from a project to generate build/main.md with instruction fields, account order, permissions, data offsets and available ABI constraints.
- With the local 3.9.1 VSIX and matching CLI, open a trusted local project folder containing Rootbit.json. The extension indexes src and lock-pinned vendor files. Try completions after an import alias and `::`. Find references across indexed programs with Shift+F12. The server validates in-memory dependencies against the project lock.
- Run `rootbit play` and open the loopback URL printed by the CLI. Choose an example, edit the JSON fixture and choose Run locally. Inspect the resulting state, instruction trace, documentation and source map. Compilation runs in the local CLI. Simulation accepts one concrete case for fixed data accounts, shows up to 256 steps and displays large integers as decimal strings. Use the CLI for project imports and generated suites.
