# GitHub Linguist readiness

Status: preparation only. No upstream request has been submitted.

The proposed name is Rootbit, the primary extension is .root, and the TextMate scope is source.rootbit. The grammar archive includes the MIT license and a TextMate grammar. The separate Tree-sitter parser serves editor tooling. The registry fragment deliberately omits language_id. Do not assign a different language in .gitattributes to obtain statistics.

## Evidence still required

Review the current [upstream policy](https://github.com/github-linguist/linguist/blob/main/CONTRIBUTING.md). For this multi-file extension the current minimum is 2,000 files indexed in the previous year excluding forks, with broad distribution across independent public repositories. New and hobby languages can still be declined. A generic .root search includes unrelated projects. Start with [candidate files](https://github.com/search?q=path%3A%2F%5C.root%24%2F+%22program%22+%22accept%22+NOT+is%3Afork&type=code), then inspect syntax, repository ownership, indexing, forks, copies and generated files manually. The query misses libraries. Never extrapolate a qualified count from it.

Track genuine independent projects with a public URL, pinned commit, license, representative paths and use case. Confirm the current registry has no conflicting extension at submission time. Supply disambiguation tests if necessary. Keep unresolved claims out of a submission.

## When eligible

1. Publish the reviewed grammar under its own stable GitHub URL and verify its license. Check out a fresh upstream Linguist tree in an isolated development environment.
2. Insert the languages.yml fragment alphabetically. Run script/add-grammar with the actual grammar repository URL. The CLI-generated sample pack includes candidate sources from protocols/pyth.root and verified/swap.root. Check their license, authorship and exact source permalinks. Prefer representative deployed or independently maintained projects over tutorial samples.
3. Put selected samples in samples/Rootbit, run script/update-ids, run the upstream test suite and inspect language detection and highlighting on unrelated files as well as Rootbit.
4. Complete the upstream PR template with usage evidence, licensing, source URLs and test results. Release timing and recognition are controlled by Linguist and GitHub.
