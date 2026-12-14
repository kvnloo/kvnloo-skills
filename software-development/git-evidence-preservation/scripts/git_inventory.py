#!/usr/bin/env python3
"""Read-only Git inventory. Stdlib only, Python 3.11+.

  git_inventory.py snapshot REPO              print a JSON manifest of refs, worktrees, stashes and status
  git_inventory.py verify   REPO MANIFEST     compare REPO with a manifest; exit 1 if anything was lost or moved

Every Git call goes through `git()`, which accepts only an allowlist of read-only commands.
This tool never writes to REPO, never fetches and never changes a ref.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCHEMA = 1
READ_ONLY = {
    ("rev-parse",), ("for-each-ref",), ("status",), ("merge-base",),
    ("worktree", "list"), ("stash", "list"),
}


def git(repo: str, *args: str) -> str:
    cmd = tuple(a for a in args if not a.startswith("-"))[:2]
    if not any(cmd[: len(ok)] == ok for ok in READ_ONLY):
        raise PermissionError(f"refusing non-read-only git command: {' '.join(args)}")
    r = subprocess.run(["git", "--no-optional-locks", "-C", repo, *args], capture_output=True, text=True)
    if r.returncode not in (0, 1):
        raise RuntimeError(f"git {args[0]} failed: {r.stderr.strip()}")
    return r.stdout if r.returncode == 0 else ""


def snapshot(repo: str) -> dict:
    refs = {}
    for line in git(repo, "for-each-ref", "--format=%(refname) %(objectname)").splitlines():
        name, sha = line.rsplit(" ", 1)
        refs[name] = sha
    trees = []
    for block in git(repo, "worktree", "list", "--porcelain").split("\n\n"):
        fields = dict(ln.split(" ", 1) for ln in block.splitlines() if " " in ln)
        if "worktree" in fields:
            trees.append({"path": fields["worktree"], "head": fields.get("HEAD", ""),
                          "branch": fields.get("branch", "(detached)")})
    status = [ln for ln in git(repo, "status", "--porcelain=v1", "--ignored").splitlines() if ln]
    return {
        "schema": SCHEMA,
        "head": git(repo, "rev-parse", "HEAD").strip(),
        "refs": refs,
        "worktrees": trees,
        "stashes": git(repo, "stash", "list", "--format=%H").split(),
        "status": status,
    }


def compare(old: dict, new: dict, repo: str) -> list[str]:
    """Return findings. LOST and MOVED mean evidence may be gone; ADDED is informational."""
    out = []
    for name, sha in sorted(old["refs"].items()):
        cur = new["refs"].get(name)
        if cur is None:
            out.append(f"LOST ref {name} (was {sha[:12]})")
        elif cur != sha:
            ff = subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", sha, cur]).returncode == 0
            out.append(f"MOVED ref {name} {sha[:12]} -> {cur[:12]} ({'fast-forward' if ff else 'old tip NOT reachable'})")
    out += [f"ADDED ref {n}" for n in sorted(set(new["refs"]) - set(old["refs"]))]
    lost_stash = [s for s in old["stashes"] if s not in new["stashes"]]
    out += [f"LOST stash {s[:12]}" for s in lost_stash]
    paths = {w["path"] for w in new["worktrees"]}
    out += [f"LOST worktree {w['path']}" for w in old["worktrees"] if w["path"] not in paths]
    out += [f"LOST status entry {e}" for e in old["status"] if e not in new["status"]]
    return out


def main(argv: list[str]) -> int:
    try:
        if len(argv) == 2 and argv[0] == "snapshot":
            print(json.dumps(snapshot(argv[1]), indent=1, sort_keys=True))
            return 0
        if len(argv) == 3 and argv[0] == "verify":
            old = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
            if old.get("schema") != SCHEMA:
                print(f"manifest schema {old.get('schema')!r} != {SCHEMA}", file=sys.stderr)
                return 2
            findings = compare(old, snapshot(argv[1]), argv[1])
            print("\n".join(findings) if findings else "OK nothing lost or moved")
            return 1 if any(f.startswith(("LOST", "MOVED")) for f in findings) else 0
    except (RuntimeError, PermissionError, OSError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
