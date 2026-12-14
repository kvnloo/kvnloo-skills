# Octave (optional, separate install)

[Octave](https://github.com/kvnloo/octave) is an external engine for repeated optimization search and promotion. It is not needed for the Tier 0 flow in this skill, is not bundled here, and nothing in this skill imports, vendors, translates or copies its code or tests. Its license is stated in its own [repository](https://github.com/kvnloo/octave); read it before redistributing or hosting a modified copy.

Install it separately, then drive it through its command-line interface:

```bash
python3 -m octave init ./work
python3 -m octave check candidate.py --cutlist ./work/cutlist.json
python3 -m octave run ./work -n 20
python3 -m octave status ./work
python3 -m octave rollback ./work
```

Demo of the engine itself (a synthetic target, not a model adapter):

```bash
python3 -m octave init ./demo --demo
python3 -m octave run ./demo -n 15
```

## Notes

- A zero exit code from `octave run` does not mean a candidate was promoted. Read the `promoted` field in its JSON output or run `status`.
- CLI and Python API differ. The commands above are the CLI. Trusted reducers, split plans and one-shot certification need Python-side integration; check its documentation before relying on them.
- A command target runs your benchmark with argv placeholders and reads one JSON object from the last stdout line. Failures, timeouts and non-finite values count as failed measurements.
- Keep the judge, holdout manifests and ledgers outside the proposing agent's write scope.
- An Octave result does not replace `gate.py verify` or the independent audit in this skill.
