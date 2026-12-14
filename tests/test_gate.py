"""CLI-level checks for the inference-opt receipt verifier (stdlib only)."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent / "software-development" / "inference-opt"
GATE = PKG / "scripts" / "gate.py"
ZERO_PIN = "0" * 64


def run(*args):
    proc = subprocess.run([sys.executable, "-I", str(GATE), *args],
                          capture_output=True, text=True, timeout=60)
    return proc.returncode, proc.stdout


def test_template_prereg_is_rejected(tmp_path):
    shutil.copy(PKG / "assets" / "prereg.json", tmp_path / "prereg.json")
    rc, out = run("freeze", str(tmp_path))
    result = json.loads(out)
    assert rc == 2
    assert result["stage"] == "freeze"
    assert result["verdict"] == "INVALID"
    assert "TEMPLATE_NOT_FILLED" in result["reasons"]
    assert not (tmp_path / "frozen.json").exists()


def test_missing_frozen_manifest_is_invalid(tmp_path):
    for stage in ("check-parity", "check-abba", "verify"):
        rc, out = run(stage, str(tmp_path), "--pin", ZERO_PIN)
        result = json.loads(out)
        assert rc == 2, stage
        assert result["verdict"] == "INVALID"
        assert "MISSING_FILE" in result["reasons"]


def test_output_is_deterministic(tmp_path):
    first = run("verify", str(tmp_path), "--pin", ZERO_PIN)
    second = run("verify", str(tmp_path), "--pin", ZERO_PIN)
    assert first == second
    assert list(json.loads(first[1])) == sorted(json.loads(first[1]))


def test_malformed_pin_is_rejected(tmp_path):
    rc, _ = run("verify", str(tmp_path), "--pin", "not-a-pin")
    assert rc == 2


def test_stdlib_only():
    import re
    stdlib = set(sys.stdlib_module_names)
    src = GATE.read_text(encoding="utf-8")
    mods = set(re.findall(r"^(?:from|import) ([a-z_]+)", src, re.M))
    assert mods <= stdlib | {"__future__"}, mods - stdlib
