---
name: git-evidence-preservation
description: "Use when auditing Git state. Verify a read-only manifest."
version: 0.1.0
author: Kevin Rajan (kvnloo)
license: MIT
platforms: [linux, macos]
requires_toolsets: [terminal]
metadata:
  hermes:
    category: software-development
    tags: [git, inventory, audit, manifest, read-only]
---

# Git Evidence Preservation

Record what a local repository holds, then prove later that nothing was lost or moved. The skill only reads. It never deletes, rewrites, prunes, resets, collects garbage or restores anything.

## When to Use

Use before someone else's cleanup, migration or branch pruning, to capture a baseline. Use after, to check the baseline against the repository. Use when a user asks "is anything only on this machine?".

Do not use to perform the cleanup, to recover lost work or to change a ref. Hand those to the repository owner with the manifest attached.

## Prerequisites

- Python 3.11+ and `git` on `PATH`.
- Read access to the repository. Nothing is written to it.
- A directory outside the repository for the manifest. Do not store it inside the tree you are auditing.

## Procedure

1. **Locate the repository.** Confirm with `git -C <path> rev-parse --show-toplevel`. A user's "the repo" may be a copy, a mount or a linked worktree, so check the path before trusting it.
2. **Snapshot.** Write the manifest outside the repository:
   `python3 scripts/git_inventory.py snapshot <repo> > <dir>/manifest.json`
   The manifest holds `head`, every ref with its object id, linked worktrees, stash ids and the porcelain status including ignored files.
3. **Read the snapshot.** Open it and answer, in the report: which branches have no remote counterpart, which worktrees are dirty, which ignored paths look like evidence (run outputs, screenshots, datasets) and how many stashes exist. See [Classification](#classification).
4. **Hand off.** Give the owner the manifest path and its sha256. Say plainly that nothing was changed.
5. **Verify later.** After the owner's work:
   `python3 scripts/git_inventory.py verify <repo> <dir>/manifest.json`
   Exit 0 means no ref disappeared or moved, no stash or worktree vanished and no status entry went away. Exit 1 lists each finding. Exit 2 means a usage error or a manifest from another schema version.
6. **Report findings verbatim.** Each `LOST` or `MOVED` line is a question for the owner, not a repair task.

[assets/manifest.example.json](assets/manifest.example.json) is a synthetic manifest that shows the shape.

## Classification

| Finding | Meaning | Ask the owner |
|---|---|---|
| Branch with no upstream | commits may exist only here | push or archive before cleanup? |
| Dirty linked worktree | uncommitted work lives in that directory | commit or copy it out first? |
| Ignored file that is not build output | evidence outside version control | move to durable storage? |
| Stash entries | work parked on this machine | keep, apply or export? |
| Detached HEAD with commits | no branch protects them | name a branch? |
| `MOVED ... old tip NOT reachable` | a rewrite dropped commits from that ref | was this intended? |

Removing a linked worktree also deletes its ignored files. Say so whenever a worktree appears in the findings.

## Read-only contract

- `scripts/git_inventory.py` sends every call through one wrapper that accepts only `rev-parse`, `for-each-ref`, `status`, `merge-base`, `worktree list` and `stash list`. Any other command raises before it runs.
- Status runs with `--no-optional-locks`, so it does not refresh the index.
- The script does not fetch, so remote-tracking refs reflect the last fetch somebody else made. Say when that was if it matters.
- If a task seems to need a write, stop and ask the owner. This skill has no write path.

## Pitfalls

- **Manifest inside the audited tree.** It shows up as an untracked file and changes the status you are comparing. Keep it elsewhere.
- **A matching `HEAD` proves little.** Other refs, stashes and ignored files can change while `HEAD` stays put. Verify the whole manifest.
- **Trusting a moved ref.** `fast-forward` is benign. `old tip NOT reachable` means commits are only reachable through other refs, a reflog or nowhere.
- **Clones are not backups of local-only work.** A clone sees pushed history. It does not carry stashes, ignored files or unpushed branches.
- **Pasting path lists into public places.** Manifests list local paths and branch names. Treat them as private unless the owner says otherwise.

## Verification

- `snapshot` then `verify` on an untouched repository prints `OK nothing lost or moved` and exits 0.
- After any ref, stash or worktree changes, `verify` exits 1 and names it.
- `git -C <repo> status --porcelain --ignored` is identical before and after your session.
- The manifest lives outside the repository and its sha256 is in your report.
