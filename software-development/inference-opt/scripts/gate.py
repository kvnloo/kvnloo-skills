#!/usr/bin/env python3
"""Receipt verifier for inference-speedup experiments (MIT, stdlib only).

This is not a tuner or a benchmark runner. It reads receipts that a harness
wrote and decides whether they satisfy a frozen preregistration.

    gate.py freeze RUN
    gate.py check-parity RUN --pin SHA256
    gate.py check-abba RUN --pin SHA256
    gate.py verify RUN --pin SHA256

Exit codes: 0 stage passed (KEEP for verify), 1 REJECT, 2 invalid / missing /
tampered evidence or usage, 3 INCONCLUSIVE. Output is one deterministic JSON
object. A stage pass is never final approval; audit approval is a separate
human step.

Custody: `freeze` prints the SHA-256 of RUN/frozen.json. Record that pin
somewhere the harness cannot write (reviewer note, protected CI input) before
scoring. A local hash cannot prove timing, data provenance or independent
review: whoever can replace both the pin and all evidence can fabricate a run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import statistics
import sys
from pathlib import Path

VERSION = "gate/1"
PHASES = ("aa", "ab")
LABELS = ("A", "B", "B", "A")
HEX = set("0123456789abcdef")
OK, REJECT, INVALID, INCONCLUSIVE = 0, 1, 2, 3
PREREG_KEYS = {
    "schema_version", "template", "experiment_id", "base_revision",
    "candidate_revision", "reference_artifact_sha256",
    "candidate_artifact_sha256", "skill_digest", "harness_digest", "commands",
    "weights", "tokenizer", "corpus", "pilot_ids", "holdout_ids", "device",
    "runtime", "sync", "primary_cell", "cells", "block_seeds", "blocks",
    "warmups", "work_units", "direction", "effect", "alpha", "null_tolerance",
    "no_regression_floor", "peak_cap_bytes", "parity", "exact_required",
    "required_tests",
}
SLOT_KEYS = {
    "pin", "cell", "phase", "block", "slot", "label", "artifact_sha256",
    "weights_digest", "seed", "input_digest", "work_units", "clock_id",
    "device_id", "process_id", "cache_id", "start_ns", "end_ns", "cold_ns",
    "warmups", "warm_ns", "peak_bytes", "ok",
}
PARITY_KEYS = {
    "pin", "cell", "sample", "input_id", "shape", "dtype", "weights_digest",
    "code_sha256", "ref_norm", "cand_norm", "cosine", "max_abs_error",
    "ref_sha256", "cand_sha256", "exact_claim",
}
TESTS_KEYS = {
    "pin", "command", "revision", "required_cases", "exit", "passed",
    "failed", "skipped", "passed_cases", "log_path", "log_sha256",
}


class Invalid(Exception):
    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code, self.detail = code, detail


# ---------------------------------------------------------------- strict io
def _no_const(name):
    raise Invalid("NON_FINITE_JSON", name)


def _no_dupes(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise Invalid("DUPLICATE_JSON_KEY", key)
        out[key] = value
    return out


def parse_json(raw: bytes, what: str):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_no_dupes,
                          parse_constant=_no_const)
    except Invalid:
        raise
    except (ValueError, UnicodeDecodeError) as exc:
        raise Invalid("BAD_JSON", f"{what}: {exc}") from None


def read_bytes(path: Path, what: str) -> bytes:
    try:
        return path.read_bytes()
    except OSError:
        raise Invalid("MISSING_FILE", what) from None


def read_jsonl(path: Path, what: str) -> list[dict]:
    try:
        text = read_bytes(path, what).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Invalid("BAD_UTF8", f"{what}: {exc}") from None
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    rows = []
    for i, line in enumerate(lines, 1):
        if not line.strip():
            raise Invalid("BLANK_LINE", f"{what}:{i}")
        row = parse_json(line.encode(), f"{what}:{i}")
        if not isinstance(row, dict):
            raise Invalid("BAD_ROW", f"{what}:{i}")
        rows.append(row)
    if not rows:
        raise Invalid("EMPTY_RECEIPTS", what)
    return rows


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    try:
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        raise Invalid("MISSING_FILE", path.name) from None
    return h.hexdigest()


def is_hex(v) -> bool:
    return isinstance(v, str) and len(v) == 64 and set(v) <= HEX


def is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def is_str(v) -> bool:
    return isinstance(v, str) and v.strip() != "" and not v.startswith("REPLACE")


def need(cond, code, detail=""):
    if not cond:
        raise Invalid(code, str(detail))


def exact_keys(obj, keys, what):
    need(isinstance(obj, dict), "BAD_TYPE", what)
    need(set(obj) == keys, "BAD_FIELDS",
         f"{what}: missing={sorted(keys - set(obj))} extra={sorted(set(obj) - keys)}")


def rel_inside(root: Path, rel: str) -> Path:
    need(is_str(rel), "BAD_PATH", rel)
    p = Path(rel)
    need(not p.is_absolute() and ".." not in p.parts, "PATH_ESCAPE", rel)
    root_res = root.resolve()
    target = root / p
    resolved = target.resolve()
    need(resolved == root_res or root_res in resolved.parents, "PATH_ESCAPE", rel)
    return target


# ------------------------------------------------------------- statistics
def interval_rank(n: int, alpha: float) -> int:
    """Largest k with 2*P(Bin(n,.5) <= k-1) <= alpha; interval is x[k-1], x[n-k]."""
    best = 0
    for k in range(1, n // 2 + 1):
        if 2 * sum(math.comb(n, i) for i in range(k)) / 2 ** n <= alpha:
            best = k
    return best


def coverage(n: int, k: int) -> float:
    return 1 - 2 * sum(math.comb(n, i) for i in range(k)) / 2 ** n


def sign_p(n: int, wins: int) -> float:
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(wins, n + 1)) / 2 ** n)


def r9(x: float) -> float:
    return round(x, 9)


# ----------------------------------------------------------------- prereg
def check_hashed(obj, what):
    exact_keys(obj, {"path", "sha256"}, what)
    need(is_str(obj["path"]) and is_hex(obj["sha256"]), "BAD_PREREG", what)


def parse_prereg(raw: bytes) -> dict:
    p = parse_json(raw, "prereg.json")
    exact_keys(p, PREREG_KEYS, "prereg")
    need(p["schema_version"] == 1, "UNSUPPORTED_VERSION")
    need(p["template"] is False, "TEMPLATE_NOT_FILLED")
    for k in ("experiment_id", "base_revision", "candidate_revision", "device",
              "runtime", "sync", "primary_cell"):
        need(is_str(p[k]), "BAD_PREREG", k)
    for k in ("reference_artifact_sha256", "candidate_artifact_sha256",
              "skill_digest", "harness_digest"):
        need(is_hex(p[k]), "BAD_PREREG", k)
    need(p["reference_artifact_sha256"] != p["candidate_artifact_sha256"],
         "BAD_PREREG", "reference equals candidate")
    for k in ("commands", "required_tests", "pilot_ids", "holdout_ids"):
        need(isinstance(p[k], list) and p[k] and all(is_str(x) for x in p[k])
             and len(set(p[k])) == len(p[k]), "BAD_PREREG", k)
    need(not set(p["pilot_ids"]) & set(p["holdout_ids"]), "PILOT_IN_HOLDOUT")
    need(isinstance(p["weights"], list) and p["weights"], "BAD_PREREG", "weights")
    for w in p["weights"]:
        check_hashed(w, "weights[]")
    need(len({w["path"] for w in p["weights"]}) == len(p["weights"]), "BAD_PREREG", "dup shard")
    check_hashed(p["tokenizer"], "tokenizer")
    check_hashed(p["corpus"], "corpus")
    need(isinstance(p["cells"], list) and p["cells"], "BAD_PREREG", "cells")
    ids, combos = set(), set()
    for c in p["cells"]:
        exact_keys(c, {"id", "dtype", "batch", "ablation"}, "cell")
        need(is_str(c["id"]) and is_str(c["dtype"]) and is_str(c["ablation"])
             and is_int(c["batch"]) and c["batch"] > 0, "BAD_PREREG", "cell")
        ids.add(c["id"])
        combos.add((c["dtype"], c["batch"], c["ablation"]))
    need(len(ids) == len(p["cells"]) == len(combos), "DUPLICATE_CELL")
    need(p["primary_cell"] in ids, "BAD_PREREG", "primary_cell")
    need(is_int(p["blocks"]) and p["blocks"] >= 6, "BAD_PREREG", "blocks")
    need(isinstance(p["block_seeds"], list) and len(p["block_seeds"]) == p["blocks"]
         and all(is_int(s) for s in p["block_seeds"])
         and len(set(p["block_seeds"])) == p["blocks"], "BAD_PREREG", "block_seeds")
    need(is_int(p["warmups"]) and p["warmups"] >= 0, "BAD_PREREG", "warmups")
    need(is_int(p["work_units"]) and p["work_units"] > 0, "BAD_PREREG", "work_units")
    need(p["direction"] in ("higher", "lower"), "BAD_PREREG", "direction")
    for k in ("effect", "alpha", "null_tolerance", "no_regression_floor"):
        need(is_num(p[k]), "BAD_PREREG", k)
    need(p["effect"] > 1 and 1 < p["null_tolerance"] < p["effect"], "BAD_PREREG", "effect/tolerance")
    need(0 < p["no_regression_floor"] <= 1, "BAD_PREREG", "no_regression_floor")
    need(0 < p["alpha"] < 0.5, "BAD_PREREG", "alpha")
    need(interval_rank(p["blocks"], p["alpha"]) >= 1, "UNSUPPORTED_BLOCKS_ALPHA")
    need(is_int(p["peak_cap_bytes"]) and p["peak_cap_bytes"] > 0, "BAD_PREREG", "peak_cap_bytes")
    need(isinstance(p["exact_required"], bool), "BAD_PREREG", "exact_required")
    need(isinstance(p["parity"], dict), "BAD_PREREG", "parity")
    for dtype in {c["dtype"] for c in p["cells"]}:
        spec = p["parity"].get(dtype)
        need(isinstance(spec, dict), "BAD_PREREG", f"parity[{dtype}]")
        exact_keys(spec, {"min_cosine", "max_abs_error"}, f"parity[{dtype}]")
        need(is_num(spec["min_cosine"]) and 0 < spec["min_cosine"] <= 1
             and is_num(spec["max_abs_error"]) and spec["max_abs_error"] >= 0,
             "BAD_PREREG", f"parity[{dtype}]")
    need(set(p["parity"]) == {c["dtype"] for c in p["cells"]}, "BAD_PREREG", "parity dtypes")
    return p


def hash_inputs(run: Path, p: dict) -> dict:
    out = {}
    for group, items in (("weights", p["weights"]), ("tokenizer", [p["tokenizer"]]),
                         ("corpus", [p["corpus"]])):
        for item in items:
            path = rel_inside(run, item["path"])
            need(path.is_file(), "MISSING_FILE", item["path"])
            got = sha_file(path)
            need(got == item["sha256"], "ARTIFACT_DRIFT", item["path"])
            out[f"{group}:{item['path']}"] = got
    return dict(sorted(out.items()))


def weights_digest(p: dict) -> str:
    return sha("\n".join(f"{w['path']}:{w['sha256']}"
                         for w in sorted(p["weights"], key=lambda w: w["path"])).encode())


# ----------------------------------------------------------------- freeze
SCORED = ("parity.jsonl", "timing.jsonl", "tests.json", "report.md")


def cmd_freeze(run: Path):
    raw = read_bytes(run / "prereg.json", "prereg.json")
    p = parse_prereg(raw)
    stale = [n for n in SCORED if (run / n).exists()]
    stale += [x.name for x in run.glob("result-*.json")]
    need(not stale, "SCORED_RECEIPTS_EXIST", sorted(stale))
    manifest = {
        "environment": {"machine": platform.machine(), "python": platform.python_version(),
                       "system": platform.system()},
        "files": hash_inputs(run, p),
        "harness_digest": p["harness_digest"],
        "pilot_ids": sorted(p["pilot_ids"]),
        "prereg_sha256": sha(raw),
        "skill_digest": p["skill_digest"],
        "verifier": VERSION,
    }
    data = (json.dumps(manifest, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    try:
        fd = os.open(run / "frozen.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        raise Invalid("ALREADY_FROZEN") from None
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
    return {"stage": "freeze", "pin": sha(data), "verdict": "FROZEN", "reasons": [],
            "cells": [], "receipts": {"frozen.json": sha(data), "prereg.json": sha(raw)}}


def load_frozen(run: Path, pin: str):
    need(is_hex(pin), "BAD_PIN")
    data = read_bytes(run / "frozen.json", "frozen.json")
    need(sha(data) == pin, "PIN_MISMATCH")
    manifest = parse_json(data, "frozen.json")
    need(isinstance(manifest, dict) and manifest.get("verifier") == VERSION, "BAD_FROZEN")
    raw = read_bytes(run / "prereg.json", "prereg.json")
    need(sha(raw) == manifest.get("prereg_sha256"), "PREREG_CHANGED")
    p = parse_prereg(raw)
    need(hash_inputs(run, p) == manifest.get("files"), "ARTIFACT_DRIFT")
    need(p["harness_digest"] == manifest.get("harness_digest")
         and p["skill_digest"] == manifest.get("skill_digest"), "PREREG_CHANGED")
    return p, manifest, raw


# ----------------------------------------------------------------- parity
def check_parity(run: Path, p: dict, pin: str) -> dict:
    rows = read_jsonl(run / "parity.jsonl", "parity.jsonl")
    wd, cells = weights_digest(p), {c["id"]: c for c in p["cells"]}
    seen, per = set(), {c: [] for c in cells}
    for r in rows:
        exact_keys(r, PARITY_KEYS, "parity row")
        need(r["pin"] == pin, "PIN_MISSING_ON_RECEIPT")
        need(r["cell"] in cells, "UNKNOWN_CELL", r["cell"])
        key = (r["cell"], r["sample"])
        need(key not in seen, "DUPLICATE_ROW", key)
        seen.add(key)
        need(is_str(r["sample"]) and r["input_id"] in p["holdout_ids"], "BAD_INPUT_ID", r["input_id"])
        need(r["dtype"] == cells[r["cell"]]["dtype"], "DTYPE_MISMATCH")
        need(r["weights_digest"] == wd, "WEIGHTS_MISMATCH")
        need(r["code_sha256"] == p["candidate_artifact_sha256"], "CODE_MISMATCH")
        need(isinstance(r["shape"], list) and r["shape"] and all(is_int(s) and s > 0 for s in r["shape"]),
             "BAD_SHAPE")
        for k in ("ref_norm", "cand_norm", "cosine", "max_abs_error"):
            need(is_num(r[k]), "NON_FINITE", k)
        need(r["ref_norm"] >= 0 and r["cand_norm"] >= 0 and -1 <= r["cosine"] <= 1
             and r["max_abs_error"] >= 0, "BAD_RANGE")
        need(is_hex(r["ref_sha256"]) and is_hex(r["cand_sha256"]), "MISSING_OUTPUT_HASH")
        need(isinstance(r["exact_claim"], bool), "BAD_TYPE", "exact_claim")
        per[r["cell"]].append(r)
    reasons, metrics = set(), []
    for cid in sorted(cells):
        rs = per[cid]
        need({r["input_id"] for r in rs} == set(p["holdout_ids"]) and len(rs) == len(p["holdout_ids"]),
             "MISSING_SAMPLES", cid)
        spec = p["parity"][cells[cid]["dtype"]]
        bytes_equal = all(r["ref_sha256"] == r["cand_sha256"] and r["max_abs_error"] == 0 for r in rs)
        for r in rs:
            if r["exact_claim"] and not (r["ref_sha256"] == r["cand_sha256"] and r["max_abs_error"] == 0):
                reasons.add("FALSE_EXACT_CLAIM")
            if (r["ref_norm"] == 0) != (r["cand_norm"] == 0):
                reasons.add("ZERO_NORM_MISMATCH")
            if r["ref_norm"] == 0 and r["cand_norm"] == 0 and r["ref_sha256"] != r["cand_sha256"]:
                reasons.add("ZERO_NORM_MISMATCH")
        cos = [r["cosine"] for r in rs]
        worst = max(r["max_abs_error"] for r in rs)
        if min(cos) < spec["min_cosine"]:
            reasons.add("PARITY_COSINE_BELOW_FLOOR")
        if worst > spec["max_abs_error"]:
            reasons.add("PARITY_ERROR_ABOVE_CEILING")
        if p["exact_required"] and not bytes_equal:
            reasons.add("EXACT_REQUIRED_NOT_MET")
        metrics.append({"cell": cid, "dtype": cells[cid]["dtype"], "samples": len(rs),
                        "min_cosine": r9(min(cos)), "mean_cosine": r9(statistics.fmean(cos)),
                        "worst_abs_error": worst, "bitwise_identical": bytes_equal})
    verdict = "REJECT" if reasons else "PARITY_OK"
    return {"stage": "check-parity", "pin": pin, "verdict": verdict,
            "reasons": sorted(reasons), "cells": metrics,
            "receipts": {"parity.jsonl": sha_file(run / "parity.jsonl")}}


# ------------------------------------------------------------------- abba
def block_ratio(slots: list[dict], direction: str) -> float:
    a = [s for s in slots if s["label"] == "A"]
    b = [s for s in slots if s["label"] == "B"]
    wa, wb = sum(s["work_units"] for s in a), sum(s["work_units"] for s in b)
    ea, eb = sum(s["warm_ns"] for s in a), sum(s["warm_ns"] for s in b)
    if direction == "higher":
        return (wb / eb) / (wa / ea)
    return (ea / wa) / (eb / wb)


def check_abba(run: Path, p: dict, pin: str) -> dict:
    rows = read_jsonl(run / "timing.jsonl", "timing.jsonl")
    cells = {c["id"]: c for c in p["cells"]}
    wd, n = weights_digest(p), p["blocks"]
    prev_end, seen_proc, seen_cache, seen_id = None, set(), set(), set()
    groups: dict[tuple, list] = {}
    first_ab, last_aa = {}, {}
    clock = None
    for idx, r in enumerate(rows):
        exact_keys(r, SLOT_KEYS, "slot receipt")
        need(r["pin"] == pin, "PIN_MISSING_ON_RECEIPT")
        need(r["cell"] in cells, "UNKNOWN_CELL", r["cell"])
        need(r["phase"] in PHASES, "BAD_PHASE")
        need(is_int(r["block"]) and 0 <= r["block"] < n, "BAD_BLOCK")
        need(is_int(r["slot"]) and 0 <= r["slot"] < 4 and r["label"] == LABELS[r["slot"]], "BAD_SLOT")
        ident = (r["cell"], r["phase"], r["block"], r["slot"])
        need(ident not in seen_id, "DUPLICATE_SLOT", ident)
        seen_id.add(ident)
        need(r["ok"] is True, "FAILED_ARM", ident)
        for k in ("start_ns", "end_ns", "cold_ns", "warm_ns", "peak_bytes", "work_units", "warmups", "seed"):
            need(is_int(r[k]), "BAD_TYPE", k)
        need(r["start_ns"] >= 0 and r["start_ns"] < r["end_ns"], "BAD_TIME_ORDER", ident)
        need(r["cold_ns"] > 0 and r["warm_ns"] > 0, "MISSING_CONSUMER_TIMING", ident)
        need(r["cold_ns"] + r["warm_ns"] <= r["end_ns"] - r["start_ns"], "TIME_EXCEEDS_PROCESS", ident)
        need(r["peak_bytes"] > 0, "MISSING_PEAK", ident)
        need(r["warmups"] == p["warmups"], "WARMUP_MISMATCH", ident)
        need(r["work_units"] == p["work_units"], "WORK_MISMATCH", ident)
        need(r["seed"] == p["block_seeds"][r["block"]], "SEED_MISMATCH", ident)
        need(is_hex(r["input_digest"]), "BAD_INPUT_DIGEST")
        need(r["weights_digest"] == wd, "WEIGHTS_MISMATCH")
        need(is_str(r["clock_id"]) and is_str(r["device_id"]) and is_str(r["process_id"])
             and is_str(r["cache_id"]), "BAD_TYPE", "ids")
        clock = clock or (r["clock_id"], r["device_id"])
        need((r["clock_id"], r["device_id"]) == clock, "CLOCK_OR_DEVICE_CHANGED")
        need(r["device_id"] == p["device"], "DEVICE_MISMATCH")
        need(r["process_id"] not in seen_proc, "REUSED_PROCESS", r["process_id"])
        need(r["cache_id"] not in seen_cache, "REUSED_CACHE", r["cache_id"])
        seen_proc.add(r["process_id"])
        seen_cache.add(r["cache_id"])
        need(prev_end is None or r["start_ns"] >= prev_end, "OVERLAP_OR_OUT_OF_ORDER", ident)
        prev_end = r["end_ns"]
        runs_candidate = r["phase"] == "ab" and r["label"] == "B"
        want = p["candidate_artifact_sha256"] if runs_candidate else p["reference_artifact_sha256"]
        need(r["artifact_sha256"] == want, "ARTIFACT_MISMATCH", ident)
        groups.setdefault((r["cell"], r["phase"], r["block"]), []).append(r)
        if r["phase"] == "ab":
            first_ab.setdefault(r["cell"], idx)
        else:
            last_aa[r["cell"]] = idx
    for cid in cells:
        need(last_aa.get(cid, -1) < first_ab.get(cid, 1 << 60) and cid in last_aa
             and cid in first_ab, "MISSING_PHASE", cid)
    ratios: dict[tuple, list] = {}
    for cid in sorted(cells):
        for phase in PHASES:
            for b in range(n):
                g = groups.get((cid, phase, b))
                need(g is not None and len(g) == 4, "INSUFFICIENT_BLOCKS", (cid, phase, b))
                need([s["slot"] for s in g] == [0, 1, 2, 3], "SLOT_ORDER", (cid, phase, b))
                need(len({s["input_digest"] for s in g}) == 1, "INPUT_CHANGED_IN_BLOCK", (cid, phase, b))
                ratios.setdefault((cid, phase), []).append(block_ratio(g, p["direction"]))
    k = interval_rank(n, p["alpha"])
    cover = coverage(n, k)
    reasons, metrics = set(), []
    for cid in sorted(cells):
        aa, ab = sorted(ratios[(cid, "aa")]), sorted(ratios[(cid, "ab")])
        aa_lo, aa_hi = aa[k - 1], aa[n - k]
        lo, hi = ab[k - 1], ab[n - k]
        primary = cid == p["primary_cell"]
        status = "OK"
        if not (aa_lo >= 1 / p["null_tolerance"] and aa_hi <= p["null_tolerance"]):
            reasons.add("AA_OUTSIDE_NOISE_BAND")
            status = "INCONCLUSIVE"
        cand_peak = max(s["peak_bytes"] for g in [groups[(cid, "ab", b)] for b in range(n)]
                        for s in g if s["label"] == "B")
        if cand_peak > p["peak_cap_bytes"]:
            reasons.add("PEAK_MEMORY_OVER_CAP")
            status = "REJECT"
        wins = sum(1 for x in ab if x > p["effect"])
        pval = sign_p(n, wins)
        if primary:
            if hi < p["effect"]:
                reasons.add("PRIMARY_BELOW_EFFECT")
                status = "REJECT"
            elif not (lo > p["effect"] and pval < p["alpha"]):
                reasons.add("PRIMARY_NOT_PROVEN")
                status = "INCONCLUSIVE" if status == "OK" else status
        else:
            if hi < p["no_regression_floor"]:
                reasons.add("SAFETY_REGRESSION")
                status = "REJECT"
            elif lo < p["no_regression_floor"]:
                reasons.add("SAFETY_UNCERTAIN")
                status = "INCONCLUSIVE" if status == "OK" else status
        cold = {lab: statistics.median(s["cold_ns"] for b in range(n) for s in groups[(cid, "ab", b)]
                                       if s["label"] == lab) for lab in ("A", "B")}
        metrics.append({
            "cell": cid, "role": "primary" if primary else "safety", "status": status,
            "aa_interval": [r9(aa_lo), r9(aa_hi)], "ab_median": r9(statistics.median(ab)),
            "ab_interval": [r9(lo), r9(hi)], "interval_coverage": r9(cover),
            "sign_p": r9(pval), "wins_over_effect": wins, "blocks": n,
            "cold_median_ns": {"A": cold["A"], "B": cold["B"]}, "peak_bytes_candidate": cand_peak})
    hard = {"PEAK_MEMORY_OVER_CAP", "PRIMARY_BELOW_EFFECT", "SAFETY_REGRESSION"}
    verdict = ("REJECT" if reasons & hard else "INCONCLUSIVE" if reasons else "ABBA_OK")
    return {"stage": "check-abba", "pin": pin, "verdict": verdict, "reasons": sorted(reasons),
            "cells": metrics, "receipts": {"timing.jsonl": sha_file(run / "timing.jsonl")}}


# ----------------------------------------------------------------- verify
def check_tests(run: Path, p: dict, pin: str) -> dict:
    t = parse_json(read_bytes(run / "tests.json", "tests.json"), "tests.json")
    exact_keys(t, TESTS_KEYS, "tests.json")
    need(t["pin"] == pin, "PIN_MISSING_ON_RECEIPT")
    need(t["command"] in p["commands"], "TEST_COMMAND_NOT_PREREGISTERED")
    need(t["revision"] == p["candidate_revision"], "TEST_REVISION_MISMATCH")
    need(sorted(t["required_cases"]) == sorted(p["required_tests"]), "REQUIRED_CASES_CHANGED")
    for k in ("exit", "passed", "failed", "skipped"):
        need(is_int(t[k]) and t[k] >= 0, "BAD_TYPE", k)
    need(isinstance(t["passed_cases"], list) and all(is_str(x) for x in t["passed_cases"]), "BAD_TYPE")
    need(t["passed"] == len(set(t["passed_cases"])) > 0, "VACUOUS_TESTS")
    need(is_hex(t["log_sha256"]), "BAD_TYPE", "log_sha256")
    log = rel_inside(run, t["log_path"])
    need(log.is_file() and sha_file(log) == t["log_sha256"], "TEST_LOG_MISMATCH")
    reasons = []
    if t["exit"] != 0 or t["failed"] != 0:
        reasons.append("TESTS_FAILED")
    if t["skipped"] != 0:
        reasons.append("TESTS_SKIPPED")
    if not set(p["required_tests"]) <= set(t["passed_cases"]):
        reasons.append("REQUIRED_TEST_NOT_PASSED")
    return {"reasons": reasons, "sha": sha_file(run / "tests.json")}


def merge(*stages):
    reasons = sorted({r for s in stages for r in s["reasons"]})
    if any(s["verdict"] == "REJECT" for s in stages):
        return "REJECT", reasons
    if any(s["verdict"] == "INCONCLUSIVE" for s in stages):
        return "INCONCLUSIVE", reasons
    return "KEEP", reasons


def write_atomic(path: Path, data: bytes):
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def render_report(p, verdict, reasons, parity, abba, pin) -> str:
    out = [f"# Performance report: {p['experiment_id']}", "",
           f"- Pin: `{pin}`", f"- Verdict: **{verdict}** (numerical gate only)",
           f"- Reasons: {', '.join(reasons) or 'none'}",
           f"- Base `{p['base_revision']}` -> candidate `{p['candidate_revision']}`",
           f"- Device: {p['device']}; runtime: {p['runtime']}; sync: {p['sync']}",
           "- Independent audit: PENDING (PASS / PASS WITH CAVEATS / BLOCK set by a reviewer)", "",
           "| Cell | Role | Status | A/A interval | ABBA median | ABBA interval | sign p | cold A/B ns | peak B | min cos | worst abs err | exact |",
           "|---|---|---|---|---:|---|---:|---|---:|---:|---:|---|"]
    par = {m["cell"]: m for m in parity["cells"]}
    for m in abba["cells"]:
        q = par[m["cell"]]
        out.append(f"| {m['cell']} | {m['role']} | {m['status']} | {m['aa_interval']} | {m['ab_median']} | "
                   f"{m['ab_interval']} | {m['sign_p']} | {m['cold_median_ns']['A']}/{m['cold_median_ns']['B']} | "
                   f"{m['peak_bytes_candidate']} | {q['min_cosine']} | {q['worst_abs_error']} | {q['bitwise_identical']} |")
    out += ["", "Commands:", *[f"- `{c}`" for c in p["commands"]], ""]
    return "\n".join(out)


def cmd_verify(run: Path, pin: str, p: dict, manifest: dict) -> dict:
    parity = abba = tests = None
    invalid = None
    try:
        parity = check_parity(run, p, pin)
        abba = check_abba(run, p, pin)
        tests = check_tests(run, p, pin)
    except Invalid as exc:
        invalid = exc
    if invalid:
        verdict, reasons, cells, receipts = "INVALID", [invalid.code], [], {}
    else:
        stages = [parity, abba, {"verdict": "REJECT" if tests["reasons"] else "OK", "reasons": tests["reasons"]}]
        verdict, reasons = merge(*stages)
        cells = abba["cells"]
        receipts = {**parity["receipts"], **abba["receipts"], "tests.json": tests["sha"],
                    "frozen.json": pin}
    result = {"stage": "verify", "pin": pin, "verdict": verdict, "reasons": reasons,
              "cells": cells, "receipts": receipts}
    data = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    row = "\t".join([pin, p["experiment_id"], verdict, ",".join(reasons) or "-"])
    tsv = run / "decision.tsv"
    head = "pin\texperiment_id\tverdict\treasons"
    if tsv.exists():
        lines = tsv.read_text(encoding="utf-8").splitlines()
        if not lines or lines[0] != head:
            raise Invalid("BAD_DECISION_TSV", "unexpected header")
    else:
        lines = [head]
    res_path = run / f"result-{pin[:12]}.json"
    mine = [x for x in lines[1:] if x.startswith(pin + "\t")]
    if (mine and mine[0] != row) or (res_path.exists() and res_path.read_bytes() != data):
        return {"stage": "verify", "pin": pin, "verdict": "INVALID",
                "reasons": ["DECISION_CONFLICT"], "cells": [], "receipts": {}}
    if not invalid:
        write_atomic(run / "report.md", render_report(p, verdict, reasons, parity, abba, pin).encode())
    if not res_path.exists():
        write_atomic(res_path, data)
    if not mine:
        write_atomic(tsv, ("\n".join([*lines, row]) + "\n").encode())
    return result


# -------------------------------------------------------------------- cli
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="gate.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("freeze", "check-parity", "check-abba", "verify"):
        sp = sub.add_parser(name)
        sp.add_argument("run", type=Path)
        if name != "freeze":
            sp.add_argument("--pin", required=True)
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return INVALID if exc.code else OK
    run, stage, pin = args.run, args.cmd, getattr(args, "pin", "")
    try:
        need(run.is_dir(), "MISSING_RUN_DIR")
        if stage == "freeze":
            out = cmd_freeze(run)
        else:
            p, manifest, _ = load_frozen(run, pin)
            if stage == "check-parity":
                out = check_parity(run, p, pin)
            elif stage == "check-abba":
                out = check_abba(run, p, pin)
            else:
                out = cmd_verify(run, pin, p, manifest)
    except Invalid as exc:
        out = {"stage": stage, "pin": pin, "verdict": "INVALID", "reasons": [exc.code],
               "detail": exc.detail, "cells": [], "receipts": {}}
    print(json.dumps(out, sort_keys=True, allow_nan=False))
    return {"FROZEN": OK, "PARITY_OK": OK, "ABBA_OK": OK, "KEEP": OK, "REJECT": REJECT,
            "INCONCLUSIVE": INCONCLUSIVE}.get(out["verdict"], INVALID)


if __name__ == "__main__":
    sys.exit(main())
