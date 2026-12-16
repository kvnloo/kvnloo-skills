# Closure-Loop Breaker

After the first incomplete "finish and verify everything" pass, stop re-sending the same prompt:

1. Turn every remaining item into a gate row: exact command, expected evidence, owner, and whether code may change.
2. Separate repair (owns one red gate) from verification (no feature changes).
3. Run cheap deterministic gates first.
4. After two incomplete passes on one lane, the integrator runs the remaining gates directly, splits them, or reports the concrete blocker.
5. Count unresolved gates and unverified changed files, not finished workers.
6. If an approval policy blocks a verifier, do not change product code to satisfy it. Report the boundary.

Within a single run: get the canonical toolchain working before broad edits, finish vertical slices (test, code, integration, focused test, typecheck), reserve the last quarter of the budget for proof, and freeze expansion at the first budget warning.
