# CMinor Studio — M2 parser update

AI-assisted learning scaffold. Review, adapt and explain all student-owned code; disclose assistance per EXT-009. Not a complete compiler or an acceptance claim.

## Changes
- `compiler/ast_nodes.py`: generic AST nodes with start/end token locations (exclusive end columns), readable tree dump and dictionary conversion for future visualization.
- `compiler/parser.py`: recursive descent following Appendix A. Each precedence level consumes operators left-to-right; assignment recurses on its right operand. Statements and declarations are distinct. A recursive `if` parser binds `else` to the nearest unmatched `if`. Prototypes allow unnamed parameters; definitions do not. A call with no arguments uses `f()`; a zero-parameter declaration uses `f(void)`.
- `cminorcc`: adds `--dump-ast`, retains `--dump-tokens`; mutually exclusive actions. Error statuses: 1 for source or I/O errors, 2 for argument misuse.
- `tests/test_parser.py`: grammar, AST, precedence, associativity, spans, nesting, and malformed syntax checks.

## Verify
From project root:
```
chmod +x cminorcc
python3 -m unittest discover -s tests -v
./cminorcc --dump-ast examples/demo.cm
```
Expect 12 unittest methods (including subtests) and OK. The demo AST should contain square, main, a For node and a Call node.

## What is deliberately deferred
Semantic checks (main signature, 0–6 parameters, declared names, scopes, valid assignment target, return rules and loop placement), student IR, LLVM lowering, complete CLI, GUI, full resource/robustness testing and traceability. An AST dump can succeed for a semantically invalid program. Parser stops on first syntax error. Extremely deep trees may hit Python recursion limits; broader boundary testing remains pending. The update was tested against the supplied starter in the assistant's Linux environment, not the student's Python 3.14/LLVM 21 environment.

## Viva walkthrough
1. Lexer outputs tokens with positions.
2. Parser consumes tokens using Appendix A productions.
3. `binary` handles precedence; `expression` handles right-associative assignment.
4. AST records structure and locations; no native backend is invoked by `--dump-ast`.
5. Semantic analysis will resolve names and reject invalid meaning before IR generation.
