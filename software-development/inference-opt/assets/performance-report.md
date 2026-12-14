# Performance report: <experiment_id>

Template. Fill every cell from the frozen matrix. Do not delete rows that failed or were unsupported.

- Pin (external): `<sha256>`
- Base `<rev>` -> candidate `<rev>`; skill version and digest `<..>`; harness digest `<..>`
- Device, runtime, sync method, resolved executor capability: `<..>`
- Numerical verdict from `gate.py verify`: KEEP / REJECT / INCONCLUSIVE (reasons: `<codes>`)
- Independent audit: PASS / PASS WITH CAVEATS / BLOCK (reviewer: `<who>`)

## Matrix (one row per preregistered cell)

| Cell | Role | dtype | batch | ablation | A/A interval | ABBA median | ABBA interval | Cold consumer (A / B) | Warm rate (A / B) | Worst parity (min cos, abs err) | Peak B | Status |
|---|---|---|---|---|---|---:|---|---|---|---|---:|---|
| `<id>` | primary / safety | | | | | | | | | | | |

## Failed, skipped or unsupported conditions

- `<cell or condition>`: `<what happened>`

## Commands and tests

- `<exact commands>`
- Required tests: `<passed / failed / skipped counts>`, log hash `<sha256>`

## Disclosure

Cold costs, slowdowns, default or API changes, and anything not tested. No pooled headline.
