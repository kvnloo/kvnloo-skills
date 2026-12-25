---
name: experiment-ledgers
description: "Use when running experiments. Prereg and ledger results."
version: 0.1.0
author: Kevin Rajan (kvnloo)
license: MIT
platforms: [linux, macos]
requires_toolsets: [terminal]
metadata:
  hermes:
    category: research
    tags: [experiments, preregistration, ledger, evidence]
---

# Experiment Ledgers

Write the plan before the data. Record every result in an append-only, hash-chained file. A reader can then replay what was decided, in what order, and see any later edit.

## When to Use

Use when a project compares arms, A/B variants, models or code changes and the result will drive a keep or discard call. Skip one-off exploration whose outcome nobody will cite.

## Prerequisites

- Python 3.11+ for [scripts/ledger_check.py](scripts/ledger_check.py). It has no dependencies.
- A place to keep `LEDGER.jsonl` under version control, next to the experiment code.

## Procedure

1. **Name the question.** One experiment id (kebab-case), one primary metric, one decision it informs.
2. **Preregister.** Copy [assets/prereg.md](assets/prereg.md) and fill it in before any scored run: question, primary metric, sample size `n`, A/A gate, stop rule, frozen inputs with sha256, and what a keep, discard and inconclusive verdict each mean.
3. **Record the prereg.** Append a `prereg` line (fields below). The tool adds `seq`, `ts` and `prev`.
4. **Freeze inputs.** Hash every scored input (corpus, labels, config, weights) and store the hashes in the prereg. A later edit then shows up as a hash change.
5. **Run an A/A first.** Run the same arm against itself. If the gap falls outside the quiet interval in the prereg, the harness is noisy and no keep verdict is allowed until it is fixed.
6. **Run the arms.** One `result` line per arm per run, citing the prereg `seq`. Never backfill a number: a run with no measurement gets verdict `null` and `notes` saying why.
7. **Amend only before scoring.** If the plan must change, append an `amend` line with `changes` and `cause`. After any result exists, the change is a new experiment with a new id.
8. **Check.** `python3 scripts/ledger_check.py check LEDGER.jsonl` exits 0 on a valid ledger and prints one line per problem otherwise.

See [Record fields](#record-fields) for the schema and [Pitfalls](#pitfalls) before the first scored run.

## Quick Reference

```bash
python3 scripts/ledger_check.py append LEDGER.jsonl '{"type":"prereg","experiment":"cache-size","question":"Does a 2x cache cut p95 latency?","primary_metric":"p95_ms","n":30,"stop_rule":"stop at n=30 or a crash"}'
python3 scripts/ledger_check.py append LEDGER.jsonl '{"type":"result","experiment":"cache-size","prereg":1,"arm":"2x","verdict":"keep","n":30,"device":"cpu-8c","command":"make bench ARM=2x"}'
python3 scripts/ledger_check.py check LEDGER.jsonl
```

`append` validates the whole ledger plus the new line and writes nothing when the new line is invalid. [assets/ledger.example.jsonl](assets/ledger.example.jsonl) is a synthetic, valid example.

## Record fields

Every line is one JSON object with `seq` (1, 2, 3...), `ts` (UTC, never decreasing), `prev` (sha256 of the previous raw line; 64 zeros for the first), `type` and `experiment`.

| type | required fields |
|---|---|
| `prereg` | `question`, `primary_metric`, `n`, `stop_rule`; optional `frozen` (path to sha256 map), `aa_gate` |
| `amend` | `amends` (prereg `seq`), `changes`, `cause` |
| `result` | `prereg` (seq), `arm`, `verdict` (`keep`, `discard`, `inconclusive`, `null`), `n`, `device`, `command`; `notes` required for `null` |
| `note` | `text` |

Enforced by the checker: contiguous `seq`, an intact hash chain, one prereg per experiment, no result without a prereg of the same experiment, no amend after a result, no verdict outside the set.

## Pitfalls

- **A prereg written after the data is a report.** If the project predates the ledger, write a `note` that says so. Never fake an earlier timestamp.
- **Tuning on the test set.** Keep and discard decisions read a validation split. Read the test split once, at the end, and log that read as a `note`.
- **A reshuffle is not fresh data.** Re-splitting a corpus already scored does not make a holdout.
- **Counting aliases.** Count units after removing duplicates and near-copies before you compute power. Duplicates inflate `n`.
- **Clustered data.** If rows share a source, resample whole clusters and write the minimum detectable effect first. If it is larger than the effect you care about, call the run a smoke test.
- **Detach paid runs from the agent session.** A long-lived operator started from a worker's terminal dies when that session is torn down, and its children die with it. Start it with `start_new_session=True` from a parent that exits at once, so it is reparented to pid 1. Have the operator assert `os.getsid(0)==os.getpid() and os.getppid()==1` before it spends anything.
- **Cross-item gates must hash only item-free fields.** If a gate compares outputs across seeds or files, strip every field that names the input (path, model, file name) before hashing. Feed the gate function one synthetic pair that differs only in path, as a self-test. Otherwise the gate "varies" by construction and the frozen verdict is wrong.
- **Key orientation or order evidence by its source.** A pair seen as (a,b) in one call and (b,a) in another call of the same run is not a flip across runs. Key it by (call, pair) before claiming that a flip is proven.
- **Filter items by exact pattern, not prefix.** A real input can share a fixture prefix. For example, a model literally named `fx` gets dropped by `startswith("fx")`. Assert the expected item count in the analysis.
- **A CPU result cannot decide a GPU claim.** Put `device` in every result.
- **A zero exit code is not a pass.** Scoring that finished is not scoring that met the gate. Record the gate outcome as the verdict.
- **Teacher labels are not gold.** A model-made label measures agreement with that model. Use an objective oracle when one exists.
- **Editing history.** Fixing a typo in an old line breaks the chain on purpose. Append a `note` that corrects it.
- **The chain proves consistency, not authorship.** Someone can rebuild every hash. Commit the ledger and quote the latest line's sha256 in the PR or report so the head is anchored elsewhere.

## Verification

- `ledger_check.py check` prints `OK` and exits 0 on every ledger you hand off.
- Every `result` line cites a `prereg` that comes earlier in the file.
- Recompute the sha256 of each frozen input and compare with the prereg before you cite a verdict.
- Before publishing a ledger, scan it for names, paths, hostnames and credentials. Ledgers hold rules and numbers, not people or private locations.
