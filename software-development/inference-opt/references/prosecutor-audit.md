# Independent audit

The proposer is never the sole judge. Before publishing numbers or opening a performance PR, hand the following to a separate reviewer or a fresh session:

1. Exact base and candidate revisions and the diff.
2. `prereg.json`, `frozen.json` and the pin recorded outside the harness.
3. Raw `parity.jsonl`, `timing.jsonl`, `tests.json`, logs and the run's `decision.tsv`.
4. The draft report and any public wording.

## Checklist

1. Rerun `gate.py verify` independently from the frozen inputs and the external pin. Do not rely on a cached result file.
2. Confirm the code that produced the receipts is the actual candidate (artifact hashes), not an earlier prototype.
3. Inspect every failed, skipped or unsupported cell and the consumer-level result, not only the primary cell.
4. Recompute every ratio, rate and interval from raw receipts.
5. Confirm gates and thresholds were not changed after seeing scores. Later tuning is exploratory.
6. Confirm weight shards were hashed from actual bytes and are unchanged.
7. Confirm parity claims distinguish numeric closeness from byte equality.
8. Confirm sort, dtype, bucket and compile effects are separated and slowdowns are shown.
9. Confirm required tests really ran and existing tests were not weakened.
10. Confirm no private paths, hosts or credentials appear in the diff or report.

## Verdicts

- PASS: everything recomputes and caveats are disclosed.
- PASS WITH CAVEATS: numbers hold but wording or disclosures need correction. This still blocks publication until the corrections are made and the reviewer looks again.
- BLOCK: unverified claims, code that does not match receipts, a violated gate, or broken parity. Fix and re-audit.

Audit approval is separate from the numerical KEEP that `gate.py verify` prints.
