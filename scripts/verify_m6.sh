#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
mkdir -p evidence/m6
python3 scripts/verify_m6.py 2>&1 | tee evidence/m6/results.txt
