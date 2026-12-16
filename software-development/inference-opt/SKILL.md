---
name: inference-opt
description: "Use when accelerating model inference. Gate parity and ABBA."
version: 0.1.0
author: Kevin Rajan (kvnloo)
license: MIT
platforms: [linux, macos]
requires_toolsets: [terminal]
metadata:
  hermes:
    category: software-development
    tags: [inference, mlx, cuda, benchmarking, parity, abba]
    related_skills: [abab-meta-research]
---

# Inference Optimization

Speed up model serving without changing the math, the public API or the evidence. A candidate is a win only when frozen gates pass on receipts that an independent reviewer can replay.

## When to Use

Use for profiling or validating a model-serving speedup: prefill, decode, encoders, MoE, attention or batching on MLX, CUDA or CPU. Do not use for generic hot paths (code-performance-hill-climb), open-ended hypothesis search (abab-meta-research), visual iteration (dream-loop), training, or unmeasurable refactors. Those names are optional neighbours, not required installs.

## Prerequisites

- Tier 0: Python 3.11+ stdlib for the verifier ([scripts/gate.py](scripts/gate.py)), plus the target project's own profiler, tests and real model runtime. This skill ships no model runtime.
- A person or worker with the target hardware, real weights and an authorized corpus. Without them, hand off exact revisions, harness, manifest and pending checks, and stop as unverified. Never substitute CPU for a GPU claim.
- Record the resolved skill version and digest and the executor's actual capability, not a preferred agent name.
- Resolve scripts relative to the installed skill. Keep run state in a scratch directory you choose.

## How to Run

Load this skill explicitly before starting (`skill_view(name='inference-opt')`); do not install the whole catalog to improve recall. Then:

1. Copy [assets/prereg.json](assets/prereg.json) into a scratch run directory and fill every field. Placeholders and the template flag are rejected.
2. `python3 scripts/gate.py freeze RUN` prints a pin. Store it where the harness cannot write (reviewer note or protected CI input) before scoring.
3. Score with the project's harness, writing `parity.jsonl`, `timing.jsonl` and `tests.json` into RUN. Field lists are in [references/benchmarking.md](references/benchmarking.md).
4. `python3 scripts/gate.py check-parity RUN --pin PIN`, then `check-abba`, then `verify`. Exit 0 is a successful stage only (KEEP for verify), 1 REJECT, 2 invalid or tampered evidence, 3 INCONCLUSIVE.
5. Fill [assets/performance-report.md](assets/performance-report.md) from the full matrix and log the run in [assets/decision.tsv](assets/decision.tsv).

Platform notes: [MLX](references/mlx.md), [CUDA](references/cuda.md). Review: [prosecutor audit](references/prosecutor-audit.md). Optional external search engine: [Octave](references/octave.md).

## Quick Reference

```
pin baseline + profile -> one reversible prototype with fallback
-> size on unscored pilot data, serial, fresh processes
-> freeze untouched scoring workload, code, threshold
-> test + compare outputs -> same-size A/A -> serial ABBA
-> verify -> independent replay -> report
```

## Procedure

1. Pin the baseline revision and profile it on target hardware with real shapes. Name the bottleneck first.
2. Make one reversible prototype. Keep public defaults, gradients, device fallbacks and return order.
3. Size the reference and the candidate on separate pilot data, serially, in fresh processes. No pilot data in scoring.
4. Freeze the scoring workload, code and threshold, then score parity on real weights (cosine and absolute error, per dtype).
5. Run A/A with ABBA labels where every slot runs the reference, then strictly serial ABBA where only B runs the candidate. Never run timing arms in parallel tool calls.
6. Run `verify`, hand raw logs and the external pin to an independent reviewer, then report every cell including slowdowns.
7. A changed candidate, harness or threshold is a fresh experiment with a fresh holdout. Keep the prior decision.

## Pitfalls

- Timing lazy or asynchronous work without materializing or synchronizing measures enqueue time.
- A sort, dtype, bucket or compile change reported as a kernel gain. Ablate each separately.
- A displayed cosine of 1.000000 called bitwise identical. Only equal bytes and zero error support that.
- A stage pass or an old output file treated as final approval. It is neither.
- Reusing a process or cache between slots, or dropping noisy slots after the fact.
- Pooled headlines or secondary-cell wins. One primary endpoint decides.
- Isolated steps/s as the headline. Time the complete decision loop (decode and preprocess amortization, compile, eval, artifact writes) on the exact same objective, in decisions per hour. Never drop an expensive loss term or stage to claim a speedup.
- Spending GPU time before a CPU preflight. Run a fast CPU falsifier for deployment-interpreter parity, signed reducer fixtures, curriculum-versus-eval support and anti-collapse guards. Prove each guard with a negative canary, including an untrained or random baseline, which can falsely pass a zero-collapse check.
- Flattening a large perceptual or teacher graph on a unified-memory device can silently thrash swap. Batch offline eval or training crops, never live interactive frames: batched throughput does not show a batch-1 tail-latency win.
- A local hash cannot prove timing, data provenance or independent review. Custody of the pin and raw logs must be independent.

## Verification

- Every stage prints one JSON object; read `verdict` and `reasons`, not only the exit code.
- `verify` re-reads the original evidence and ignores cached pass flags.
- Numerical KEEP is separate from audit approval (PASS, PASS WITH CAVEATS or BLOCK). Do not publish numbers before an independent reviewer compares the pin, code, raw logs, verdict and report.
- Nothing here is a benchmark result; the shipped test fixture is synthetic.
