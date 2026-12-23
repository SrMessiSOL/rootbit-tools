# Rootbit 3.8.0.dev1 · 14 financial operations

This local LiteSVM replay covers 100,000 distinct accepted inputs for each operation and each of 12 pinned implementations. The competing ELFs come from the previously reviewed comparison set. These results do not describe the latest upstream releases, rejection paths, token CPIs or Mainnet.

Rootbit used one 6,488-byte ELF with compact errors and the balanced finance profile. The compiler emitted identical bytes before and after the new token helpers and the same bytes as the previous optimized financial candidate. No zero-entry assumption was enabled. The new neutral-operand optimization produced no size change here.

Rootbit averaged 107.822941 CU with a nearest-rank P95 of 262 and maximum of 522. It led 13 operation means outright. Vault coverage tied Crust at 50 CU on all inputs. Against the lowest competing CU on each individual case the counts were 1,269,266 wins, 130,734 ties and zero losses.

## Replay notes

The comparison tree was 8e01937a3e335537a54364ee546771a85a6092bb. Compile compare/full.root with the development CLI and flags `--compact-errors --finance37 --balanced37`. Generate 10,000 cases per operation for each of the first ten seeds in allseeds with compare/full.py in joint mode and the reference vectors. The last seed supplies replacements only. Deduplicate the nine input values per operation in seed order. For seed 24599788652266836 replace zero-based row 101668 with reserve row 100000, retaining the original case number.

The decisions runner SHA-256 is 2d7b370bb4810c57197d2ef94ccd09c902501b221d8eee277395feeb63c3d320. The Crust ELF uses the Rootbit input adapter. Its CSV implementation field therefore reads rootbit. Identify it by the pinned ELF and receipt name. Each line in receipts.txt contains the seed, implementation key, ELF SHA-256 and output CSV SHA-256. The input hashes are in results.json. Each output was checked for matching case order, operation, implementation and ELF size. The table in operations.csv reports per-operation means and per-input outcomes.
