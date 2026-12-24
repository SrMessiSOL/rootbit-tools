# Rootbit Language

Install the local VSIX using Extensions → Install from VSIX. Install the CLI separately and set the machine setting rootbit.compiler to its absolute path. Only open trusted projects. The extension starts the local Rootbit language server and checks .root files as you type, never sends source to a server and runs no shell. Diagnostics from static expansion and imported declarations may point to a lowered line. Library fragments need a complete program to compile.

Version 3.0 adds Go to Definition (F12) and Outline for current-document declarations, input names and explicit account fields. The server also completes the four `solana.` forms. Navigation uses the current buffer and does not resolve external modules or shadowed local names. Use a trusted workspace and the matching Rootbit executable.

DX 1.0 includes declaration hover, bracket matching and rbcounter, rbguard and rbpost snippets.

## Project support in the local 3.9.0 preview

Use the matching 4.1.0.dev5 CLI. In a trusted workspace, keep src/main.root, Rootbit.lock and the relevant vendor/<sha256>.root documents open. Pin the tabs so preview mode does not close them. The language server uses the open versions, checks the lock and declaration library digest, then compiles the expanded project in memory. Without an open lock, only bundled registry pins are available.

Type an imported namespace followed by `::` to see declaration details. Hover, F12 and Find All References follow imports across open entry points. Editing or closing a dependency refreshes affected diagnostics. The server does not index unopened projects. Aliases and simple declarations are supported. Local shadowing, generated declarations and transformed code may still give incomplete results.

## 3.9.1 project index

Open a trusted local folder containing Rootbit.json in VS Code. The extension reads Rootbit.lock, recursively indexes src and includes pinned vendor files. The server checks declaration digests. Each workspace root gets separate names. Unsaved buffers take priority and closing them restores the disk snapshot. File watchers refresh the index. Remote workspaces retain open-document support.

The index skips links, files larger than 64 KiB and unrelated vendor files. Keep each project within 512 indexed files including the lock and 12 levels of source directories. Opening individual files without a project folder keeps the earlier open-document behavior.
