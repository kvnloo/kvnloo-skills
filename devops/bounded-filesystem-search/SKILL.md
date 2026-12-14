---
name: bounded-filesystem-search
description: "Use when running find, du or grep -r. Search narrow roots."
version: 1.0.0
author: Kevin Rajan (kvnloo)
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    category: devops
    tags: [filesystem, find, du, grep, timeout, read-only]
    related_skills: []
---

# Bounded filesystem search

Find files or disk hogs with read-only commands that name their roots, cap their depth and stop on a timer.

## When to Use
- You need a file, repo or large directory and are tempted to run `find ~`, `find /`, `du ~` or `grep -r` on a broad root.
- A search call timed out (exit 124).
- You must list what uses disk without changing anything.

## Prerequisites
- POSIX `find`, `du`, `grep`, `df`; `git` for index lookups.
- `timeout` from GNU coreutils (`gtimeout` on macOS if installed).
- Set three variables per search: `ROOTS` (one or more known directories), `DEPTH` (default 4), `LIMIT_S` (default 20).

## How to Run
```bash
ROOTS="$HOME/projects"; DEPTH=4; LIMIT_S=20
timeout "$LIMIT_S" find $ROOTS -maxdepth "$DEPTH" -name 'NAME' \
  -not -path '*/.git/*' -not -path '*/node_modules/*' 2>/dev/null | head -50
```

## Quick Reference
| Goal | Command |
|---|---|
| Name inside a repo | `git -C REPO ls-files \| grep -i NAME` |
| Name across roots | the `find` call above |
| Free space | `df -h` |
| Size of one dir | `timeout "$LIMIT_S" du -sh DIR` |
| Next level down | `du -sh DIR/* \| sort -h \| tail` |
| Text in a repo | `grep -rIl --include='*.EXT' 'PATTERN' REPO` |
| macOS indexed name | `mdfind -onlyin ROOT -name NAME \| head -50` |

## Procedure
1. Pick a known root. Never start from `~` or `/`: they hold caches, backups and mounts that no timer will finish.
2. Inside a git repo, use the index (`git ls-files`) first. It reads one file, not the disk.
3. Otherwise run one bounded `find` with explicit roots, `-maxdepth`, excludes, `head` and `timeout`.
4. Run `mdfind` as its own call. Do not chain it with a `find` fallback; the slow half hides the fast half's result.
5. For disk use, run `df -h` first, then `du -sh` on one named directory per call. Go one level deeper only after it returns.
6. For text search, name the repo and the file extension.
7. If a full scan is truly needed, run it in the background, write results to a file in a scratch directory, and read the file later.
8. Report a miss as "not found under ROOTS", never "does not exist".

## Pitfalls
- After exit 124, narrow the root. Raising the timeout or retrying repeats the same walk.
- `-maxdepth` and `du -x` do not rescue a scan rooted at a huge directory.
- If a tool refuses a root as too broad, choose a narrower path; do not route the same walk through another command.
- Permission-denied roots are partial results. Report them; do not retry.
- Read-only means no `-delete`, `-exec rm`, `mv` or `chmod` anywhere in the call.

## Verification
- Every search call names its roots, depth and timeout.
- No call exited 124 without the root being narrowed.
- No command in the session wrote, moved or deleted a file.
- The answer lists the roots searched and any partial roots.
