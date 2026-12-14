from pathlib import Path

PKG = Path(__file__).resolve().parent.parent / "software-development" / "inference-opt"
BODY = (PKG / "SKILL.md").read_text(encoding="utf-8")


def test_header_and_headings_in_order():
    assert BODY.startswith("---\nname: inference-opt\n")
    heads = [l[3:] for l in BODY.splitlines() if l.startswith("## ")]
    assert heads == ["When to Use", "Prerequisites", "How to Run", "Quick Reference",
                     "Procedure", "Pitfalls", "Verification"]


def test_size_targets():
    assert len(BODY.splitlines()) < 110
    assert len(BODY) < 6000


def test_links_to_every_package_file():
    for rel in ["references/mlx.md", "references/cuda.md", "references/octave.md",
                "references/benchmarking.md", "references/prosecutor-audit.md",
                "assets/prereg.json", "assets/performance-report.md",
                "assets/decision.tsv", "scripts/gate.py"]:
        assert f"]({rel})" in BODY, rel
        assert (PKG / rel).is_file(), rel


def test_routing_and_safety_language():
    for s in ["code-performance-hill-climb", "abab-meta-research", "dream-loop",
              "Never substitute CPU for a GPU claim", "Never run timing arms in parallel",
              "serial", "fresh processes", "independent reviewer", "No pilot data in scoring"]:
        assert s in BODY, s


def test_no_incident_or_dates():
    import re
    assert not re.search(r"\b20\d\d-\d\d-\d\d\b", BODY)
    assert not re.search(r"#\d{2,}", BODY)


def test_octave_is_optional_and_unbundled():
    text = (PKG / "references" / "octave.md").read_text(encoding="utf-8")
    assert "not bundled" in text
    assert "separate" in text.lower()
    assert not list(PKG.rglob("octave*.py"))


def test_mit_license_present():
    assert "MIT License" in (PKG / "LICENSE").read_text(encoding="utf-8")
