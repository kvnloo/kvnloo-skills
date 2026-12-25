---
name: claude-fable-advisor
description: "Use when asked to run or verify Fable as Claude advisor."
version: 1.0.0
license: MIT
platforms: [linux, macos, windows]
disable-model-invocation: true
---

# Did Fable actually review this?

## When to Use
Only for a requested Claude Code advisor pass or audit. For historical audits, go straight to Verification with authorized evidence from one session, even if new sessions are unavailable.

## Procedure
1. For new runs, check [support and billing](https://code.claude.com/docs/en/advisor). The deprecated advisor sees the whole session and can cost extra. Require an approved model pair, data scope and budget. If unavailable, stop; don't change settings, accept charges or substitute a plugin, subagent or Fable as main.
2. Start a fresh session with just the decision and evidence. Example for an approved Sonnet run: `claude --model sonnet --advisor fable`. This flag applies to one session.
3. Ask: “Before deciding, consult the advisor about the assumption most likely to break this plan. What test would change the decision?” Run that test if authorized.

## Pitfalls
The flag requests availability, not a guaranteed consult. A final usage summary can omit earlier turns. Don't retry just to get a review.

## Verification
Check the advisor model and **Reviewed** in that session. Distinguish declined, unavailable and unconfirmed. Only if the display is missing and local inspection is authorized, check [usage evidence](references/usage.md). Report model, status, what changed and the test result. A review is not a passing test.
