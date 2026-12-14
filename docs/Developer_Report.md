# CMinor Studio — Developer Report
Release candidate 0.6 | C Minor compiler construction project

## Abstract
CMinor Studio implements a staged compiler for the course-defined C Minor subset, targeting Linux x86-64 with LLVM llc. A local browser workbench exposes the intermediate artifacts and diagnostic information from the same Python compiler engine used by the compulsory command-line interface. Its distinguishing additions are the expandable AST, control-flow graph and evidence viewer. No extra language feature or student optimization is claimed.

## 1. Architecture and design rationale
The architecture separates language recognition, meaning, intermediate instructions and backend representation. Python minimizes dependency overhead; recursive descent makes grammar and precedence explicit. A three-address representation decouples language semantics from LLVM. LLVM handles instruction selection, allocation and ABI mechanics; GCC is used only on generated `.s` and `.o` files.

```
.cm / .c -> Lexer -> Parser / AST -> SemanticAnalyzer / Symbols
         -> IRBuilder / independent TAC -> LLVMLowering / .ll
         -> llc / .s -> GCC assembler / .o -> GCC linker / executable
```

## 2. Implementation modules
| File | Responsibility and code pointers |
|---|---|
| `compiler/lexer.py` | `Lexer.scan`, `advance`, `fail`: regex matching, longest operators, comments, source locations, rejection of unsupported syntax; `Token` records kind/text/path/line/column. |
| `compiler/parser.py` | `Parser.external`, `block`, `statement`, `expression`, `binary`, `unary`, `primary`: grammar implementation, nearest-if else, precedence and associativity. |
| `compiler/ast_nodes.py` | `Node`, `to_dict`, `dump_ast`: structured fields, source spans and deterministic display. |
| `compiler/semantics.py` | `SemanticAnalyzer.analyze`, `external`, `push_scope`, `resolve`, `expression`, `statement`: ordered signatures, symbol IDs, scope, expression categories, loop and return checks. |
| `compiler/ir.py`, `compiler/ir_builder.py` | Independent function/block/instruction model; AST traversal, unique slots, temporaries, labels, branching and returns. |
| `compiler/llvm_backend.py` | `LLVMLowering.lower`: translate independent IR to LLVM text, storage operations, signed i32 operations, comparisons and branch tests. |
| `cminorcc` | CLI argument parsing, staged dispatch, subprocess calls, atomic output and diagnostics. |
| `studio.py`, `studio/` | Loopback HTTP interface, same compiler stages, actual timings, frontend visualizations and evidence. |

## 3. Lexical and syntax processing
The scanner distinguishes keywords, identifiers, integer literals, punctuation and operators. Comments preserve token boundaries. LF/CRLF are handled; directives, splicing and unsupported C23 features are rejected. The parser builds a tree rather than emitting code directly. Assignment is recursive on the right; binary precedence levels are implemented in increasing binding strength. Parenthesized expressions are distinct Group nodes. Fail-fast syntax errors stop the requested operation; independent recovery is not implemented.

## 4. Semantic model
File scope tracks function signatures and definitions in source order. Parameters and top-level locals share a function scope; blocks and for initializers introduce nested scopes. Unique IDs distinguish shadowed variables. Resolutions link uses to declarations. Expression categories are int or void with an lvalue flag. The analyzer validates assignment, argument counts, return forms, loop context and the mandatory final top-level return. It does not prove termination or definite initialization, which is outside the required baseline.

## 5. Student IR and lowering
The IR contains functions, variable/parameter slots, ordered basic blocks and instructions, including `constant`, `read`, `write`, arithmetic/comparisons, `call`, `branch`, `jump`, `return`. The IR is separate from the AST and LLVM text. A read creates a temporary before later operand effects; call arguments are evaluated in source order. Short-circuit logical expressions are lowered to explicit branches with normalized values; loop context identifies break and continue destinations. LLVM lowering uses allocas/loads/stores for slots, signed i32 operations and i1 tests, and zero-extension for integer-valued comparisons. Only `main` is exported; other functions use internal mangled names to prevent collisions with system symbols. No custom runtime is required.

## 6. Demonstration trace
`examples/demo.cm` defines `square(int n)`, loops from 1 through 3, adds each square and verifies that the result is 14. The `square` IR reads its parameter twice, multiplies and returns. Main's blocks include entry, loop condition/body/update/end and conditional return paths. The supplied user terminal run returned 0 and produced assembly, object and executable files. The source-to-executable trace can be regenerated with `bash scripts/verify_m45.sh` and is saved in `evidence/m45/`.

The invalid `examples/semantic_error.cm` references `missing` without a declaration. Lexing and parsing succeed; semantic analysis rejects the source at line 3 column 16, with NAME_ERROR and exit 1. The browser screenshot showed the semantic stage red with later stages pending.

## 7. Backend and error strategy
The driver invokes `llc -O0 -mtriple=x86_64-pc-linux-gnu -filetype=asm` using a structured argument list. It checks for successful nonempty assembly and atomically replaces the destination using same-directory temporary files. GCC assembles and links separately. Source errors occur before emission. A failed backend preserves any prior `.s`. The CLI distinguishes source failure (1), command misuse (2) and success (0). Resource errors are caught where possible. Parser recovery is fail-fast, a deliberate simplification to avoid cascades; no independent multi-error recovery claim.

## 8. Studio design
HTML/CSS/JavaScript and Python standard-library HTTP server avoid additional build frameworks. The editor, token/symbol tables and artifact inspector expose real outputs. The AST is a collapsible hierarchy. The SVG CFG is derived from basic-block terminators, not a static drawing. Colors distinguish true/false/jump edges. Per-stage times come from actual execution and vary. The browser Testing Lab reads generated evidence. The server binds to loopback and uses subprocess time/resource restrictions; it is not a security sandbox.

## 9. Verification and limitations
The student-reported M4/M5 run passed 31 unittest methods, including 22 native cases. The reported M6 run passed 31 positive, 40 negative and 100 distinct malformed cases (171/171). These suites overlap; do not add their totals as distinct tests. One positive execution deliberately returns 30 to verify exit-status comparison. The 100 robustness cases have known rejection categories and five-second compiler deadlines; they are controlled malformed variants, not exhaustive fuzzing. The boundary case had 37,710 bytes and 4,217 tokens. The screenshots demonstrate successful nine-stage GUI execution, AST/CFG display and semantic-error highlighting. Not all browser interactions were independently exercised. `traceability.csv` records evidence and inspection items; these results are not a proof of complete conformance for all possible inputs. Run `release_audit.py` for extra CLI and reproducibility checks. No optimization credit is claimed. The project remains a release candidate until the student reviews all compulsory rows and confirms ownership and course requirements.

## 10. Dependencies and reproducibility
See User_Guide.md, README.md, `evidence/m45/environment.txt`, scripts and tests. Approved public sources: Python (python.org), LLVM (llvm.org), GCC (gcc.gnu.org), GNU Binutils (sourceware.org/binutils), GNU Make (gnu.org/software/make), Git (git-scm.com), Ubuntu (ubuntu.com). These tools are external installations, not redistributed in the package. No external Python/JavaScript libraries, generated parser or third-party frontend are included. See `Assistance_and_Review.md` for disclosure and student walkthrough requirements.
