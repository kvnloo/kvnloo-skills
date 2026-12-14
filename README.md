# kvnloo-skills

Hermes skills for inference benchmarking, adaptive research, and isolated Hyprland UI testing. Install one at a time.

## Skills

| Task | Skill | Platforms | Prerequisites |
|---|---|---|---|
| Profile and validate a model-serving speedup with parity and ABBA gates | [inference-opt](software-development/inference-opt/SKILL.md) | linux, macos | Python 3.11+, the target project's runtime, hardware and real weights |
| Plan adaptive research that tests rival hypotheses | [abab-meta-research](research/abab-meta-research/SKILL.md) | linux, macos, windows | Terminal; `/learn` and parallel workers are optional |
| Test Hyprland UIs without stealing focus | [hyprland-ui-testing](linux-system-admin/hyprland-ui-testing/SKILL.md) | linux | Hyprland session, `hyprctl`; headed lane needs your own `GUI_E2E_DISPLAY_SCRIPT` |

Example prompts:

- "Use inference-opt to check whether this MLX decode patch is a real speedup."
- "Use abab-meta-research to test two rival explanations for this regression."
- "Use hyprland-ui-testing to verify this overlay's placement without touching my focus."

Load a skill by name, for example `skill_view(name='inference-opt')`.

## Install

List what is available:

```bash
npx --yes skills add kvnloo/kvnloo-skills --list
```

Install a single skill (Claude Code or Hermes):

```bash
npx --yes skills add kvnloo/kvnloo-skills --skill inference-opt -a claude-code -g
npx --yes skills add kvnloo/kvnloo-skills --skill inference-opt -a hermes-agent -g
```

Maintainers can instead keep one pinned, persistent checkout and link each skill directory from it. Do not use both methods for the same skill, and do not point links at a temporary copy.

## Tests

```bash
python3 -m pytest tests -q
```

## Related Public Skills & Engines

- [dream-loop](https://github.com/kvnloo/dream-loop) — Iterate on video, UI, stills, 3D and games with prefilters and swapped blind reviews. MIT.
- [taste-skill](https://github.com/kvnloo/taste-skill) — Frontend layout, typography and interaction craft. MIT fork of Leonxlnx/taste-skill.
- [world-taste](https://github.com/kvnloo/world-taste) — Art direction and visual checks for Three.js worlds. MIT fork of StarKnightt/world-taste.
- [Octave](https://github.com/kvnloo/octave) — Optional external engine for repeated optimization experiments. AGPL-3.0-or-later; installed separately, not bundled.

## Credits and license

MIT. Author: Kevin Rajan (kvnloo). `hyprland-ui-testing` started as [NousResearch/hermes-agent#102382](https://github.com/NousResearch/hermes-agent/pull/102382).
