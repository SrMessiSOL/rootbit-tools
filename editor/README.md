# Rootbit Language

Edit Rootbit programs for Solana in Visual Studio Code. Open a `.root` file to use syntax highlighting and the `rbcounter`, `rbguard` and `rbpost` snippets.

## Set up the language server

Install the [Rootbit CLI](https://pypi.org/project/rootbit-solana/) separately with Python 3.10 or later. In a terminal, run

    python -m pip install rootbit-solana
    rootbit --version
    rootbit new my-vault

Open the new folder and select `src/main.root`. In a trusted workspace the extension runs `rootbit lsp` as a local child process and sends the current document over standard input. If the executable is outside your PATH, set `rootbit.compiler` to its absolute path in your user settings and reload the window.

## Features and limitations

Use completion, diagnostics, hover, Go to Definition and Outline in the current document. Navigation does not resolve external modules or shadowed names. Compiler diagnostics can point to an expanded line. Use `rootbit check` for the full project.

[Documentation](https://rootbit.org/docs/) · [Source](https://github.com/SrMessiSOL/rootbit-tools/tree/main/editor) · [Report an issue](https://github.com/SrMessiSOL/rootbit/issues)
