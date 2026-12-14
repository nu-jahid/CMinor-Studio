# CMinor Studio — M4/M5 learning update (0.5)

AI-assisted scaffold for review and adaptation, not an independently authored submission. Course SRS EXT-009 requires disclosure and ownership of the compulsory compiler logic. Read each module, trace the demo yourself, and check the applicable course policy before submission.

## M4 independent IR

`compiler/ir.py` defines ProgramIR, FunctionIR, Block and Instruction. Each function has a symbol ID, parameter slots, local slots, and labeled basic blocks. Each block ends in jump, branch or return. This is storage-based three-address code, distinct from LLVM. `vN` slots refer to resolved symbol IDs; `hN` slots merge short-circuit outcomes; `tN` values capture expression results. `call` targets the resolved function ID. `compiler/ir_builder.py` uses the semantically annotated AST. Each `read` captures a value before later operands can change the storage. The loop stack keeps break and continue targets for the innermost loop. For-loop continue targets the update block; while-loop continue targets the condition. Logical expressions branch around the RHS when the LHS decides the result. Unreachable source after a terminator is represented with explicit unreachable blocks; no optimization is claimed.

## M5 LLVM lowering

`compiler/llvm_backend.py` consumes only the student IR. Slots become entry-block `alloca i32` instructions, reads/writes become loads/stores, arithmetic becomes i32 operations, signed division/remainder use `sdiv`/`srem`, signed comparisons use `icmp` and `zext`. Conditions compare to zero then branch on i1. Internal functions have deterministic mangled names to avoid conflicts with the Linux startup symbols. Only main needs an exported source name. `cminorcc` uses structured arguments for `llc` and temporary output in the destination directory; it replaces existing assembly only on successful completion. The command never gives C Minor source to GCC. `gcc` is used separately on generated `.s` and `.o` files only.

## Commands

```sh
./cminorcc --dump-ir examples/demo.cm
./cminorcc --emit-backend-ir examples/demo.cm
./cminorcc examples/demo.cm -o demo.s
gcc -c demo.s -o demo.o
gcc -no-pie demo.o -o demo
./demo
echo $?
./cminorcc --capabilities
bash scripts/verify_m45.sh
```

Demo computes 1²+2²+3²=14, returns 0 on success, 1 otherwise. The script records a complete source-to-executable trace, a negative diagnostic, versions and tests. The `NativeTests` method runs 22 distinct positive execution cases, including the nonzero exit case, through actual llc and GCC. The other test methods verify structure and diagnostics. The exact installed backend version is reported by the capabilities command. Ubuntu dependencies include `python3 llvm gcc binutils make git unzip build-essential libc6-dev`.

## Review tasks for the student

1. Trace `total = total + square(i)` from AST to student IR to LLVM IR. Explain how loads preserve left-to-right sequencing.
2. Draw the CFG for demo from its branch and jump instructions. Explain why a `for` continue uses the update block.
3. Modify the short-circuit sample to make its right operand execute and predict the result before compiling.
4. Explain why a separate IR is required and identify the code that converts it to backend IL.
5. Explain how a failed backend invocation preserves an existing assembly file.

## Verification status

Local assistant environment: Python 3.13.5; 30 test methods passed, 1 native method skipped because llc was not installed. All 22 generated LLVM modules passed an inspection-only LLVM 20.1.8 parser/verifier (via locally installed llvmlite, NOT used by the compiler or required for student installation). This does not prove native execution. Run the verification script on the student's installed LLVM 21.1.8 and record actual outcomes. Full SRS acceptance, 100 malformed cases, resource boundaries, complete requirement traceability, documentation, student review, and GUI remain pending. No optimizer or alternative backend is claimed.
