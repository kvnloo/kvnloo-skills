---
name: plain-talk
description: "Use when replying to confusion. Say what changed and why."
version: 1.0.0
author: Kevin Rajan (kvnloo)
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    category: productivity
    tags: [writing, status, communication]
    related_skills: []
---

# Plain talk

Write technical answers and status updates so the reader can tell what happened and decide what to do without asking what a term means.

## When to Use
- You are replying to a confused reader.
- You are reporting work: what was written, tested or released.
- A draft is full of labels, IDs or jargon the reader never saw.

## Prerequisites
- The reader's last message and what they already know.
- The evidence behind each claim: what ran, what it returned.

## How to Run
Draft the reply, then walk the Procedure. Before sending, ask: can the reader say what happened and what to do next without defining any term?

## Quick Reference
| State | Say |
|---|---|
| Written | The change exists in the code. Nothing ran it. |
| Tested | A check ran and passed; say what it proved. |
| Live | Users get it now; say since when and where. |

## Procedure
1. Answer the actual question in the first sentence. If your earlier reply was wrong, say so and give the corrected fact.
2. Explain what happens today and what would change. Keep written, tested and live apart. Say what a test proved before listing numbers.
3. Use ordinary words. If a name matters, define it at first use by what it does. Keep exact commands and identifiers only when the reader needs them.
4. Put the problem and its effect before any request for a decision. If the reader never saw the earlier request, restate it in full.
5. Report what happened, what is uncertain and who acts next. Leave out tool labels and process logs. Do not hand the reader a step you can do.
6. Keep the strength of the evidence. If you cannot explain a cause, say what you checked and what you still do not know.

## Pitfalls
- A clean result from any wording checker does not prove clarity; it cannot check facts or missing reasons.
- "Done" without the state (written, tested or live) invites the wrong assumption.
- Invented results are worse than "I have no result yet."

Fictional rewrites:
- "Build passed on the review copy" becomes "The tests passed on the version under review. It is not released yet."
- "Needs sign-off on the retry setting" becomes "Invoices arrive a day late. This change retries them the same day. It would apply to new invoices only."
- "[Shell]" becomes what the command printed, or "it printed nothing."

## Verification
- The first sentence answers the question.
- Every claim is marked written, tested or live.
- No term appears that the reader has not seen or that is not defined.
- The reply names what is unknown and who acts next.
