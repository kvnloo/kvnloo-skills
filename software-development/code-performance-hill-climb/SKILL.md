---
name: code-performance-hill-climb
description: "Use when optimizing hot paths. Profile, test and compare."
version: 1.0.0
author: Kevin Rajan (kvnloo)
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    category: software-development
    tags: [performance, profiling, benchmark, differential-test, hill-climb]
    related_skills: [inference-opt]
---

# Code performance hill climb

Speed up an ordinary program's hot path one change at a time. A change is kept only when it is faster, behaves identically and survives the benchmark rules fixed before the first run.

Model-serving inference (decode, kernels, quantization, KV cache) is out of scope. Use `inference-opt` for that.

## When to Use
- A function, query or loop in non-model code is slow and you need evidence for what to change.
- You are choosing between data structures, algorithms or libraries and want the comparison measured.

## Prerequisites
- A profiler for your language (`py-spy`, `perf`, `pprof`, or built-in timers).
- A reproducible workload and a quiet machine.
- Your project's test runner; one benchmark script that prints a median.

## How to Run
1. Profile the real workload; list frames by self-time.
2. Take the top frame as the target. Write a hypothesis and a keep rule (ratio, sizes, runs that must pass) in a file before benchmarking.
3. Implement one change. Add a differential test, then run the serial pilot, the A/A null, and the consumer benchmark below.

## Quick Reference
| Step | Question it answers |
|---|---|
| Profile | Where is self-time really spent? |
| Differential test | Do old and new return the same rows, in the same order, for generated input? |
| Serial pilot | Roughly how big is the gain, each side in its own process? |
| A/A null | How far apart do two copies of the same code score? |
| Consumer benchmark | Does a realistic caller see it, cold, end to end? |

## Procedure
1. Profile first. Lint hits in cold code are not targets.
2. Write the differential test: old and new on generated inputs, including empty, duplicate and boundary cases. A failure rejects the change whatever the speed.
3. Serial pilot: time old and new each in its own process, one at a time. Size the gain, then set the gate. Never loosen a gate after a run.
4. Fix the keep rule before the first candidate run, including how many of N runs must pass.
5. A/A null: run the reference against a copy of itself at each size. If the null spread exceeds the claimed gain, the benchmark cannot see it.
6. Benchmark sizes small, medium and large, 7 or more runs per arm, reporting median, error count and work count. Alternate arms (ABAB). Run on a quiet host, one call at a time.
7. Consumer benchmark: include the cold path and one realistic caller. A warm-hit microbenchmark overstates caching wins.
8. Log one row per attempt (target, change, before, after, ratio, tests, verdict) and keep or revert.
9. Have a second reviewer find every caller of the changed function, not only the diff.

## Pitfalls
- A cache keyed on (path, mtime, size) serves stale data after a same-size replace. Key on device, inode, nanosecond mtime and size, and re-stat after the read.
- Returning a shared cached object is safe only if callers cannot mutate it in production, not just in tests.
- Copying a cached value on every hit can cost more than recomputing; measure.
- A faster query that changes matching rules (case folding, escaping, NUL handling) changes results; fall back to the exact old path when unsure.
- Parallel benchmark runs compete for CPU; rerun any set that overlapped.
- Never add runs until one passes.

## Verification
- The differential test passes and fails when the new code is deliberately broken.
- Null spread is stated beside every reported ratio.
- Gate and keep rule predate the first candidate run.
- The consumer benchmark confirms the gain end to end, or the change is reverted.
