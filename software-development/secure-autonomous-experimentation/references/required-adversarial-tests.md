# Required Adversarial Tests

Check these into the repository. One-off shell probes do not count.

- Benign allowlisted edit imports; protected-path edit is rejected.
- Proposal commit, staging or branch change is rejected.
- Ignored-file injection is rejected, including skip-worktree plus an altered sandbox ignore file.
- Symlink in the candidate tree is rejected.
- Baseline tampering in the sandbox cannot touch the real baseline.
- A detached `setsid` child that writes after a delay cannot race the import.
- Benchmark-conditioned code is rejected; the same API used unconditionally is accepted.
- Malformed, stale or foreign evaluator output is rejected.
- A stale or unowned server on the benchmark port is rejected.
- Missing or noisy host telemetry rejects before measurement.
