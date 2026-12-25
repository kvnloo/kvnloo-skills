---
name: recurring-failure
description: "Use when the same failure recurs after a fix."
version: 1.0.0
license: MIT
platforms: [linux, macos, windows]
---

# Why did it come back?

## When to Use
The same symptom returned after a fix. Not for first-time failures. Start read-only; never replay live side effects.

## Procedure
1. Match two incidents by input, failed boundary and error, not just text. Compare a healthy window of equal exposure. Did the previous fix reach the failing version?
2. Separate **trigger** (one failure) from **amplifier** (why it spreads). Count unique inputs, attempts per input and actual effects, not log lines.
3. List what prior fixes assumed. Write one rival explanation and a prediction that separates them. Test the cheapest difference before patching. Keep refuted predictions.
4. Replay one sanitized case in isolation, first as observed, then varying only the suspected cause. For retries, compare one attempt with the usual policy. Verify both the failure and the recovery path.

## Pitfalls
One timeout, five deliveries. A shared request ID suggests retries but doesn't establish the cause. Compare queue wait with service time before adding workers. Disabling retries can lose legitimate work.

## Verification
Require the old case to fail before the change, pass after it, and a healthy neighbor to stay healthy. Check the intended effect happened exactly once where required. Report trigger, amplifier or unknown, evidence and the regression check. Separate local proof from rollout.
