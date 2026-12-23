(comment) @comment
(number) @number
(string) @string
(operator) @operator
(program name: (identifier) @module)
(declaration kind: _ @keyword)
(call (path (identifier) @function.call))
["program" "require" "if" "else" "end" "case" "match" "accept" "for" "done" "return" "prove" "ensures" "invariant"] @keyword
((identifier) @type.builtin (#match? @type.builtin "^(pubkey|u64|u8)$"))
