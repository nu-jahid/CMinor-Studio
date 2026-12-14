# CMinor Studio
C Minor SRS v1.0 compiler and interactive local workbench — release candidate 0.6.

## Quick start (Ubuntu / WSL2)
```sh
sudo apt update
sudo apt install -y python3 llvm gcc binutils build-essential libc6-dev make git unzip
chmod +x cminorcc
make check
./cminorcc --capabilities
./cminorcc examples/demo.cm -o demo.s
gcc -c demo.s -o demo.o
gcc -no-pie demo.o -o demo
./demo; echo $?
python3 studio.py
```
Open http://localhost:8765. Run only trusted programs locally. The expected demo program status is 0. The CLI is the compulsory baseline; Studio is an optional visualization layer.

## Reproduce evidence
```sh
make verify
```
Or run `bash scripts/verify_m45.sh`, `bash scripts/verify_m6.sh`, and `python3 scripts/release_audit.py` separately. Results are written under `evidence/` and must be reviewed; no fixed PASS dashboard is used. Python standard library only, LLVM llc and GNU assembler/linker installed separately. Tested by the student with Python 3.14.4 / LLVM 21.1.8 / GCC 15.2.0, Linux x86-64. Record exact versions from the local run.

## Documentation
- `docs/User_Guide.md`: language, commands, limits, usage.
- `docs/Developer_Report.md`: implementation design and evidence.
- `docs/traceability.csv`: requirement-by-requirement coverage and inspection.
- `docs/Assistance_and_Review.md`: academic-integrity disclosure and personal review.
- Earlier milestone notes and `docs/Studio_setup.md`: learning material.

This is an AI-assisted learning scaffold/release candidate, not a claim of independent student authorship or formal full acceptance. Review the course's student-implementation rule and complete personal work and inspections before submission.
