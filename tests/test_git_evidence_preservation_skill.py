import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parent.parent / "software-development" / "git-evidence-preservation"
spec = importlib.util.spec_from_file_location("git_inventory", PKG / "scripts" / "git_inventory.py")
gi = importlib.util.module_from_spec(spec)
sys.modules["git_inventory"] = gi
spec.loader.exec_module(gi)

IDENT = {"GIT_AUTHOR_NAME": "t", "GIT_COMMITTER_NAME": "t",
         "GIT_AUTHOR_EMAIL": "".join(["t", "@", "x.invalid"]), "GIT_COMMITTER_EMAIL": "".join(["t", "@", "x.invalid"])}


def sh(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                   env={**os.environ, **IDENT, "GIT_CONFIG_GLOBAL": os.devnull})


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "r"
    r.mkdir()
    sh(r, "init", "-q", "-b", "main")
    (r / "a.txt").write_text("a\n")
    sh(r, "add", "a.txt")
    sh(r, "commit", "-qm", "one")
    return r


def state(repo):
    out = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--ignored"], capture_output=True, text=True)
    refs = subprocess.run(["git", "-C", str(repo), "for-each-ref"], capture_output=True, text=True)
    return out.stdout, refs.stdout


def test_snapshot_shape_and_read_only(repo, capsys):
    before = state(repo)
    (repo / "u.txt").write_text("x")
    before = state(repo)
    assert gi.main(["snapshot", str(repo)]) == 0
    m = json.loads(capsys.readouterr().out)
    assert m["schema"] == 1 and "refs/heads/main" in m["refs"] and "?? u.txt" in m["status"]
    assert len(m["worktrees"]) == 1 and m["stashes"] == []
    assert state(repo) == before


def test_verify_clean_then_findings(repo, tmp_path, capsys):
    manifest = tmp_path / "m.json"
    manifest.write_text(json.dumps(gi.snapshot(str(repo))))
    assert gi.main(["verify", str(repo), str(manifest)]) == 0
    assert "OK" in capsys.readouterr().out

    sh(repo, "branch", "side")
    assert gi.main(["verify", str(repo), str(manifest)]) == 0  # ADDED alone is informational
    assert "ADDED ref refs/heads/side" in capsys.readouterr().out


def test_verify_reports_fast_forward_and_rewritten_tip(repo, tmp_path, capsys):
    manifest = tmp_path / "m.json"
    manifest.write_text(json.dumps(gi.snapshot(str(repo))))
    (repo / "b.txt").write_text("b")
    sh(repo, "add", "b.txt")
    sh(repo, "commit", "-qm", "two")
    assert gi.main(["verify", str(repo), str(manifest)]) == 1
    assert "fast-forward" in capsys.readouterr().out

    sh(repo, "checkout", "-q", "--orphan", "other")
    sh(repo, "commit", "-qm", "unrelated", "--allow-empty")
    sh(repo, "branch", "-q", "-M", "main")
    assert gi.main(["verify", str(repo), str(manifest)]) == 1
    assert "NOT reachable" in capsys.readouterr().out


def test_verify_reports_lost_ref_stash_status(repo, tmp_path, capsys):
    sh(repo, "branch", "keepme")
    (repo / "a.txt").write_text("changed\n")
    sh(repo, "stash", "-q")
    (repo / "u.txt").write_text("x")
    manifest = tmp_path / "m.json"
    manifest.write_text(json.dumps(gi.snapshot(str(repo))))
    sh(repo, "branch", "-q", "-D", "keepme")
    sh(repo, "stash", "drop", "-q")
    (repo / "u.txt").unlink()
    assert gi.main(["verify", str(repo), str(manifest)]) == 1
    out = capsys.readouterr().out
    for needle in ("LOST ref refs/heads/keepme", "LOST stash", "LOST status entry ?? u.txt"):
        assert needle in out


def test_example_manifest_matches_schema_and_compares():
    ex = json.loads((PKG / "assets" / "manifest.example.json").read_text())
    assert set(ex) == {"schema", "head", "refs", "worktrees", "stashes", "status"}
    assert gi.compare(ex, ex, ".") == []


@pytest.mark.parametrize("args", [
    ("branch", "-D", "x"), ("gc",), ("reset", "--hard"), ("clean", "-fdx"), ("checkout", "x"),
    ("fetch",), ("worktree", "remove", "x"), ("stash", "drop"), ("update-ref", "-d", "x"), ("prune",),
])
def test_wrapper_refuses_everything_but_the_allowlist(repo, args):
    with pytest.raises(PermissionError):
        gi.git(str(repo), *args)


def test_manifest_schema_mismatch_is_usage_error(repo, tmp_path):
    m = tmp_path / "m.json"
    m.write_text('{"schema": 99}')
    assert gi.main(["verify", str(repo), str(m)]) == 2
    assert gi.main([]) == 2


def test_script_source_has_no_mutating_git_verbs():
    src = (PKG / "scripts" / "git_inventory.py").read_text()
    calls = re.findall(r'subprocess\.run\(\[("git"[^\]]*)\]', src)
    assert calls
    for c in calls:
        assert not re.search(r'"(gc|reset|clean|prune|checkout|branch|fetch|update-ref|reflog|restore)"', c)


def test_skill_names_no_write_commands_in_code_blocks():
    text = (PKG / "SKILL.md").read_text(encoding="utf-8")
    for block in re.findall(r"```.*?```", text, re.S):
        assert not re.search(r"git [^\n]*\b(gc|reset|clean|prune|checkout|rm|branch -D|worktree remove|fetch)\b", block)
    assert len(text.splitlines()) <= 150 and len(text) <= 8000
