"""Behavior tests for the creative/ skills. All fixtures are synthetic and built at runtime."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GLTF = ROOT / "creative" / "local-gltf-review" / "scripts"
FILM = ROOT / "creative" / "deterministic-browser-film-render" / "scripts"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


synth = _load("synth_glb", GLTF / "synth_glb.py")
check = _load("gltf_asset_check", GLTF / "gltf_asset_check.py")


def _pair(tmp_path: Path, data: bytes, **manifest_over):
    model = tmp_path / "m.glb"
    model.write_bytes(data)
    man = {"version": "v1", "file": "m.glb", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    man.update(manifest_over)
    mp = tmp_path / "manifest.json"
    mp.write_text(json.dumps(man))
    return model, mp


def test_gltf_valid_fixture_passes(tmp_path):
    model, mp = _pair(tmp_path, synth.build_triangle_glb())
    assert check.verify(model, mp) == []
    assert check.main(["verify", str(model), "--manifest", str(mp)]) == 0


def test_gltf_manifest_cli_roundtrip(tmp_path):
    model = tmp_path / "m.glb"
    model.write_bytes(synth.build_triangle_glb())
    out = tmp_path / "man.json"
    assert check.main(["manifest", str(model), "--version", "v7", "--out", str(out)]) == 0
    assert json.loads(out.read_text())["version"] == "v7"
    assert check.main(["verify", str(model), "--manifest", str(out)]) == 0


def test_gltf_stale_hash_and_length(tmp_path):
    data = synth.build_triangle_glb()
    model, mp = _pair(tmp_path, data, sha256="0" * 64, bytes=len(data) + 1)
    errs = check.verify(model, mp)
    assert any("sha256 mismatch" in e for e in errs)
    assert any("byte length" in e for e in errs)
    assert check.main(["verify", str(model), "--manifest", str(mp)]) == 1


def test_gltf_missing_files(tmp_path):
    assert check.verify(tmp_path / "nope.glb", tmp_path / "m.json")[0].startswith("missing model")
    model, _ = _pair(tmp_path, synth.build_triangle_glb())
    assert check.verify(model, tmp_path / "absent.json")[0].startswith("missing manifest")


@pytest.mark.parametrize("mutate,needle", [
    (lambda d: d[:40], "chunk runs past end"),
    (lambda d: b"XXXX" + d[4:], "bad magic"),
    (lambda d: d[:4] + struct.pack("<I", 1) + d[8:], "container version"),
    (lambda d: d + b"\x00\x00\x00\x00", "header length"),
])
def test_gltf_malformed_binaries(tmp_path, mutate, needle):
    model, mp = _pair(tmp_path, mutate(synth.build_triangle_glb()))
    errs = check.verify(model, mp)
    assert any(needle in e for e in errs), errs


def test_gltf_no_mesh_external_uri_and_bad_version(tmp_path):
    model, mp = _pair(tmp_path, synth.build_triangle_glb(with_mesh=False))
    assert any("no meshes" in e for e in check.verify(model, mp))
    model, mp = _pair(tmp_path, synth.build_triangle_glb(external_uri="https://example.invalid/x.bin"))
    assert any("not self-contained" in e for e in check.verify(model, mp))
    model, mp = _pair(tmp_path, synth.build_triangle_glb(gltf_version="1.0"))
    assert any("expected 2.x" in e for e in check.verify(model, mp))


def test_gltf_tiny_file_never_raises(tmp_path):
    model, mp = _pair(tmp_path, b"glTF")
    assert check.verify(model, mp)


needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _parity(extra_env=None, *args):
    env = {k: v for k, v in os.environ.items() if k != "SCENE_LEAK"}
    env.update(extra_env or {})
    return subprocess.run(
        ["node", str(FILM / "parity_check.mjs"), str(FILM / "example_scenes.mjs"), "--json", *args],
        capture_output=True, text=True, env=env, timeout=60, check=False,
    )


@needs_node
def test_film_clean_scene_has_seek_sequential_parity():
    p = _parity()
    assert p.returncode == 0, p.stdout + p.stderr
    report = json.loads(p.stdout)
    assert report["ok"] and report["mismatches"] == []
    assert len(set(report["frames"].values())) == len(report["times"]), "frames should differ across t"


@needs_node
def test_film_same_seed_reproducible_and_seed_changes_frames():
    a = json.loads(_parity(None, "--seed", "7").stdout)
    b = json.loads(_parity(None, "--seed", "7").stdout)
    c = json.loads(_parity(None, "--seed", "8").stdout)
    assert a["frames"] == b["frames"]
    assert a["frames"] != c["frames"]


@needs_node
def test_film_leaky_scene_is_caught():
    p = _parity({"SCENE_LEAK": "1"})
    assert p.returncode == 1, p.stdout + p.stderr
    kinds = {m["kind"] for m in json.loads(p.stdout)["mismatches"]}
    assert "sequential-vs-cold-seek" in kinds and "repeat-same-t" in kinds


@needs_node
def test_film_usage_error_exit_2():
    p = subprocess.run(["node", str(FILM / "parity_check.mjs")], capture_output=True, text=True, check=False)
    assert p.returncode == 2
