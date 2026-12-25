---
name: find-existing
description: "Use when a proposed new tool may duplicate existing work."
version: 1.0.0
license: MIT
platforms: [linux, macos, windows]
---

# Find the thing before building it

## When to Use
A new script, service or automation is proposed. Skip routine edits and status questions. Use only the agreed project scope. No installs or changes during discovery.

## Procedure
1. Write one input → observable result. Name the constraint that would rule out reuse, such as streaming rather than buffering the whole file.
2. Search by the user's phrase **and** the old implementation vocabulary. Start with entry points, task runners, tests and docs. In a Git checkout, for example: `git grep -IlF -e "export report" -e emit_csv --`. Read only the best few hits.
3. Trace the strongest candidate to a current caller. Verify the result with an existing safe test or a disposable example. Don't run unknown scripts. If only a stub turns up, check relevant local history for a rename or retirement and why it happened.
4. Choose **reuse**, **extend** at a named seam or **build** for a specific missing capability. Stop searching once a working fit is proven.

## Pitfalls
A matching name isn't a working feature. A grep miss excludes neither untracked files nor other branches. Don't resurrect retired code on a name match.

## Verification
Return the choice, path, proof or missing check, and search limits. Example: “Extend `emit_csv`: the report test covers quoting; large exports still need chunking.”
