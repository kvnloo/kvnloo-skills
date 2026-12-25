---
name: principle-prove-it-works
description: "Use when finishing work. Verify the real artifact."
version: 1.0.0
author: Kevin Rajan (kvnloo)
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    category: software-development
    tags: [verification, negative-control, artifact, receipt]
    related_skills: [overnight-independent-verification]
---

# Prove it works

Check the real output of a finished task, not a proxy for it. A claim is done only when a reviewer can rerun one command and see the same result.

## When to Use
- You are about to say a change, fix, build or migration is done.
- A check passed, but it read a cache, a summary or an agent's own report.
- A probe says a setting took effect, and only a control can show the probe can fail.

## Prerequisites
- A shell, `git`, and a way to run the artifact (the program, test or script under claim).
- A disposable fixture directory. Never aim the first check at live data.

## How to Run
1. Create a fixture: `FX=$(mktemp -d)`; put the smallest input that exercises the claim in it.
2. Run the artifact on the fixture and save output and exit code under `$FX/receipt/`.
3. Run the same check against a deliberately broken input (the negative control). It must fail.
4. Rerun the positive check from a clean shell and diff its output against the receipt.

## Quick Reference
| Claim | Real check | Not proof |
|---|---|---|
| Feature works | Run it; read the output value | Compiles, lints, "looks right" |
| Process is alive | Query the pid or exact name (`pgrep -x name`) | A stale pid file, a log line |
| Setting applied | Read the value the running system reports | The config you requested |
| Fix works | Failing input fails before, passes after | Only the passing run |
| Probe is sound | Negative control fails as expected | A probe that has never failed |
| User-facing message/format fixed | The exact text the user received, read after the deploy | Merged code, passing tests, one preview |

## Procedure
1. State the claim as one sentence naming the artifact it is about.
2. Read the artifact directly: run it, inspect the diff, or read the authoritative value. Timestamps, screenshots and self-reports are not substitutes.
3. Stop processes by pid or exact name match. A `pkill -f` pattern also matches the shell running it and can kill the caller.
4. For a routed or configured behavior (model, account, feature flag), make one real call and read what the system reports it served. Requested config is not proof, because fallbacks and aliases can serve something else.
5. Pair every positive probe with a negative control that asks the same question where the answer should be absent. A model may answer from training; only a control that fails proves the input arrived.
6. Prefer a scripted, rerunnable comparison over one visual inspection.
7. Record the exact command, exit code and receipt path beside each claim.
8. Before swapping a running binary, run the new build once against a copy of its data and confirm it reports the same build features as the old one.

## Pitfalls
- When a check fails, first test whether the observation method is wrong, then diagnose the system.
- A compile or type check alone proves nothing about behavior.
- A control that passes means the probe cannot tell the two cases apart; fix the probe before trusting it.
- Reading derived state (a cache, a counter, a dashboard) can hide that the source changed.
- For output the user sees on another surface (Telegram, push, email), read what was actually delivered before you say "fixed". If the transport can't be read back, run the same renderer on the saved inputs, or log the send API's response body. Formatting bugs only show in the final text, never in the code.
- If you cannot see the artifact, say so the first time you report, as "unverified: I can't see X". Calling it done and then explaining afterwards that you were blind costs the owner hours and their trust.

## Verification
- Each claim has a command, an exit code and a receipt path.
- The negative control failed; the positive check passed on the same fixture.
- Rerunning the command from a clean shell reproduces the receipt byte for byte, or the diff is explained.
- No claim rests on a self-report, a timestamp or a screenshot alone.
