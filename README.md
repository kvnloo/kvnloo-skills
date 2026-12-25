# kvnloo-skills

Pick the problem you have. Use one skill in the current conversation, or install it if the problem keeps coming back. There is no required bundle.

## Start with one task

| What you want to ask | Skill | What you get |
|---|---|---|
| “Do we already have an export tool under another name?” | [find-existing](productivity/find-existing/SKILL.md) | A working path to reuse, a place to extend, or a specific gap. Start with a scoped checkout. |
| “Why did this come back after two fixes?” | [recurring-failure](devops/recurring-failure/SKILL.md) | A test separating the original failure from whatever multiplies it. Bring two incidents and a healthy comparison. |
| “Have two models challenge this migration plan.” | [model-council](research/model-council/SKILL.md) | Independent answers, one exchange, then the test that settles the disagreement. Requires approved reviewers. |
| “Did Fable actually review this change?” | [claude-fable-advisor](software-development/claude-fable-advisor/SKILL.md) | Separate a requested Claude Code consultation from a completed review. [Deprecated feature](https://code.claude.com/docs/en/advisor); audit existing runs without making new calls. |

**Try it without installing.** Open the linked file and copy its instructions, or print a single prompt with the [skills CLI](https://github.com/vercel-labs/skills):

```bash
npx --yes skills@1.12.2 use kvnloo/kvnloo-skills@find-existing
```

Read the prompt before using it. The CLI may download and cache files, but this adds no skill to future chats.

**Two copy-and-paste workflows** (not indexed as skills): [Dream Loop: one visual round](workflows/dream-loop.md) and [Poteto Mode: break a run of failed fixes](workflows/poteto-mode.md). Each links to the original project. Neither installs it.

## Skills

| Task | Skill | Platforms | Prerequisites |
|---|---|---|---|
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

For shared engineering practices, see [pstack](https://github.com/cursor/plugins/tree/main/pstack) (Lauren Tan, MIT) and [superpowers](https://github.com/obra/superpowers) (MIT). Neither is bundled here.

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

For repeat use, install a single skill. Choose **one** command. The first two limit discovery to a project; the third installs for your default Hermes user. Replace `find-existing` with the name you need.

```bash
# Claude Code, current project
npx --yes skills@1.12.2 add kvnloo/kvnloo-skills --skill find-existing -a claude-code -p --copy

# Hermes, current Git project (review the project trust note below)
npx --yes skills@1.12.2 add kvnloo/kvnloo-skills --skill find-existing -a hermes-agent -p --copy

# Hermes, user level
npx --yes skills@1.12.2 add kvnloo/kvnloo-skills --skill find-existing -a hermes-agent -g --copy
```

Hermes only loads [project skills](https://hermesagent.com/docs/user-guide/features/skills#project-local-skills) from trusted repos. Review **all** project skills before running `hermes skills trust` in a repo, not just the one you added. Project skills can override user skills of the same name. To browse instead, use `npx --yes skills@1.12.2 add kvnloo/kvnloo-skills --list`.

### What enters context?

- In Hermes, a visible installed skill adds a name and short description to the index. The body loads on selection, not on every turn. A reference is a separate read. Don't preload a bundle or point discovery at this entire checkout.
- The four starter skills above are Markdown only. Each entry file is capped at 1,600 bytes. Only the Fable audit has an optional reference (a local jq check). No background jobs, hooks, model calls on install or automatic cross-loading.
- Claude Code's council and advisor entries use `disable-model-invocation: true`: invoke them explicitly. Other clients can route differently. A skill is guidance, not a permissions boundary. Use the one-off path for no persistent index entry.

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
