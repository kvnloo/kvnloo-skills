# kvnloo-skills

Hermes skills for inference benchmarking, adaptive research, isolated Hyprland UI testing, and engineering verification, search and performance work. Install one at a time.

## Skills

| Task | Skill | Platforms | Prerequisites |
|---|---|---|---|
| Check whether Fable actually reviewed a decision in Claude Code | [claude-fable-advisor](software-development/claude-fable-advisor/SKILL.md) | linux, macos, windows | Explicit invocation; [deprecated advisor feature](https://code.claude.com/docs/en/advisor) for new runs, optional local jq for audits |
| Profile and validate a model-serving speedup with parity and ABBA gates | [inference-opt](software-development/inference-opt/SKILL.md) | linux, macos | Python 3.11+, the target project's runtime, hardware and real weights |
| Plan adaptive research that tests rival hypotheses | [abab-meta-research](research/abab-meta-research/SKILL.md) | linux, macos, windows | Terminal; `/learn` and parallel workers are optional |
| Preregister experiments and keep a hash-chained results ledger | [experiment-ledgers](research/experiment-ledgers/SKILL.md) | linux, macos | Python 3.11+ |
| Inventory local Git state and verify nothing was lost (read-only) | [git-evidence-preservation](software-development/git-evidence-preservation/SKILL.md) | linux, macos | Python 3.11+, `git` |
| Verify a local GLB's hash and integrity before a viewer shows it | [local-gltf-review](creative/local-gltf-review/SKILL.md) | linux, macos | Python 3.11+; Three.js only for your own viewer |
| Render browser animations to video with seek-vs-sequential frame parity | [deterministic-browser-film-render](creative/deterministic-browser-film-render/SKILL.md) | linux, macos | Node 18+, ffmpeg, a headless browser for real captures |
| Test Hyprland UIs without stealing focus | [hyprland-ui-testing](linux-system-admin/hyprland-ui-testing/SKILL.md) | linux | Hyprland session, `hyprctl`; headed lane needs your own `GUI_E2E_DISPLAY_SCRIPT` |
| Check a finished task against the real artifact, with a negative control | [principle-prove-it-works](software-development/principle-prove-it-works/SKILL.md) | linux, macos | Shell, `git`, a disposable fixture directory |
| Replay others' claims at the exact revision in disposable worktrees | [overnight-independent-verification](software-development/overnight-independent-verification/SKILL.md) | linux, macos | Local clone, `git`; read-only |
| Speed up a non-model hot path with differential tests, A/A null and consumer benchmarks | [code-performance-hill-climb](software-development/code-performance-hill-climb/SKILL.md) | linux, macos | A profiler, a test runner, a quiet machine |
| Find files or disk use with bounded, read-only searches | [bounded-filesystem-search](devops/bounded-filesystem-search/SKILL.md) | linux, macos | POSIX `find`/`du`/`grep`, `timeout` |
| Write replies that separate written, tested and live | [plain-talk](productivity/plain-talk/SKILL.md) | linux, macos | None |
| Audit repo architecture, feature lineage and extraction seams from committed evidence (read-only) | [repository-architecture-audits](software-development/repository-architecture-audits/SKILL.md) | linux, macos, windows | Local clone, `git`; read-only |
| Sandbox agent-driven optimization loops so proposals cannot game the evaluator | [secure-autonomous-experimentation](software-development/secure-autonomous-experimentation/SKILL.md) | linux, macos | `git`; Bubblewrap or a container for proposal runs |
| Issue an immutable review verdict bound to a file-hash manifest | [fail-closed-code-review](software-development/fail-closed-code-review/SKILL.md) | linux, macos, windows | `git`; the repo's check-only linters and tests |
| Find, attribute and resume prior coding sessions from live repo state | [coding-session-continuity](software-development/coding-session-continuity/SKILL.md) | linux, macos, windows | `git`; your harness's local session history |
| Judge a visual build against prior captures and a target bar, with labels-hidden juries | [comparative-visual-build-audits](software-development/comparative-visual-build-audits/SKILL.md) | linux, macos, windows | Captures of the prior, candidate and target builds |
| Converge many agents' work into one verified release candidate with a ship call | [multi-agent-release-readiness](software-development/multi-agent-release-readiness/SKILL.md) | linux, macos, windows | `git`; the repo's test and release gates |

The six `software-development` skills are generalized from the author's private skill notes. They link to [pstack](https://github.com/cursor/plugins/tree/main/pstack) (Lauren Tan, MIT) and [superpowers](https://github.com/obra/superpowers) (MIT) for overlapping basics instead of copying them.

Example prompts:

- "Use inference-opt to check whether this MLX decode patch is a real speedup."
- "Use abab-meta-research to test two rival explanations for this regression."
- "Use hyprland-ui-testing to verify this overlay's placement without touching my focus."
- "Use principle-prove-it-works to confirm this fix with a negative control before I merge."
- "Use overnight-independent-verification to replay these three claims at their exact commits."
- "Use code-performance-hill-climb to find and prove a faster path for this parser loop."
- "Use bounded-filesystem-search to find which repo holds this config file."
- "Use plain-talk to rewrite this status update so it says what is tested and what is live."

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
