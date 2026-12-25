# Local evidence for a missing advisor display

Optional, for Claude Code versions that log `message.usage.iterations`. Use only the authorized main transcript of one session, past or current. Do not search a history directory, upload a log, or paste it into chat. If the file or scope is unclear, report unconfirmed.

In a local POSIX shell with jq, set `SESSION_JSONL` to that file. This reads all turns and prints only a boolean:

```sh
jq -n '
  reduce inputs as $row (false;
    . or ($row | .type == "assistant" and .isSidechain != true and
      any(.message.usage.iterations[]?;
        .type == "advisor_message" and
        ((.model // "") | test("^claude-fable-[0-9]+(-[0-9]+)*$")))))
' < "$SESSION_JSONL"
```

- Success and `true`: Fable advisor usage recorded somewhere in this session. Repeated snapshots don't inflate the result. It does **not** prove a specific diff was reviewed or that guidance was returned. Check the matching turn for a review, refusal or error; otherwise say “usage observed, review unconfirmed.”
- `false`, unfamiliar schema or command failure: no confirmation. Never infer a rate limit, a price or a refusal from absence. A model name in totals can also come from a main model or subagent.
