"""Guard the cost of discovery and exercise the examples, not just the prose."""
import json
import os
import re
import shlex
import shutil
import subprocess

import pytest

from test_skill_hygiene import ROOT, frontmatter


FABLE = ROOT / "software-development/claude-fable-advisor"


def test_advisor_evidence_is_local_and_optional():
    path = FABLE / "SKILL.md"
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert "--advisor fable" in text and "deprecated" in text.lower()
    assert "references/usage.md" in text and "jq -n" not in text


def check_usage(records):
    """Run the documented jq filter on synthetic, single-session records."""
    doc = (FABLE / "references/usage.md").read_text(encoding="utf-8")
    program = re.search(r"jq -n '(.*?)' <", doc, re.S).group(1)
    return subprocess.run(
        ["jq", "-n", program], input=records, text=True, capture_output=True, timeout=5
    )


@pytest.mark.skipif(not shutil.which("jq"), reason="optional jq example")
def test_advisor_usage_is_not_last_message_or_a_call_count():
    def row(model="claude-fable-5-2", kind="advisor_message", **extra):
        item = {"type": kind, "model": model}
        message = {"usage": {"iterations": [item]}, "content": "private sample"}
        return json.dumps({"type": "assistant", "message": message, **extra}) + "\n"

    negative = (row(kind="message") + row("claude-opus") + row(isSidechain=True)
                + row(type="user") + row("claude-fable-ish"))
    for data, expected in [(negative, "false"), (row() * 2 + negative, "true"), ("", "false")]:
        result = check_usage(data)
        assert result.returncode == 0 and not result.stderr
        assert result.stdout.strip() == expected
    assert check_usage(row() + "{").returncode != 0


def run_find_existing_recipe(tmp_path):
    path = ROOT / "productivity/find-existing/SKILL.md"
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    command = re.search(r"`(git grep [^`]+)`", text).group(1)

    git_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    git_env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, env=git_env, check=True)
    (tmp_path / "daily.py").write_text("def emit_csv(): pass", encoding="utf-8")
    (tmp_path / "other.py").write_text("def other(): pass", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, env=git_env, check=True)
    return subprocess.run(
        shlex.split(command), cwd=tmp_path, env=git_env, capture_output=True, text=True, check=True
    )


def test_find_existing_recipe_finds_the_old_name_without_dumping_content(tmp_path):
    result = run_find_existing_recipe(tmp_path)
    assert result.stdout.splitlines() == ["daily.py"]


def test_find_existing_recipe_ignores_outer_index(tmp_path, monkeypatch):
    outer_index = tmp_path / "outer.index"
    monkeypatch.setenv("GIT_INDEX_FILE", str(outer_index))
    repo = tmp_path / "repo"
    repo.mkdir()
    run_find_existing_recipe(repo)
    assert not outer_index.exists()


PACKAGES = {
    "productivity/find-existing": "duplicate",
    "devops/recurring-failure": "recurs",
    "research/model-council": "council",
    "software-development/claude-fable-advisor": "Fable",
}


@pytest.mark.parametrize("folder,trigger", PACKAGES.items())
def test_small_standalone_skill(folder, trigger):
    package = ROOT / folder
    files = {f.relative_to(package).as_posix() for f in package.rglob("*") if f.is_file()}
    allowed = {"SKILL.md", "references/usage.md"} if package == FABLE else {"SKILL.md"}
    assert files == allowed
    text = (package / "SKILL.md").read_text(encoding="utf-8")
    fields, body = frontmatter(text)
    assert trigger in fields["description"] and fields["license"] == "MIT"
    assert len(f'{fields["name"]}: {fields["description"]}') <= 80
    assert all((package / f).stat().st_size <= 1600 for f in files)
    assert re.findall(r"^## (.+)", body, re.M) == ["When to Use", "Procedure", "Pitfalls", "Verification"]
    assert not re.search(r"(?m)^(hooks|allowed-tools|context|metadata):|!`|@.*SKILL\.md", text)
    if package.name in {"claude-fable-advisor", "model-council"}:
        assert "disable-model-invocation: true" in text


def test_recipes_are_not_more_installed_skills():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for name in ("dream-loop", "poteto-mode"):
        path = f"workflows/{name}.md"
        assert path in readme and (ROOT / path).stat().st_size <= 2000
        assert not list(ROOT.glob(f"*/{name}/SKILL.md"))
    for folder in PACKAGES:
        assert f"({folder}/SKILL.md)" in readme
    assert "npx --yes skills@1.12.2 use kvnloo/kvnloo-skills@find-existing" in readme
    assert set(re.findall(r"npx --yes (skills\S*)", readme)) == {"skills@1.12.2"}
