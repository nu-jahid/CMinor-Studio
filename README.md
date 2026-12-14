<div align="center">

# ◈ CMinor Studio

### Interactive Compiler & Code Analysis Workbench

**Write · Analyze · Compile · Execute**

`Python` · `LLVM` · `Linux x86-64` · `C Minor SRS v1.0` · `v0.6.0 release candidate`

[Quick start](#quick-start) · [Architecture](#architecture) · [Visual lab](#visual-lab) · [Verification](#verification) · [Documentation](#documentation)

</div>

![CMinor Studio workspace showing the nine successful compiler stages and token inspector](docs/screenshots/workspace.png)

CMinor Studio is a local compiler construction workbench for the course-defined C Minor language. It exposes the complete journey from source code to native execution through a command-line compiler and an interactive browser interface. Both use the same compiler modules; the Studio is an optional visualization layer, not a replacement for the required CLI.

## Highlights

| Compiler engine | Interactive Studio |
| --- | --- |
| Handwritten lexer and recursive-descent parser | Syntax highlighting and source line numbers |
| AST with source spans and scoped symbol tables | Token, AST, symbol and IR inspectors |
| Semantic analysis with categorized diagnostics | Expandable AST and connected node view |
| Independent three-address intermediate representation | Function-level control flow graph with zoom and fit |
| Student IR to textual LLVM IR lowering | Source/IR comparison and output export |
| Native assembly, object and executable workflow | Stage timing and recorded testing dashboard |

## Architecture

```mermaid
flowchart TD
    A["C Minor source (.cm / .c)"] --> B["Handwritten lexer"]
    B --> C["Recursive-descent parser / AST"]
    C --> D["Semantic analysis / symbols"]
    D --> E["Independent student IR / TAC"]
    E --> F["LLVM IR lowering (.ll)"]
    F --> G["LLVM llc → assembly (.s)"]
    G --> H["GNU assembler via GCC → object (.o)"]
    H --> I["GCC linker driver → executable"]
    classDef owned fill:#18334c,color:#e8f6ff,stroke:#42c7dc;
    classDef tools fill:#352b52,color:#f4ecff,stroke:#a78bfa;
    class B,C,D,E,F owned;
    class G,H,I tools;
```

The first five compiler stages are implemented in the project modules. LLVM handles native code generation. GCC receives only generated assembly or object files, never the original C Minor source. There is no preprocessing, existing C frontend or custom runtime in the compulsory pipeline.

## Quick start

Use Ubuntu on Linux x86-64 or WSL2. Install public dependencies once; the local compiler and tests can then operate offline.

```bash
sudo apt update
sudo apt install -y python3 llvm gcc binutils build-essential libc6-dev make git
```

Clone the repository using an authenticated GitHub account with access if it is private:

```bash
git clone https://github.com/nu-jahid/CMinor-Studio.git
cd CMinor-Studio
chmod +x cminorcc
make check
./cminorcc --capabilities
```

### Start the visual workbench

```bash
python3 studio.py
```

Open `http://localhost:8765` in your browser. If the port is occupied, run `python3 studio.py --port 8766` and open `http://localhost:8766`. Keep the terminal open; press Ctrl+C to stop the server. Run only trusted source programs on your local machine; the Studio is not a public execution sandbox.

### Compile and execute from the terminal

```bash
./cminorcc examples/demo.cm -o demo.s && \
  gcc -c demo.s -o demo.o && \
  gcc -no-pie demo.o -o demo && \
  ./demo
echo "Exit status: $?"
```

Expected status for this example: **0**. It calculates the sum of the squares of 1, 2 and 3 and checks that the result is 14.

| CLI command (use `./cminorcc`) | Purpose |
| --- | --- |
| `--dump-tokens examples/demo.cm` | Lexical tokens and locations |
| `--dump-ast examples/demo.cm` | Inspectable syntax tree |
| `--check examples/demo.cm` | Validate through semantic analysis |
| `--dump-symbols examples/demo.cm` | Scopes, declarations and name resolution |
| `--dump-ir examples/demo.cm` | Independent student IR |
| `--emit-backend-ir examples/demo.cm -o demo.ll` | LLVM IR output |
| `--backend=llvm examples/demo.cm -o demo.s` | Native assembly output |
| `--capabilities`, `--help`, `--version` | Supported profile, usage and version |

## Visual lab

Explore the AST and control flow graph derived from the actual compiler output. Select a function, inspect its branches, and use fit, zoom or fullscreen for a detailed view.

![Actual Visual Lab with AST and main function CFG](docs/screenshots/visual-lab.png)

## Diagnostics

Invalid source is rejected at the relevant stage. The interface retains available earlier-stage artifacts and identifies the offending source location. Later stages do not falsely report success.

![Intentional undeclared identifier rejected at semantic analysis](docs/screenshots/diagnostics.png)

## Verification

These are observed local results from the v0.6 release candidate, not a guarantee for every possible program or a claim of formal SRS acceptance.

| Test group | Local result |
| --- | ---: |
| Positive native execution | 31 / 31 |
| Negative source cases | 40 / 40 |
| Robustness cases | 100 / 100 |
| **Acceptance and robustness total** | **171 / 171** |
| Regression test methods (overlap with acceptance cases) | 31 / 31 |
| Supplemental release audit | 14 / 14 |

The large-input test contained 37,710 bytes and 4,217 tokens. Other executed checks include recursion, six arguments, short-circuit evaluation, variable shadowing, nested loops, 64 locals, 32 functions, deterministic outputs and preservation of existing assembly on failure.

![Recorded local test results in the Testing Lab](docs/screenshots/testing-lab.png)

Reproduce the complete suite as a regular (non-root) Linux user:

```bash
make verify
```

Local evidence: [acceptance results](evidence/m6/results.txt), [case ledger](evidence/m6/cases.csv), [regression results](evidence/m45/test_results.txt), [release audit](evidence/release/audit.csv). Observed local environment: Python 3.14.4, LLVM 21.1.8, GCC 15.2.0, Linux x86-64. Alternative versions require successful compatibility verification. The [GitHub Actions workflow](.github/workflows/verify.yml) runs the same suite in a fresh Ubuntu environment on pushes to `main` and pull requests targeting `main`; see the repository's **Actions** tab for its actual run status. CI may use different tool versions and does not replace local offline verification or human inspection.

## Language scope

Signed 32-bit `int`, `void` functions, up to six integer parameters, local declarations, nested scopes, expressions, assignment, `if/else`, `while`, `for`, `break`, `continue`, return, function prototypes, direct calls and recursion. Logical operators short-circuit and operands/arguments evaluate left to right under this course profile. Zero-parameter declarations and definitions use `(void)`; calls use `()`. Exactly one `int main(void)` definition is required. Every int function ends with a top-level return expression.

The baseline excludes arrays, pointers, globals, additional scalar types, strings, preprocessing, external calls, `++`/`--` and other unsupported C23 constructs. See the user guide for the detailed grammar and limits. Student optimization is not claimed.

## Repository structure

```text
compiler/   Lexer, parser, AST, semantic analyzer, IR and LLVM lowering
studio/     HTML, CSS and JavaScript interface
examples/   Representative valid and invalid C Minor programs
tests/      Regression and native execution tests
scripts/    Acceptance verification and release audit
evidence/   Recorded stage dumps, native artifacts and test results
docs/       User guide, developer report, traceability and screenshots
cminorcc    Required executable compiler command
studio.py   Local HTTP server
Makefile    Build and verification entry points
```

## Documentation

- [User guide](docs/User_Guide.md) — usage, language profile and limitations.
- [Developer report](docs/Developer_Report.md) — architecture and implementation details.
- [Traceability matrix](docs/traceability.csv) — requirement evidence and outstanding inspections.
- [Assistance and review](docs/Assistance_and_Review.md) — academic-integrity disclosure and student review.
- [Studio setup](docs/Studio_setup.md) and [visual features](docs/Visual_Polish.md).

## Academic integrity and release status

This is an AI-assisted learning scaffold and release candidate. The recorded tests demonstrate the observed behavior of the implemented system; they do not establish independent student authorship or completion of all compulsory SRS requirements. The student team must personally implement/review compulsory logic as required by the course, complete the requirement inspections, disclose assistance and demonstrate ownership during assessment. No formal full-acceptance or licensing claim is made here.
