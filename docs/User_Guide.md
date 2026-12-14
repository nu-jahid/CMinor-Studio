# CMinor Studio — User Guide
Release candidate 0.6 • C Minor SRS v1.0

## 1. Purpose and environment
CMinor Studio is a local workbench for compiling and inspecting the course-defined C Minor language, not a full C23 compiler. The baseline command is `cminorcc`; the browser is an optional interface over the same compiler modules. Reference execution target: Linux x86-64, System V AMD64 ABI, ELF.

On Ubuntu (including WSL2), install public dependencies once:

```sh
sudo apt update
sudo apt install -y python3 llvm gcc binutils build-essential libc6-dev make git unzip
chmod +x cminorcc
```

The student-reported environment used Python 3.14.4, Ubuntu LLVM 21.1.8, GCC 15.2.0, GNU Binutils 2.46, Make 4.4.1 and Git 2.53.0. LLVM 21.1.8 differs from the SRS reference release; the supplied local evidence demonstrates compatibility for the tested cases. See `evidence/m45/environment.txt` and `evidence/m45/test_results.txt`. Python standard-library imports only; no pip/npm packages. After installation all core operations work offline.

## 2. Language profile
One self-contained `.cm` or `.c` file; functions only at file scope. Every declared function has one compatible definition, and exactly one `int main(void)` definition is required. Calls must follow a visible declaration; recursion and mutual recursion are supported. Parameters are zero to six named `int` values in definitions; prototype parameter names may be omitted. An empty declaration/definition parameter list is `(void)`; an empty call uses `f()`.

Locals: one `int` per declaration, optionally initialized, with block and for-initializer scope. Parameters and the function outer block share a scope. Nested shadowing is permitted. Supported statements: block, expression, empty, if/else, while, for, break, continue, return. `for` clauses may be absent; continue targets update in a for and condition in a while. Every int function must end in a top-level `return expression;`. Void functions may use `return;` or fall through.

Expressions: decimal literals 0 through 2147483647, identifiers, direct calls, parentheses, unary `+ - !`, arithmetic `* / % + -`, comparisons `< <= > >= == !=`, logical `&& ||`, assignment `=`. Precedence from highest to lowest: primary; unary; multiplicative; additive; relational; equality; logical AND; logical OR; assignment. Binary operators associate left-to-right; assignment associates right-to-left. Evaluation is left-to-right, with right-hand-side evaluation before assignment storage. Logical operations short-circuit and comparisons/logical results are 0 or 1. Signed division truncates toward zero. Avoid undefined behavior (overflow, divide by zero, INT_MIN/-1, uninitialized reads).

ASCII identifiers, ASCII whitespace, LF/CRLF, line and block comments are accepted. Arrays, pointers, globals, extra types, strings, character literals, nondecimal/suffixed/floating literals, increment/decrement, compound assignment, bitwise operators, shifts, casts, ternary, comma operator, switch, do-while, goto, external libraries, preprocessing and line splicing are excluded. No predefined print function. Runtime result is the process exit status (Linux reports the low 8 bits of a normal integer return); test programs ordinarily return 0 for pass.

## 3. Commands
From the project directory:

```sh
./cminorcc --help
./cminorcc --version
./cminorcc --capabilities
./cminorcc --dump-tokens examples/demo.cm
./cminorcc --dump-ast examples/demo.cm
./cminorcc --check examples/demo.cm
./cminorcc --dump-symbols examples/demo.cm
./cminorcc --dump-ir examples/demo.cm
./cminorcc --emit-backend-ir examples/demo.cm -o demo.ll
./cminorcc --backend=llvm examples/demo.cm -o demo.s
# Or omit -o to write examples/demo.s
# GCC only sees generated assembly/object, never original C Minor source.
gcc -c demo.s -o demo.o
gcc -no-pie demo.o -o demo
./demo
echo $?
```

Stage dumps print to stdout and do not create assembly. `--check` ends after semantic checks. `--emit-backend-ir` writes to stdout unless `-o` is supplied. Actions are mutually exclusive; only LLVM is selectable. Exit statuses: compiler 0 = requested action succeeded, 1 = source/file/backend/limit failure, 2 = command misuse. Program exit status is distinct from compiler exit status. Errors go to stderr; source diagnostics identify code, path, line and column. Existing output assembly is preserved if compilation fails.

## 4. Studio
Run `python3 studio.py`; open `http://localhost:8765` in a browser. Keep the server terminal open; Ctrl+C stops it. Use `--port 8766` if necessary. Analyze generates stage artifacts through LLVM IR. Compile also assembles and links in temporary storage. Run additionally executes. Inspect tokens, AST, symbols, student IR, LLVM and assembly. Visual Lab shows an expandable AST and CFG per function; scroll to see the full graph. Export saves the active text/JSON output. For durable `.o`/executables use the CLI commands above. Testing Lab reads actual evidence files; use its refresh button after verification. The local browser tool is not a hardened sandbox: run only trusted examples and never expose the server to the network.

## 5. Limits and verification
Six parameters are enforced. The M6 runner contains boundary cases for 32 KiB/4000 tokens (actual case 37,710 bytes/4,217 tokens), at least 16 block/expression nesting levels, 32 functions, 64 locals, and a line above 2048 characters. These are tested minima, not a guarantee of arbitrary larger inputs. CLI has no additional fixed byte/token/function/local cap; Python recursion and available memory impose limits and are handled as LIMIT_ERROR where possible. Studio has a separate 128 KiB input cap and execution timeout of 3 seconds. The CLI backend subprocess has a 30-second timeout; each M6 invocation has a five-second timeout. No optional language extensions, additional backend or student optimizer are claimed.

```sh
bash scripts/verify_m45.sh
bash scripts/verify_m6.sh
python3 scripts/release_audit.py
```

Read `evidence/m45/`, `evidence/m6/` and `evidence/release/`. Consult `docs/traceability.csv` for requirement coverage, expected results, evidence and remaining inspection. The supplied scaffolding and reports are AI-assisted; review and document personal contributions before submission.
