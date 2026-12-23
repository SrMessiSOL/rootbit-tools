# Rootbit Tree-sitter grammar

The generated C parser uses ABI 14. It recognizes program declarations, declarations, assignments, calls, statement lines, strings, comments and nested groups. Statement interiors use token sequences. The compiler checks expressions, block matching, types, authorization and behavior. A successful parse alone does not establish a valid program.

Use Tree-sitter CLI 0.25.10 from this directory.

```sh
tree-sitter generate --abi 14
tree-sitter test
tree-sitter parse ../rb/templates/counter.root
tree-sitter query queries/highlights.scm ../rb/templates/counter.root
```

Generated headers under src/tree_sitter come from the [MIT-licensed Tree-sitter project](https://github.com/tree-sitter/tree-sitter/tree/v0.25.10).
