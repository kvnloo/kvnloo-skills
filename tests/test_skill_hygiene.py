"""Release hygiene checks for every SKILL.md and tracked text file in the repository."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_LINES = 150
MAX_CHARS = 8000
MAX_DESC = 60
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules"}
SKILL_SKIP_DIRS = SKIP_DIRS | {".github", "tests"}
PUBLIC_CATEGORIES = {"creative", "devops", "linux-system-admin", "productivity", "research", "software-development"}

STOP = {
    "use", "when", "verify", "test", "check", "run", "the", "a", "an", "and", "or",
    "for", "with", "of", "to", "in", "on", "it", "its", "each", "one", "do", "make",
    "keep", "before", "after", "from", "by", "is", "are", "be", "them", "this",
    "that", "into", "not", "never", "only", "all", "any", "new", "your", "you",
    "their", "own", "via", "at", "as", "first", "then",
}

ALLOWED_KVNLOO_REPOS = {
    "kvnloo/kvnloo-skills",
    "kvnloo/dream-loop",
    "kvnloo/taste-skill",
    "kvnloo/world-taste",
    "kvnloo/octave",
}


def discover() -> list[Path]:
    found = [p for p in ROOT.rglob("SKILL.md") if not (set(p.relative_to(ROOT).parts) & SKILL_SKIP_DIRS)]
    return sorted(found)


def frontmatter(text: str) -> tuple[dict[str, str], str]:
    assert text.startswith("---\n"), "frontmatter must start at byte zero"
    end = text.index("\n---\n", 4)
    fm: dict[str, str] = {}
    for line in text[4:end].splitlines():
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip().strip('"')
    return fm, text[end + 5:]


def stem(word: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if word.endswith(suf) and len(word) - len(suf) >= 4 and not word.endswith("ss"):
            return word[:-len(suf)]
    return word


def tokens(s: str) -> set[str]:
    return {stem(w) for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 1}


def jaccard(a: str, b: str) -> float:
    ta, tb = tokens(a), tokens(b)
    return len(ta & tb) / len(ta | tb) if (ta | tb) else 0.0


def slugify_heading(title: str) -> str:
    slug = re.sub(r"[^\w\s-]", "", title.lower()).strip()
    return re.sub(r"[\s]+", "-", slug)


def test_discovery_finds_skills_at_expected_depth():
    skills = discover()
    assert skills, "no skills discovered"
    for p in skills:
        rel = p.relative_to(ROOT)
        assert len(rel.parts) == 3, rel
        assert rel.parts[0] in PUBLIC_CATEGORIES, rel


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
        infos.append((fm["name"].replace("-", " "), fm["description"]))
    for i, (n1, d1) in enumerate(infos):
        for n2, d2 in infos[i + 1:]:
            nj, dj = jaccard(n1, n2), jaccard(d1, d2)
            assert nj < 0.6 and dj < 0.6, (n1, n2, nj, dj)
            assert not (nj >= 0.5 and dj >= 0.3), (n1, n2, nj, dj)


def test_inference_opt_has_zero_overlap_with_neighbors():
    infos = {}
    for p in discover():
        fm, _ = frontmatter(p.read_text(encoding="utf-8"))
        infos[fm["name"]] = fm["description"]
    mine_name, mine_desc = "inference opt", infos["inference-opt"]
    neighbors = {
        "abab meta research": infos["abab-meta-research"],
        "hyprland ui testing": infos["hyprland-ui-testing"],
        "code performance hill climb": "Use when optimizing hot paths. Profile, test and compare.",
    }
    for nb_name, nb_desc in neighbors.items():
        assert jaccard(mine_name, nb_name) == 0.0, nb_name
        assert jaccard(mine_desc, nb_desc) == 0.0, nb_name


def test_relative_links_and_anchors_resolve_inside_package():
    inline_link = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
    ref_link = re.compile(r"^\[[^\]]+\]:\s*(\S+)", re.M)
    heading_re = re.compile(r"^#+\s+(.+)$", re.M)
    for skill_md in discover():
        pkg = skill_md.parent.resolve()
        for md in sorted(pkg.rglob("*.md")):
            text = md.read_text(encoding="utf-8")
            targets = inline_link.findall(text) + ref_link.findall(text)
            for target in targets:
                if re.match(r"^[a-z]+://", target):
                    continue
                if target.startswith("#"):
                    resolved, anchor = md.resolve(), target[1:]
                else:
                    raw_path, _, anchor = target.partition("#")
                    resolved = (md.parent / raw_path).resolve()
                assert resolved.exists(), (md, target)
                assert pkg in resolved.parents or resolved == pkg, (md, target)
                if anchor and resolved.suffix == ".md":
                    slugs = {slugify_heading(h) for h in heading_re.findall(resolved.read_text(encoding="utf-8"))}
                    assert anchor.lower() in slugs, (md, target, sorted(slugs))


def test_assets_parse_cleanly():
    pkg = ROOT / "software-development" / "inference-opt"
    prereg = json.loads((pkg / "assets" / "prereg.json").read_text(encoding="utf-8"))
    assert prereg["schema_version"] == 1
    assert prereg["template"] is True
    tsv_lines = (pkg / "assets" / "decision.tsv").read_text(encoding="utf-8").splitlines()
    assert tsv_lines == ["pin\texperiment_id\tverdict\treasons"]


def test_no_private_material_or_unreviewed_binaries():
    J = "".join
    patterns = {
        "home_path": re.compile(J([r"/Us", r"ers/[A-Za-z0-9._-]+|/ho", r"me/[A-Za-z0-9._-]+"])),
        "volumes_ephemeral": re.compile(J([r"/Vol", r"umes/Eph", r"emeral"])),
        "dotfiles_path": re.compile(J([r"/work", r"space/\.fi", r"les"])),
        "fixed_tmp": re.compile(r"(?<![\w$}])/tmp/"),
        "email": re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}"),
        "token_or_key": re.compile(J([
            r"gh[pousr]", r"_[A-Za-z0-9]{10,}|s", r"k-[A-Za-z0-9]{16,}|AK",
            r"IA[0-9A-Z]{12,}|-----BE", r"GIN [A-Z ]*PRIV", r"ATE",
        ])),
        "private_vpn": re.compile(J([r"tail", r"scale|\b100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+\b|\.t", r"s\.net"])),
    }
    kvnloo_link = re.compile(r"github\.com/(kvnloo/[A-Za-z0-9._-]+)")
    hits = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or (set(p.relative_to(ROOT).parts) & SKIP_DIRS):
            continue
        raw = p.read_bytes()
        assert b"\x00" not in raw, f"unreviewed binary file: {p.relative_to(ROOT)}"
        text = raw.decode("utf-8")
        rel = str(p.relative_to(ROOT))
        for name, rx in patterns.items():
            if name == "fixed_tmp" and rel.startswith("tests/"):
                continue
            if rx.search(text):
                hits.append(f"{rel}: {name}")
        for repo in kvnloo_link.findall(text):
            assert repo in ALLOWED_KVNLOO_REPOS, f"{rel}: unallowlisted repo link {repo}"
    assert hits == [], "\n".join(hits)
