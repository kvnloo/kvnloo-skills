---
name: overnight-independent-verification
description: "Use when checking agent claims. Replay exact evidence."
version: 1.0.0
author: Kevin Rajan (kvnloo)
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    category: software-development
    tags: [verification, replay, worktree, evidence]
    related_skills: [principle-prove-it-works]
---

# Independent verification by replay

Re-run claims that others made about a change at the exact revision they named, in a disposable worktree, using only local evidence. Report what reproduces and what does not.

## When to Use
- Someone (a person or an agent) reports a change as tested, fixed or ready, and you must confirm without trusting the report.
- Several claims need checking in one unattended pass.

## Prerequisites
- A local clone with `git` and the remote that holds each claimed revision.
- Each claim as (revision, command, expected result).
- Permission to read only; verification never publishes, approves or posts.

## How to Run
```bash
REPO=path/to/clone; REV=<claimed-sha>; WT=$(mktemp -d)
git -C "$REPO" fetch origin "$REV"
git -C "$REPO" worktree add --detach "$WT" "$REV"
(cd "$WT" && <claimed command>; echo "exit=$?") | tee "$WT.receipt"
git -C "$REPO" worktree remove --force "$WT"
```

## Quick Reference
| Check | Command |
|---|---|
| Resolve the revision | `git rev-parse REV^{commit}` |
| Pre-fix file | `git show REV^:path/to/file` |
| Base moved? | `git merge-tree --write-tree BASE REV` |
| Run long jobs | Background the command, write a log, poll it |

## Procedure
1. Pin each claim to a full commit hash. Branch names and "latest" are not revisions.
2. Make one detached worktree per claim. Never test in the working checkout or in a deployed copy.
3. If a claim concerns a running program, read its reported build revision or artifact digest and reconcile it with the claimed hash.
4. Run the claimed command in the worktree and keep output plus exit code as a receipt.
5. For a fix claim, prove red then green: restore the pre-fix file from the parent revision, run the test (it must fail), restore the fix, run again (it must pass).
6. Trace sampled ledger or log rows back to their raw source. Read-only tools can echo stale text such as "N passed".
7. Use throwaway identities and data only; keep secrets out of output.
8. Write the report: verdict table, per-claim evidence, ranked defects each with a minimal fix, then cleanup.

## Pitfalls
- Green checks on a branch whose base moved can still conflict on merge; run the merge-tree check.
- Long builds can outlast a foreground command limit; background them.
- A claim you could not reproduce is "not reproduced", not "false".
- Never approve, merge, post or comment from inside a verification pass.

## Verification
- Every claim names a full hash, a command, an exit code and a receipt.
- Fix claims show a failing run before and a passing run after.
- All worktrees were removed and the original checkout is unchanged (`git status` is clean).
- The report separates reproduced, not reproduced and not checked.
