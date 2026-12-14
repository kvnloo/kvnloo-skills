"""Subprocess CLI tests for the inference-opt receipt verifier (synthetic fixtures, stdlib only)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent / "software-development" / "inference-opt"
GATE = PKG / "scripts" / "gate.py"
ZERO_PIN = "0" * 64


def run_gate(*args: str) -> tuple[int, dict, str]:
    proc = subprocess.run(
        [sys.executable, "-I", str(GATE), *args],
        capture_output=True,
        text=True,
        timeout=60,
    )
    return proc.returncode, json.loads(proc.stdout), proc.stdout


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_synthetic_run(
    run_dir: Path,
    *,
    direction: str = "higher",
    blocks: int = 12,
    effect: float = 1.05,
    null_tolerance: float = 1.02,
    no_regression_floor: float = 0.97,
    peak_cap_bytes: int = 2_000_000_000,
    exact_required: bool = False,
) -> tuple[dict, str, str]:
    """Create a complete synthetic artifact tree and prereg.json (unscored)."""
    (run_dir / "weights").mkdir(parents=True, exist_ok=True)
    shard_bytes = b"synthetic-weight-shard-v1"
    tok_bytes = b'{"synthetic": true}\n'
    corpus_bytes = b'{"id": "h1"}\n{"id": "h2"}\n'
    (run_dir / "weights" / "shard-00001.bin").write_bytes(shard_bytes)
    (run_dir / "tokenizer.json").write_bytes(tok_bytes)
    (run_dir / "corpus.jsonl").write_bytes(corpus_bytes)

    ref_sha = sha_bytes(b"synthetic-reference-code")
    cand_sha = sha_bytes(b"synthetic-candidate-code")
    prereg = {
        "schema_version": 1,
        "template": False,
        "experiment_id": "synthetic-exp-001",
        "base_revision": "1111111",
        "candidate_revision": "2222222",
        "reference_artifact_sha256": ref_sha,
        "candidate_artifact_sha256": cand_sha,
        "skill_digest": sha_bytes(b"synthetic-skill-digest"),
        "harness_digest": sha_bytes(b"synthetic-harness-digest"),
        "commands": ["pytest tests/test_model.py -q"],
        "weights": [{"path": "weights/shard-00001.bin", "sha256": sha_bytes(shard_bytes)}],
        "tokenizer": {"path": "tokenizer.json", "sha256": sha_bytes(tok_bytes)},
        "corpus": {"path": "corpus.jsonl", "sha256": sha_bytes(corpus_bytes)},
        "pilot_ids": ["p1", "p2"],
        "holdout_ids": ["h1", "h2"],
        "device": "synthetic-gpu-0",
        "runtime": "synthetic-runtime 1.0",
        "sync": "explicit-device-sync",
        "primary_cell": "fp16_b8_unsorted",
        "cells": [
            {"id": "fp16_b8_unsorted", "dtype": "fp16", "batch": 8, "ablation": "unsorted"},
            {"id": "fp32_b1_unsorted", "dtype": "fp32", "batch": 1, "ablation": "unsorted"},
        ],
        "block_seeds": list(range(1, blocks + 1)),
        "blocks": blocks,
        "warmups": 3,
        "work_units": 1000,
        "direction": direction,
        "effect": effect,
        "alpha": 0.05,
        "null_tolerance": null_tolerance,
        "no_regression_floor": no_regression_floor,
        "peak_cap_bytes": peak_cap_bytes,
        "parity": {
            "fp16": {"min_cosine": 0.9995, "max_abs_error": 0.001},
            "fp32": {"min_cosine": 0.999999, "max_abs_error": 1e-6},
        },
        "exact_required": exact_required,
        "required_tests": ["test_parity", "test_fallback"],
    }
    (run_dir / "prereg.json").write_text(json.dumps(prereg, indent=2) + "\n", encoding="utf-8")
    wd = sha_bytes(f"weights/shard-00001.bin:{sha_bytes(shard_bytes)}".encode())
    return prereg, wd, cand_sha


def write_valid_receipts(
    run_dir: Path,
    prereg: dict,
    pin: str,
    wd: str,
    *,
    primary_ratio: float = 1.25,
    safety_ratio: float = 1.00,
    aa_ratio: float = 1.005,
    peak_bytes: int = 500_000_000,
    parity_overrides: dict | None = None,
    timing_mutator=None,
    tests_overrides: dict | None = None,
) -> None:
    """Write complete synthetic parity.jsonl, timing.jsonl, and tests.json."""
    parity_rows = []
    for cell in prereg["cells"]:
        for idx, hid in enumerate(prereg["holdout_ids"]):
            is_fp32 = cell["dtype"] == "fp32"
            ref_h = sha_bytes(f"ref-{cell['id']}-{hid}".encode())
            cand_h = ref_h if is_fp32 else sha_bytes(f"cand-{cell['id']}-{hid}".encode())
            row = {
                "pin": pin,
                "cell": cell["id"],
                "sample": f"s{idx}",
                "input_id": hid,
                "shape": [8, 128],
                "dtype": cell["dtype"],
                "weights_digest": wd,
                "code_sha256": prereg["candidate_artifact_sha256"],
                "ref_norm": 1.0,
                "cand_norm": 1.0,
                "cosine": 1.0 if is_fp32 else 0.9998,
                "max_abs_error": 0.0 if is_fp32 else 0.0002,
                "ref_sha256": ref_h,
                "cand_sha256": cand_h,
                "exact_claim": is_fp32,
            }
            if parity_overrides:
                row.update(parity_overrides(cell["id"], idx, row))
            parity_rows.append(row)
    (run_dir / "parity.jsonl").write_text(
        "\n".join(json.dumps(r) for r in parity_rows) + "\n", encoding="utf-8"
    )

    labels = ("A", "B", "B", "A")
    t_ns = 1_000_000_000
    seq = 0
    timing_rows = []
    for cell in prereg["cells"]:
        cid = cell["id"]
        is_primary = cid == prereg["primary_cell"]
        for phase in ("aa", "ab"):
            ratio = aa_ratio if phase == "aa" else (primary_ratio if is_primary else safety_ratio)
            for b in range(prereg["blocks"]):
                inp_digest = sha_bytes(f"inp-{cid}-{phase}-{b}".encode())
                seed = prereg["block_seeds"][b]
                for slot, lab in enumerate(labels):
                    seq += 1
                    runs_cand = phase == "ab" and lab == "B"
                    base_warm = 21_000_000
                    warm = int(round(base_warm / ratio)) if lab == "B" else base_warm
                    cold = 2_000_000
                    start = t_ns
                    end = start + cold + warm + 500_000
                    t_ns = end + 100_000
                    timing_rows.append({
                        "pin": pin,
                        "cell": cid,
                        "phase": phase,
                        "block": b,
                        "slot": slot,
                        "label": lab,
                        "artifact_sha256": (
                            prereg["candidate_artifact_sha256"]
                            if runs_cand
                            else prereg["reference_artifact_sha256"]
                        ),
                        "weights_digest": wd,
                        "seed": seed,
                        "input_digest": inp_digest,
                        "work_units": prereg["work_units"],
                        "clock_id": "monotonic-0",
                        "device_id": prereg["device"],
                        "process_id": f"proc-{seq}",
                        "cache_id": f"cache-{seq}",
                        "start_ns": start,
                        "end_ns": end,
                        "cold_ns": cold,
                        "warmups": prereg["warmups"],
                        "warm_ns": warm,
                        "peak_bytes": peak_bytes,
                        "ok": True,
                    })
    if timing_mutator:
        timing_rows = timing_mutator(timing_rows)
    (run_dir / "timing.jsonl").write_text(
        "\n".join(json.dumps(r) for r in timing_rows) + "\n", encoding="utf-8"
    )

    log_bytes = b"2 passed in 0.12s\n"
    (run_dir / "pytest.log").write_bytes(log_bytes)
    tests_doc = {
        "pin": pin,
        "command": prereg["commands"][0],
        "revision": prereg["candidate_revision"],
        "required_cases": prereg["required_tests"],
        "exit": 0,
        "passed": 2,
        "failed": 0,
        "skipped": 0,
        "passed_cases": ["test_parity", "test_fallback"],
        "log_path": "pytest.log",
        "log_sha256": sha_bytes(log_bytes),
    }
    if tests_overrides:
        tests_doc.update(tests_overrides)
    (run_dir / "tests.json").write_text(json.dumps(tests_doc, indent=2) + "\n", encoding="utf-8")


def freeze_run(run_dir: Path, **kw):
    prereg, wd, cand_sha = build_synthetic_run(run_dir, **kw)
    rc, out, _ = run_gate("freeze", str(run_dir))
    assert rc == 0 and out["verdict"] == "FROZEN"
    return prereg, out["pin"], wd, cand_sha


# ------------------------------------------------------------ basic checks
def test_template_prereg_is_rejected(tmp_path):
    shutil.copy(PKG / "assets" / "prereg.json", tmp_path / "prereg.json")
    rc, result, _ = run_gate("freeze", str(tmp_path))
    assert rc == 2
    assert result["stage"] == "freeze"
    assert result["verdict"] == "INVALID"
    assert "TEMPLATE_NOT_FILLED" in result["reasons"]
    assert not (tmp_path / "frozen.json").exists()


def test_missing_frozen_manifest_is_invalid(tmp_path):
    for stage in ("check-parity", "check-abba", "verify"):
        rc, result, _ = run_gate(stage, str(tmp_path), "--pin", ZERO_PIN)
        assert rc == 2, stage
        assert result["verdict"] == "INVALID"
        assert "MISSING_FILE" in result["reasons"]


def test_output_is_deterministic(tmp_path):
    first = run_gate("verify", str(tmp_path), "--pin", ZERO_PIN)
    second = run_gate("verify", str(tmp_path), "--pin", ZERO_PIN)
    assert first == second
    assert list(first[1]) == sorted(first[1])


def test_malformed_pin_is_rejected(tmp_path):
    rc, result, _ = run_gate("verify", str(tmp_path), "--pin", "not-a-pin")
    assert rc == 2
    assert "BAD_PIN" in result["reasons"]


def test_stdlib_only():
    stdlib = set(sys.stdlib_module_names)
    src = GATE.read_text(encoding="utf-8")
    mods = set(re.findall(r"^(?:from|import) ([a-z_]+)", src, re.M))
    assert mods <= stdlib | {"__future__"}, mods - stdlib


# ------------------------------------------------------------ positive E2E
def test_full_positive_end_to_end_higher_and_lower(tmp_path):
    for direction in ("higher", "lower"):
        run_dir = tmp_path / direction
        run_dir.mkdir()
        prereg, pin, wd, _ = freeze_run(run_dir, direction=direction)
        write_valid_receipts(run_dir, prereg, pin, wd)

        rc, par, _ = run_gate("check-parity", str(run_dir), "--pin", pin)
        assert rc == 0 and par["verdict"] == "PARITY_OK"

        rc, abba, _ = run_gate("check-abba", str(run_dir), "--pin", pin)
        assert rc == 0 and abba["verdict"] == "ABBA_OK"

        rc, ver, _ = run_gate("verify", str(run_dir), "--pin", pin)
        assert rc == 0 and ver["verdict"] == "KEEP" and ver["reasons"] == []
        assert (run_dir / "report.md").is_file()
        assert (run_dir / f"result-{pin[:12]}.json").is_file()

        # Idempotent repeat verify appends no duplicate decision row.
        rc2, ver2, _ = run_gate("verify", str(run_dir), "--pin", pin)
        assert rc2 == 0 and ver2 == ver
        tsv_lines = (run_dir / "decision.tsv").read_text(encoding="utf-8").splitlines()
        assert len(tsv_lines) == 2
        assert tsv_lines[1].startswith(f"{pin}\tsynthetic-exp-001\tKEEP\t-")


# ------------------------------------------------------- adversarial negatives
def test_edited_prereg_or_resealed_manifest_fails_original_pin(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path)
    write_valid_receipts(tmp_path, prereg, pin, wd)

    # Edit threshold in prereg without updating frozen.json -> PREREG_CHANGED.
    tampered = dict(prereg, effect=1.01)
    (tmp_path / "prereg.json").write_text(json.dumps(tampered), encoding="utf-8")
    rc, res, _ = run_gate("verify", str(tmp_path), "--pin", pin)
    assert rc == 2 and "PREREG_CHANGED" in res["reasons"]

    # Also reseal frozen.json to match tampered prereg -> external pin still catches PIN_MISMATCH.
    frozen = json.loads((tmp_path / "frozen.json").read_text(encoding="utf-8"))
    frozen["prereg_sha256"] = sha_bytes((tmp_path / "prereg.json").read_bytes())
    (tmp_path / "frozen.json").write_text(json.dumps(frozen, sort_keys=True), encoding="utf-8")
    rc, res, _ = run_gate("verify", str(tmp_path), "--pin", pin)
    assert rc == 2 and "PIN_MISMATCH" in res["reasons"]


def test_missing_or_drifted_weight_shard_fails(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path)
    write_valid_receipts(tmp_path, prereg, pin, wd)
    shard = tmp_path / "weights" / "shard-00001.bin"
    shard.write_bytes(b"mutated-shard-bytes")
    rc, res, _ = run_gate("check-parity", str(tmp_path), "--pin", pin)
    assert rc == 2 and "ARTIFACT_DRIFT" in res["reasons"]

    shard.unlink()
    rc, res, _ = run_gate("check-parity", str(tmp_path), "--pin", pin)
    assert rc == 2 and "MISSING_FILE" in res["reasons"]


def test_symlink_path_escape_fails(tmp_path):
    outside = tmp_path / "outside.bin"
    outside.write_bytes(b"secret-outside")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    prereg, _, _ = build_synthetic_run(run_dir)
    shard = run_dir / "weights" / "shard-00001.bin"
    shard.unlink()
    os.symlink(outside, shard)
    prereg["weights"][0]["sha256"] = sha_bytes(b"secret-outside")
    (run_dir / "prereg.json").write_text(json.dumps(prereg), encoding="utf-8")
    rc, res, _ = run_gate("freeze", str(run_dir))
    assert rc == 2 and "PATH_ESCAPE" in res["reasons"]


def test_nan_and_duplicate_json_key_fail(tmp_path):
    (tmp_path / "prereg.json").write_text('{"schema_version": 1, "x": NaN}', encoding="utf-8")
    rc, res, _ = run_gate("freeze", str(tmp_path))
    assert rc == 2 and "NON_FINITE_JSON" in res["reasons"]

    (tmp_path / "prereg.json").write_text('{"schema_version": 1, "schema_version": 1}', encoding="utf-8")
    rc, res, _ = run_gate("freeze", str(tmp_path))
    assert rc == 2 and "DUPLICATE_JSON_KEY" in res["reasons"]


def test_overlapping_and_swapped_slots_fail(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path)

    def overlap(rows):
        rows[5]["start_ns"] = rows[4]["end_ns"] - 1
        return rows

    write_valid_receipts(tmp_path, prereg, pin, wd, timing_mutator=overlap)
    rc, res, _ = run_gate("check-abba", str(tmp_path), "--pin", pin)
    assert rc == 2 and "OVERLAP_OR_OUT_OF_ORDER" in res["reasons"]

    def swap_slots(rows):
        rows[1]["slot"], rows[2]["slot"] = 2, 1
        return rows

    write_valid_receipts(tmp_path, prereg, pin, wd, timing_mutator=swap_slots)
    rc, res, _ = run_gate("check-abba", str(tmp_path), "--pin", pin)
    assert rc == 2 and "SLOT_ORDER" in res["reasons"]


def test_bad_aa_returns_inconclusive(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path)
    write_valid_receipts(tmp_path, prereg, pin, wd, aa_ratio=1.04)
    rc, res, _ = run_gate("verify", str(tmp_path), "--pin", pin)
    assert rc == 3 and res["verdict"] == "INCONCLUSIVE"
    assert "AA_OUTSIDE_NOISE_BAND" in res["reasons"]


def test_reused_process_and_cache_fail(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path)

    def dup_proc(rows):
        rows[1]["process_id"] = rows[0]["process_id"]
        return rows

    write_valid_receipts(tmp_path, prereg, pin, wd, timing_mutator=dup_proc)
    rc, res, _ = run_gate("check-abba", str(tmp_path), "--pin", pin)
    assert rc == 2 and "REUSED_PROCESS" in res["reasons"]

    def dup_cache(rows):
        rows[1]["cache_id"] = rows[0]["cache_id"]
        return rows

    write_valid_receipts(tmp_path, prereg, pin, wd, timing_mutator=dup_cache)
    rc, res, _ = run_gate("check-abba", str(tmp_path), "--pin", pin)
    assert rc == 2 and "REUSED_CACHE" in res["reasons"]


def test_missing_cold_or_warm_consumer_timing_and_insufficient_blocks_fail(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path)

    def zero_cold(rows):
        rows[0]["cold_ns"] = 0
        return rows

    write_valid_receipts(tmp_path, prereg, pin, wd, timing_mutator=zero_cold)
    rc, res, _ = run_gate("check-abba", str(tmp_path), "--pin", pin)
    assert rc == 2 and "MISSING_CONSUMER_TIMING" in res["reasons"]

    def drop_last(rows):
        return rows[:-1]

    write_valid_receipts(tmp_path, prereg, pin, wd, timing_mutator=drop_last)
    rc, res, _ = run_gate("check-abba", str(tmp_path), "--pin", pin)
    assert rc == 2 and "INSUFFICIENT_BLOCKS" in res["reasons"]


def test_effect_ties_are_inconclusive(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path, effect=1.05)
    # Ratio equal to exact effect 1.05 -> ties count conservatively against improvement.
    write_valid_receipts(tmp_path, prereg, pin, wd, primary_ratio=1.05)
    rc, res, _ = run_gate("verify", str(tmp_path), "--pin", pin)
    assert rc == 3 and res["verdict"] == "INCONCLUSIVE"
    assert "PRIMARY_NOT_PROVEN" in res["reasons"]


def test_regressed_secondary_and_peak_memory_reject(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path, no_regression_floor=0.97)
    write_valid_receipts(tmp_path, prereg, pin, wd, primary_ratio=1.30, safety_ratio=0.88)
    rc, res, _ = run_gate("verify", str(tmp_path), "--pin", pin)
    assert rc == 1 and res["verdict"] == "REJECT"
    assert "SAFETY_REGRESSION" in res["reasons"]

    # Peak memory over cap rejects even when primary and safety speedups pass.
    run2 = tmp_path / "mem"
    run2.mkdir()
    prereg2, pin2, wd2, _ = freeze_run(run2, peak_cap_bytes=100_000_000)
    write_valid_receipts(run2, prereg2, pin2, wd2, peak_bytes=200_000_000)
    rc, res, _ = run_gate("verify", str(run2), "--pin", pin2)
    assert rc == 1 and res["verdict"] == "REJECT"
    assert "PEAK_MEMORY_OVER_CAP" in res["reasons"]


def test_hard_failure_is_not_masked_by_aa_uncertainty(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path)
    write_valid_receipts(tmp_path, prereg, pin, wd, aa_ratio=1.04, safety_ratio=0.88)
    rc, res, _ = run_gate("verify", str(tmp_path), "--pin", pin)
    assert rc == 1 and res["verdict"] == "REJECT"
    assert "SAFETY_REGRESSION" in res["reasons"]
    assert "AA_OUTSIDE_NOISE_BAND" in res["reasons"]


def test_rounded_exact_lie_rejects(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path)

    def lie(cid, idx, row):
        if cid == "fp16_b8_unsorted" and idx == 0:
            return {"cosine": 1.0, "max_abs_error": 1e-7, "exact_claim": True}
        return {}

    write_valid_receipts(tmp_path, prereg, pin, wd, parity_overrides=lie)
    rc, res, _ = run_gate("check-parity", str(tmp_path), "--pin", pin)
    assert rc == 1 and res["verdict"] == "REJECT"
    assert "FALSE_EXACT_CLAIM" in res["reasons"]


def test_skipped_or_missing_required_tests_reject(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path)
    write_valid_receipts(tmp_path, prereg, pin, wd, tests_overrides={"skipped": 1})
    rc, res, _ = run_gate("verify", str(tmp_path), "--pin", pin)
    assert rc == 1 and res["verdict"] == "REJECT"
    assert "TESTS_SKIPPED" in res["reasons"]

    run2 = tmp_path / "missing_case"
    run2.mkdir()
    prereg2, pin2, wd2, _ = freeze_run(run2)
    write_valid_receipts(
        run2,
        prereg2,
        pin2,
        wd2,
        tests_overrides={"passed": 1, "passed_cases": ["test_parity"]},
    )
    rc, res, _ = run_gate("verify", str(run2), "--pin", pin2)
    assert rc == 1 and res["verdict"] == "REJECT"
    assert "REQUIRED_TEST_NOT_PASSED" in res["reasons"]


def test_stale_prior_success_conflict_preserves_original_result(tmp_path):
    prereg, pin, wd, _ = freeze_run(tmp_path)
    write_valid_receipts(tmp_path, prereg, pin, wd)
    rc, res, _ = run_gate("verify", str(tmp_path), "--pin", pin)
    assert rc == 0 and res["verdict"] == "KEEP"
    res_file = tmp_path / f"result-{pin[:12]}.json"
    original_bytes = res_file.read_bytes()

    # Mutate receipts after prior KEEP -> must fail DECISION_CONFLICT and not clobber result file.
    write_valid_receipts(tmp_path, prereg, pin, wd, safety_ratio=0.85)
    rc, res2, _ = run_gate("verify", str(tmp_path), "--pin", pin)
    assert rc == 2 and res2["verdict"] == "INVALID"
    assert "DECISION_CONFLICT" in res2["reasons"]
    assert res_file.read_bytes() == original_bytes
