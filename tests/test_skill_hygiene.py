"""Release hygiene checks for every SKILL.md in the repository."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_LINES = 150
MAX_CHARS = 8000
MAX_DESC = 60
SKIP_DIRS = {".git", ".github", "tests", "node_modules"}


def discover():
    found = [p for p in ROOT.rglob("SKILL.md") if not (set(p.relative_to(ROOT).parts) & SKIP_DIRS)]
    return sorted(found)


def frontmatter(text):
    assert text.startswith("---\n"), "frontmatter must start at byte zero"
    end = text.index("\n---\n", 4)
    fm = {}
    for line in text[4:end].splitlines():
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip().strip('"')
    return fm, text[end + 5:]


STOP = {"use", "when", "the", "a", "an", "and", "for", "to", "of"}


def tokens(s):
    return set(re.findall(r"[a-z0-9]+", s.lower())) - STOP


def jaccard(a, b):
    a, b = tokens(a), tokens(b)
    return len(a & b) / len(a | b) if a | b else 0.0


def test_discovery_finds_skills_at_expected_depth():
    skills = discover()
    assert skills, "no skills discovered"
    for p in skills:
        assert len(p.relative_to(ROOT).parts) == 3, p


def test_names_unique_and_match_directory():
    names = []
    for p in discover():
        fm, _ = frontmatter(p.read_text(encoding="utf-8"))
        assert fm["name"] == p.parent.name, p
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fm["name"])
        assert fm.get("version") and fm.get("platforms"), p
        names.append(fm["name"])
    assert len(names) == len(set(names))


def test_size_and_description_limits():
    for p in discover():
        text = p.read_text(encoding="utf-8")
        fm, _ = frontmatter(text)
        assert len(text.splitlines()) <= MAX_LINES, p
        assert len(text) <= MAX_CHARS, p
        desc = fm["description"]
        assert len(desc) <= MAX_DESC, (p, len(desc))
        assert desc.startswith("Use when "), p
        assert desc.endswith("."), p


def test_no_name_description_overlap_between_skills():
    infos = []
    for p in discover():
        fm, _ = frontmatter(p.read_text(encoding="utf-8"))
        infos.append((fm["name"], fm["description"]))
    for i, (n1, d1) in enumerate(infos):
        for n2, d2 in infos[i + 1:]:
            nj, dj = jaccard(n1, n2), jaccard(d1, d2)
            full = jaccard(n1 + " " + d1, n2 + " " + d2)
            assert full < 0.6, (n1, n2, full)
            assert not (nj >= 0.5 and dj >= 0.3), (n1, n2)


def test_inference_opt_has_zero_overlap_with_neighbors():
    infos = {}
    for p in discover():
        fm, _ = frontmatter(p.read_text(encoding="utf-8"))
        infos[fm["name"]] = fm["description"]
    mine = infos["inference-opt"]
    for other in ("abab-meta-research", "hyprland-ui-testing"):
        assert jaccard(mine, infos[other]) == 0.0, other
    assert jaccard(mine, "Use when optimizing hot paths in code.") < 0.3


def test_relative_links_resolve_inside_package():
    link = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
    for p in discover():
        text = p.read_text(encoding="utf-8")
        pkg = p.parent.resolve()
        for target in link.findall(text):
            if re.match(r"^[a-z]+://", target) or target.startswith("#"):
                continue
            path = target.split("#", 1)[0]
            resolved = (pkg / path).resolve()
            assert resolved.exists(), (p, target)
            assert pkg in resolved.parents or resolved == pkg, (p, target)


def test_no_private_material_in_tracked_text():
    # Fragments are joined so this file does not trip its own scan.
    bad = [
        "/".join(["", "Users", "kvn"]),
        "/".join(["", "Volumes", "Ephemeral"]),
        "/".join(["", "workspace", ".files"]),
        "ts" + "net",
        "taila" + "30dc",
        "ghp" + "_",
        "sk" + "-ant",
    ]
    for p in ROOT.rglob("*"):
        if not p.is_file() or set(p.relative_to(ROOT).parts) & {".git", "__pycache__", ".pytest_cache"}:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for b in bad:
            assert b not in text, (p, b)
