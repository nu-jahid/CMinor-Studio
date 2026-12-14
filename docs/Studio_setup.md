# CMinor Studio — Visual Workbench and M6 test runner

Run from the project directory in Ubuntu/WSL:

```bash
python3 studio.py
```

Open http://localhost:8765 in your Windows browser. Stop with Ctrl+C in Ubuntu.
Use `python3 studio.py --port 8766` if port 8765 is occupied.

- Analyze: lexer, AST, semantics, independent student IR and LLVM text without native tools.
- Compile: also generates assembly, object and executable in a temporary directory.
- Run: additionally executes the compiled program, with a 3-second timeout. Nonzero program exit is not itself a compilation error.
- Visual lab: collapsible AST generated from the real parsed AST, SVG CFG derived from actual IR branch/jump targets.
- Testing lab: reads actual local evidence logs; missing files are explicitly marked not recorded.
- Export output: downloads text or JSON for the current inspector tab. Native binaries are temporary; use cminorcc for durable build artifacts.

Full acceptance-case runner:

```bash
bash scripts/verify_m6.sh
```

31 positive execution cases (including an intentional nonzero process-status test), 40 negative cases and 100 distinct malformed inputs; 5-second timeout per compiler invocation. Existing 31 unittest methods and output-preservation checks remain separate. `evidence/m6/results.txt` and `cases.csv` record real outcomes. The optional `--frontend-only` mode does not verify native execution. Full per-requirement traceability and developer/user reports are still separate release tasks.

The browser UI does not change cminorcc or the core compiler. It uses Python standard library, HTML, CSS, JavaScript and SVG; no npm/pip dependencies. No internet is needed after the existing tools are installed. Browser frontend is local only; not a hardened sandbox for hostile code. Do not expose the server publicly. AI-assisted code and tests must be reviewed and disclosed under the course policy.
