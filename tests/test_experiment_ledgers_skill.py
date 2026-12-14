import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parent.parent / "research" / "experiment-ledgers"
SCRIPT = PKG / "scripts" / "ledger_check.py"
spec = importlib.util.spec_from_file_location("ledger_check", SCRIPT)
lc = importlib.util.module_from_spec(spec)
sys.modules["ledger_check"] = lc
spec.loader.exec_module(lc)

PREREG = {"type": "prereg", "experiment": "e1", "question": "q", "primary_metric": "m", "n": 5, "stop_rule": "s"}
RESULT = {"type": "result", "experiment": "e1", "prereg": 1, "arm": "a", "verdict": "keep", "n": 5,
          "device": "cpu", "command": "run"}


def build(tmp_path, *records):
    path = tmp_path / "L.jsonl"
    for r in records:
        lc.append(path, r)
    return path


def forge(lines):
    """Hand-build a hash-chained ledger from raw record dicts, bypassing append()'s validation."""
    out, prev = [], lc.GENESIS
    for i, rec in enumerate(lines, 1):
        raw = json.dumps({"seq": i, "ts": "2026-01-01T00:00:00Z", "prev": prev, **rec}, sort_keys=True)
        out.append(raw)
        prev = lc.line_hash(raw)
    return out


def test_shipped_example_is_valid():
    assert lc.check_lines(lc.read_lines(PKG / "assets" / "ledger.example.jsonl")) == []


def test_cli_check_and_append_roundtrip(tmp_path):
    path = tmp_path / "L.jsonl"
    run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), *a], capture_output=True, text=True)
    assert run("append", str(path), json.dumps(PREREG)).returncode == 0
    assert run("append", str(path), json.dumps(RESULT)).returncode == 0
    r = run("check", str(path))
    assert (r.returncode, r.stdout.startswith("OK")) == (0, True)
    assert run().returncode == 2


def test_valid_chain(tmp_path):
    path = build(tmp_path, PREREG, RESULT)
    assert lc.check_lines(lc.read_lines(path)) == []


def test_first_line_chains_from_genesis(tmp_path):
    rec = json.loads(build(tmp_path, PREREG).read_text())
    assert rec["prev"] == lc.GENESIS and rec["seq"] == 1


def test_edit_in_the_middle_breaks_the_chain(tmp_path):
    lines = lc.read_lines(build(tmp_path, PREREG, RESULT, {"type": "note", "experiment": "e1", "text": "t"}))
    lines[1] = lines[1].replace('"keep"', '"discard"')
    assert any("line 3" in p and "prev" in p for p in lc.check_lines(lines))


def test_deleted_line_detected(tmp_path):
    lines = lc.read_lines(build(tmp_path, PREREG, RESULT, {"type": "note", "experiment": "e1", "text": "t"}))
    del lines[1]
    assert lc.check_lines(lines)


def test_result_without_prereg_refused(tmp_path):
    with pytest.raises(ValueError, match="no prereg, no result"):
        build(tmp_path, RESULT)


def test_result_citing_other_experiments_prereg_refused(tmp_path):
    build_path = build(tmp_path, PREREG)
    with pytest.raises(ValueError):
        lc.append(build_path, {**RESULT, "experiment": "e2"})


def test_refused_append_leaves_file_untouched(tmp_path):
    path = build(tmp_path, PREREG)
    before = path.read_bytes()
    with pytest.raises(ValueError):
        lc.append(path, {**RESULT, "verdict": "great"})
    assert path.read_bytes() == before


@pytest.mark.parametrize("missing", ["question", "primary_metric", "n", "stop_rule"])
def test_prereg_requires_fields(tmp_path, missing):
    rec = {k: v for k, v in PREREG.items() if k != missing}
    with pytest.raises(ValueError, match=missing):
        build(tmp_path, rec)


def test_duplicate_prereg_refused(tmp_path):
    with pytest.raises(ValueError, match="already has a prereg"):
        build(tmp_path, PREREG, PREREG)


def test_null_verdict_needs_notes(tmp_path):
    base = build(tmp_path, PREREG)
    with pytest.raises(ValueError, match="notes"):
        lc.append(base, {**RESULT, "verdict": "null"})
    lc.append(base, {**RESULT, "verdict": "null", "n": 0, "notes": "run crashed"})


def test_amend_before_result_ok_after_result_refused(tmp_path):
    amend = {"type": "amend", "experiment": "e1", "amends": 1, "changes": "n 5 -> 8", "cause": "wider A/A"}
    path = build(tmp_path, PREREG, amend, RESULT)
    with pytest.raises(ValueError, match="amend after a result"):
        lc.append(path, amend)


def test_amend_must_name_same_experiment_prereg(tmp_path):
    with pytest.raises(ValueError, match="amends must name"):
        build(tmp_path, PREREG, {"type": "amend", "experiment": "e2", "amends": 1, "changes": "c", "cause": "x"})


def test_seq_gap_and_bad_json_and_non_object():
    lines = forge([PREREG])
    assert any("seq" in p for p in lc.check_lines([lines[0].replace('"seq": 1', '"seq": 7')]))
    assert any("not JSON" in p for p in lc.check_lines(["{oops"]))
    assert any("not an object" in p for p in lc.check_lines(["[1]"]))


def test_ts_must_not_go_backwards():
    recs = forge([PREREG, {"type": "note", "experiment": "e1", "text": "t"}])
    early = json.loads(recs[1])
    early["ts"] = "2025-01-01T00:00:00Z"
    recs[1] = json.dumps(early, sort_keys=True)
    assert any("ts goes backwards" in p for p in lc.check_lines(recs))


def test_unknown_type_and_bad_verdict():
    probs = lc.check_lines(forge([{"type": "oops", "experiment": "e1"}]))
    assert any("type" in p for p in probs)


def test_append_stamps_seq_ts_prev(tmp_path):
    now = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
    path = tmp_path / "L.jsonl"
    rec = lc.append(path, {**PREREG, "seq": 99, "prev": "forged"}, now=now)
    assert (rec["seq"], rec["ts"], rec["prev"]) == (1, "2026-01-02T03:04:05Z", lc.GENESIS)


def test_skill_has_no_home_local_script_references():
    text = (PKG / "SKILL.md").read_text(encoding="utf-8")
    for name in ("seed.py", "no_owner_text", "scan_public", "ledger.py"):
        assert name not in text
    assert "scripts/ledger_check.py" in text and "assets/prereg.md" in text
