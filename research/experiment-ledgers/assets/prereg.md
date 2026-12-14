# Preregistration: <experiment-id>

Fill in every field before the first scored run. Commit this file, then append a `prereg` line to the ledger.

## Question

One sentence. What decision does the answer change?

## Arms

| arm | what differs from the baseline |
|---|---|
| baseline | |
| candidate | |

## Primary metric

Name, unit, direction (higher or lower is better), and how it is computed.

## Sample and power

- n per arm:
- Unit of analysis (and cluster, if rows share a source):
- Minimum detectable effect:

## Frozen inputs

List each scored input with its sha256. Include corpus, labels, config and model weights.

| input | sha256 |
|---|---|
| | |

## A/A gate

Run the baseline against itself first. State the interval that counts as quiet. No keep verdict is allowed while the A/A is outside it.

## Splits

Validation split used for keep and discard calls. Test split is read once, at the end.

## Verdict rules

- keep:
- discard:
- inconclusive:

## Stop rule

When do we stop, whatever the numbers say?

## Prior attempts

What did earlier runs of this question find? What does this design change for each failure?
