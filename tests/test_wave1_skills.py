"""Contract tests for the Wave 1 engineering skills, with clean-room fixtures."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from test_skill_hygiene import ROOT, frontmatter, jaccard

WAVE1 = {
    "principle-prove-it-works": "software-development",
    "bounded-filesystem-search": "devops",
    "code-performance-hill-climb": "software-development",
    "plain-talk": "productivity",
    "overnight-independent-verification": "software-development",
}
HELD = "fail-then-pass"
SECTIONS = ["When to Use", "Prerequisites", "How to Run", "Quick Reference", "Procedure", "Pitfalls", "Verification"]
NEIGHBORS = ["inference-opt", "abab-meta-research", "hyprland-ui-testing"]


def skill_text(name: str) -> str:
    return (ROOT / WAVE1.get(name, "software-development") / name / "SKILL.md").read_text(encoding="utf-8")


def all_skills() -> dict[str, tuple[str, str]]:
    out = {}
    for p in ROOT.rglob("SKILL.md"):
        if ".git" in p.parts:
            continue
        fm, _ = frontmatter(p.read_text(encoding="utf-8"))
        out[fm["name"]] = (fm["name"].replace("-", " "), fm["description"])
    return out


@pytest.mark.parametrize("name", sorted(WAVE1))
def test_frontmatter_and_sections(name):
    text = skill_text(name)
    fm, body = frontmatter(text)
    assert fm["name"] == name
    assert fm["license"] == "MIT"
    assert fm["author"] == "Kevin Rajan (kvnloo)"
    assert fm["platforms"] and fm["version"]
    headings = re.findall(r"^## (.+)$", body, re.M)
    assert headings == SECTIONS


@pytest.mark.parametrize("name", sorted(WAVE1))
def test_no_incident_material(name):
    text = skill_text(name)
    assert not re.search(r"\b(19|20)\d\d-\d\d-\d\d\b", text)
    assert not re.search(r"(?<![\w`])#\d+\b|\bPR\s*#?\d+", text)
    for banned in ("kanban", "owner", "OpenPaw", "~/.hermes", "approval", "grok-ship", "no-publication", "hermes profile", "profiles/"):
        assert banned.lower() not in text.lower(), (name, banned)


def test_held_skill_not_ported():
    assert not list(ROOT.rglob(HELD))
    assert HELD not in all_skills()
    assert HELD not in (ROOT / "README.md").read_text(encoding="utf-8")


def test_overlap_matrix_against_neighbors_and_wave1():
    infos = all_skills()
    names = sorted(set(WAVE1) | set(NEIGHBORS))
    for n in names:
        assert n in infos, n
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            nj, dj = jaccard(infos[a][0], infos[b][0]), jaccard(infos[a][1], infos[b][1])
            assert nj < 0.6 and dj < 0.6, (a, b, nj, dj)
            assert not (nj >= 0.5 and dj >= 0.3), (a, b, nj, dj)


def test_hill_climb_routes_model_serving_to_inference_opt():
    text = skill_text("code-performance-hill-climb")
    assert "inference-opt" in text
    for needle in ("differential test", "serial pilot", "A/A null", "consumer benchmark"):
        assert needle.lower() in text.lower(), needle


def test_plain_talk_has_no_external_dependencies():
    text = skill_text("plain-talk")
    for needle in ("asd-ste100", "humanizer", "tools/", ".py"):
        assert needle not in text
    for state in ("Written", "Tested", "Live"):
        assert state in text


def test_verification_skill_is_read_only():
    text = skill_text("overnight-independent-verification")
    assert "worktree add --detach" in text
    assert "Never approve" in text


# ---- clean-room fixtures: run the commands the skills teach ----

def sh(cmd: str, cwd: Path, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, **kw)


def test_bounded_search_fixture_finds_target_and_stays_read_only(tmp_path):
    (tmp_path / "a" / "b").mkdir(parents=True)
    (tmp_path / "a" / "b" / "needle.txt").write_text("x")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "needle.txt").write_text("x")
    (tmp_path / "deep" / "1" / "2" / "3" / "4" / "5").mkdir(parents=True)
    (tmp_path / "deep" / "1" / "2" / "3" / "4" / "5" / "needle.txt").write_text("x")
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    cmd = (
        f"ROOTS={tmp_path}; DEPTH=4; LIMIT_S=20; "
        "timeout \"$LIMIT_S\" find $ROOTS -maxdepth \"$DEPTH\" -name 'needle.txt' "
        "-not -path '*/.git/*' -not -path '*/node_modules/*' 2>/dev/null | head -50"
    )
    r = sh(cmd, tmp_path)
    assert r.stdout.split() == [str(tmp_path / "a" / "b" / "needle.txt")]
    assert before == sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))


def test_bounded_search_timeout_exits_124(tmp_path):
    assert sh("timeout 1 sleep 5", tmp_path).returncode == 124


@pytest.mark.skipif(shutil.which("git") is None, reason="git required")
def test_git_index_lookup_and_detached_worktree_replay(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    sh("git init -q -b main && git config user.email \"t$(printf @)x.test\" && git config user.name t", repo)
    (repo / "check.sh").write_text("test \"$(cat value)\" = good\n")
    (repo / "value").write_text("bad\n")
    sh("git add . && git commit -qm base", repo)
    pre = sh("git rev-parse HEAD", repo).stdout.strip()
    (repo / "value").write_text("good\n")
    sh("git commit -qam fix", repo)
    fix = sh("git rev-parse HEAD", repo).stdout.strip()
    assert "check.sh" in sh("git ls-files | grep -i CHECK", repo).stdout
    # red -> green in disposable worktrees; the original checkout stays clean
    for rev, want in ((pre, 1), (fix, 0)):
        wt = tmp_path / f"wt-{want}"
        assert sh(f"git worktree add -q --detach {wt} {rev}", repo).returncode == 0
        assert sh("sh check.sh", wt).returncode == want
        sh(f"git worktree remove --force {wt}", repo)
    assert sh("git status --porcelain", repo).stdout == ""


def test_prove_it_works_negative_control_fixture(tmp_path):
    (tmp_path / "ok.txt").write_text("42\n")
    (tmp_path / "broken.txt").write_text("41\n")
    receipt = tmp_path / "receipt"
    receipt.mkdir()
    probe = "grep -qx 42 {}"
    pos = sh(probe.format("ok.txt"), tmp_path)
    neg = sh(probe.format("broken.txt"), tmp_path)
    assert (pos.returncode, neg.returncode) == (0, 1), "probe must pass the real input and fail the control"
    (receipt / "out").write_text(f"pos={pos.returncode}\nneg={neg.returncode}\n")
    again = (sh(probe.format("ok.txt"), tmp_path).returncode, sh(probe.format("broken.txt"), tmp_path).returncode)
    assert (receipt / "out").read_text() == f"pos={again[0]}\nneg={again[1]}\n"


def test_differential_test_catches_wrong_fast_path():
    data = [3, 1, 3, 2, 1, 2, 3]

    def old(xs):
        out = []
        for x in xs:
            if x not in out:
                out.append(x)
        return out

    def good(xs):
        return list(dict.fromkeys(xs))

    def bad(xs):
        return sorted(set(xs))

    assert good(data) == old(data)
    assert bad(data) != old(data), "a fast path that reorders rows must fail the differential test"
