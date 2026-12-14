# M3 — Semantic analysis and symbol tables

AI-assisted learning scaffold, not an independently authored submission. Read, adapt, and explain the logic; disclose assistance under EXT-009 and your course policy. Only the front end is implemented at this milestone.

## How it works
- `SemanticAnalyzer.analyze` processes external declarations in source order; a function is entered into the file scope before its own body, enabling recursion but preventing unprototyped forward calls.
- `push_scope` and `pop_scope` maintain a stack of lexical scope IDs. Function parameters and the outer function block share a scope; nested blocks and for loops get their own IDs.
- `new_symbol` assigns stable numeric identities and rejects duplicates in the current scope. `resolve` searches innermost to outermost and records source-to-declaration relationships. Prototype parameter names are local to their prototype.
- `expression` annotates AST expressions with `result_type` (`int`/`void`), `lvalue` (boolean), and a resolved `symbol_id` for identifiers/calls. Parentheses preserve lvalue identity. A declaration is visible in its own initializer; reading an uninitialized object is undefined at runtime, and definite initialization is not required by this SRS.
- `statement` checks condition types, loop context, local declarations and return forms. `external` checks compatible signatures, duplicate definitions, parameter count, main signature, and the required final top-level return. Unresolved prototypes are rejected at the end.
- `--check` succeeds silently (status 0), and emits a categorized location-aware diagnostic on stderr with status 1 for invalid source. `--dump-symbols` outputs deterministic JSON with scopes, symbols and resolutions. `--dump-ast` remains syntax-only. No backend is invoked in this release.

## Review exercises (student ownership)
1. Trace `total` and `i` in examples/demo.cm through scope creation and resolution. Explain why i is not visible after the for loop.
2. Add a nested block that shadows `total`. Predict the two different symbol IDs before running the compiler.
3. Move `square` below `main` without a prototype, then add a prototype. Explain the different outcomes.
4. Add your own negative test for a void result in an arithmetic expression and a positive test for mutually recursive functions.
5. Review the code and SRS rules, make your own changes and add regression tests. Record who authored/reviewed each change.

## Verification commands
```
./cminorcc --check examples/demo.cm
./cminorcc --dump-symbols examples/demo.cm
./cminorcc --check examples/semantic_error.cm
python3 -m unittest discover -s tests -v
```
The invalid example should report NAME_ERROR and return 1. Initial automated tests: 23 test methods (many contain subtests), observed passing under Python 3.13.5 in the assistant environment. Local Python 3.14.4 verification is required. This is not the complete SRS acceptance suite. Remaining work: IR, lowering, native compilation from source, remaining CLI and quality requirements, comprehensive acceptance/robustness tests, traceability and GUI.
