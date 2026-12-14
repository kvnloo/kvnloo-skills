# Benchmarking contract (Tier 0)

Research ABAB (hypothesis search, see abab-meta-research) is not timing ABBA. This file covers timing ABBA only.

## Freeze before scoring

`prereg.json` pins: experiment ID, base and candidate revisions, reference and candidate artifact hashes, skill and harness digests, exact commands, every real weight shard with its SHA-256, tokenizer, corpus, disjoint pilot and holdout IDs, device, runtime, sync method, one primary cell, unique dtype x batch x ablation cells, block seeds, warmups, work units, direction, effect, alpha, null tolerance, no-regression floor, peak-memory cap, per-dtype cosine floor and absolute error ceiling, whether exactness is required, and required test IDs.

`gate.py freeze` rehashes the actual shard bytes (not an index or code manifest), writes `frozen.json` exclusively, and prints its SHA-256. Keep that pin outside the harness. Every later stage requires it and rehashes the manifest, prereg and artifacts.

## Parity receipts (`parity.jsonl`)

One row per cell and sample, linked to the pin: input ID, shape, dtype, weights digest, candidate code hash, both output norms, cosine, max absolute error, both output digests, and an exact claim flag. Cosine and error must come from unrounded per-example evidence. Only equal digests and zero error support "bitwise identical"; a displayed 1.000000 with nonzero error can pass tolerances but never an exact claim. Keep raw tensors local for replay.

## Timing receipts (`timing.jsonl`)

A chronological stream of slot receipts. Each has the pin, cell, phase (`aa` or `ab`), block, slot 0 to 3 labelled A, B, B, A, artifact digest, seed, input digest, work units, clock and device IDs, process and cache IDs, process start and end in monotonic nanoseconds, first synchronized consumer cold duration, warmup count, warm synchronized end-to-end duration, and peak bytes. Kernel-only substitutes are not accepted.

Rules: fresh process and cache per slot; start < end and each start at or after the previous end across all cells, phases and blocks; same work and seed within a block; no failed or partial blocks. Run A/A first (every slot executes the reference), then ABBA (only B executes the candidate). Use the preregistered block count for both phases. Do not drop noisy slots or rerun selectively.

## Decision

Per block, ratio = B rate / A rate (higher is better) or A / B latency. Take the median and a distribution-free median interval from sorted block ratios; for 12 blocks, positions 3 and 10 give nominal coverage 96.14 percent at alpha 0.05. The gate derives ranks with `math.comb` and rejects unsupported block and alpha settings.

- A/A interval must sit inside [1/tolerance, tolerance] with tolerance above 1 and below the effect, else INCONCLUSIVE.
- Primary cell, warm consumer timing: interval lower bound strictly above the effect and exact two-sided sign p below alpha against that effect. Ties count against improvement. Upper bound below the effect rejects; anything touching the boundary is inconclusive.
- Safety cells: upper bound below the no-regression floor rejects; lower bound below the floor otherwise is inconclusive.
- Peak memory above the cap rejects. Hard failures are never masked by another cell's uncertainty. Cold costs are disclosed separately. The interval does not prove independent sampling.

## Tests receipt (`tests.json`)

Command, revision, required cases, exit code, observed pass, fail and skip counts, passed case IDs, and a hash of the log. Skipped required tests or vacuous runs fail.

## Output

`verify` writes a run-specific `result-<pin12>.json` and `report.md` atomically and appends one idempotent row to the run's `decision.tsv`. No auto-merge and no self-certified public claim.
