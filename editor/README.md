# Rootbit Language

Install the local VSIX using Extensions → Install from VSIX. Install the CLI separately and set the machine setting rootbit.compiler to its absolute path. Only open trusted projects. The extension starts the local Rootbit language server and checks .root files as you type, never sends source to a server and runs no shell. Diagnostics from static expansion and imported declarations may point to a lowered line. Library fragments need a complete program to compile.

Version 3.0 adds Go to Definition (F12) and Outline for current-document declarations, input names and explicit account fields. The server also completes the four `solana.` forms. Navigation uses the current buffer and does not resolve external modules or shadowed local names. Use a trusted workspace and the matching Rootbit executable.

DX 1.0 includes declaration hover, bracket matching and rbcounter, rbguard and rbpost snippets.
