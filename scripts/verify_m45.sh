#!/usr/bin/env bash
# Run from any directory; record real local results. Stops on first failure.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
command -v llc >/dev/null
command -v gcc >/dev/null
mkdir -p evidence/m45
{
    date -Is
    uname -srm
    python3 --version
    llc --version
    gcc --version
    as --version
    make --version
    git --version
} > evidence/m45/environment.txt
./cminorcc --capabilities > evidence/m45/capabilities.json
./cminorcc --version
./cminorcc --dump-tokens examples/demo.cm > evidence/m45/tokens.txt
./cminorcc --dump-ast examples/demo.cm > evidence/m45/ast.txt
./cminorcc --dump-symbols examples/demo.cm > evidence/m45/symbols.json
./cminorcc --dump-ir examples/demo.cm > evidence/m45/demo.ir
./cminorcc --emit-backend-ir examples/demo.cm -o evidence/m45/demo.ll
./cminorcc examples/demo.cm -o evidence/m45/demo.s
gcc -c evidence/m45/demo.s -o evidence/m45/demo.o
gcc -no-pie evidence/m45/demo.o -o evidence/m45/demo
if ./evidence/m45/demo; then
    echo 'Demo executable exit status: 0' | tee evidence/m45/exit_status.txt
else
    status=$?
    echo "Demo executable exit status: $status (expected 0)" | tee evidence/m45/exit_status.txt
    exit 1
fi
if ./cminorcc --check examples/semantic_error.cm > evidence/m45/negative.txt 2>&1; then
    echo 'ERROR: invalid program accepted'; exit 1
else
    status=$?
    test "$status" -eq 1
    grep -q 'NAME_ERROR' evidence/m45/negative.txt
fi
python3 -m unittest discover -s tests -v 2>&1 | tee evidence/m45/test_results.txt
printf '\nM4/M5 verification finished. See evidence/m45/.\n'
