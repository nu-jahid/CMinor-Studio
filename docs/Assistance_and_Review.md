# Assistance disclosure and student review record

The supplied CMinor Studio code, tests, interface and documentation were developed with substantial ChatGPT assistance. The student installed and configured the WSL/Ubuntu toolchain, ran native verification and acceptance tests, and supplied observed terminal results and screenshots. No claim of independent student authorship of the generated implementation is made. The course SRS requires students to personally implement the compulsory logic and disclose assistance according to institutional policy. Obtain instructor guidance on whether/how the scaffold may be used; independently review, implement/adapt and explain each component as required. Passing tests alone does not satisfy ownership.

Complete this record in your own words (do not sign off on unfinished work):

| Component | Student implementation/adaptation and explanation | Review status |
|---|---|---|
| Lexer | | Pending |
| Parser / AST | | Pending |
| Semantic analysis / symbols | | Pending |
| Student IR | | Pending |
| LLVM lowering | | Pending |
| CLI / diagnostics | | Pending |
| Testing / documentation | | Pending |
| Studio visualizations | | Pending |

## Walkthrough tasks
1. Explain token boundaries and why `int/**/x` works. Add a lexical rejection regression yourself.
2. Trace `1+2*3` through the recursive-descent precedence levels. Add a parser test.
3. Explain two variables with the same name in separate scopes and show distinct IDs. Add a semantic test.
4. Trace `x+(x=2)` and a short-circuit branch through TAC; explain why a read must happen before a write.
5. Trace `for` continue and break destinations. Show their CFG edges and LLVM branches.
6. Explain how storage, signed division, comparison normalization and function calls are lowered to LLVM.
7. Show safe subprocess arguments and output preservation. Add a regression for a defect found during your own review.
8. Record your own modifications, results and any further external materials. Consult the course policy before submitting.
