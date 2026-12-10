# Changelog

## [0.3.13] - 2026-12-10

Benchmark (round 5, 16 tasks × 3 runs): Opus main 5% cheaper overall, 48/48 passing in both arms; Sonnet main 8% cheaper, T1 jobs 31% cheaper. The extra first-request prompt tokens on T2/T3 jobs fell from ~1,900 to ~980. A Sonnet re-run of the two tasks that failed showed the same pass rate with and without ModelScout (13/16).

### Changed
- Prompts hinted T2/T3 in Claude Code get a short block (~1,300 characters instead of ~3,700) when no T2/T3 handoff can pay for the main model, which on Claude is always. In round 4 the extra prompt tokens on such tasks cost 3–4% more than no ModelScout; the work stays on the main model either way. The short block keeps the full T1 handoff procedure, for mechanical jobs the keyword hint misses, and the up-tier route. T1 and T4 hints, ask/stay defaults, learned bumps and other hosts keep the full block

## [0.3.12] - 2026-12-10

Benchmark (Opus main, 16 tasks × 3 runs, round 4): 8% cheaper overall with ModelScout, T1 jobs 30% cheaper, 48/48 passing in both arms.

### Fixed
- Long mechanical prompts (renames, docstrings, type hints) were hinted T2 because the T1 keywords only counted under 400 characters, so they were never handed off. Strong T1 words (rename, typo, reformat, docstrings, type hints, …) now count at any length; weak ones (format, sort, convert, csv, summarize, …) still only in short prompts. T1 runs handed off to Haiku in 12 of 15 benchmark runs, up from 6 of 18
- The "1–2 tool-call job" exception is now defined (one edit or command without reading files first; read + edit + test is not one), so the main model stops keeping small multi-step jobs
- The card example said "~1/5 of Opus"; it now uses the real ratio from the handoff rule (e.g. "~2% of Opus")
- When the prompt hook can't tell the main model (headless `claude -p`, or a session's first prompt), the handoff rule used to fall back to a vague "about a tenth of your price" sentence, and the model misjudged Haiku's price and kept every job. The block now spells the rule out per possible main model (Sonnet, Opus, Fable) with real price ratios

### Changed
- **Handoffs now have to pay for themselves.** Two benchmark runs (Opus main) found that handing work to Sonnet costs more than doing it on Opus: 16% more on small jobs and 22% more on large ones. Briefing and checking a subagent costs about 60% of doing the job, and a cold subagent re-reads the project. Haiku handoffs cost 33–45% less. The prompt block now works out, per tier and from live prices, whether a handoff can pay. Only a model at about a tenth of the main model's price or less qualifies, and it then takes every job past 1–2 steps. For any other cheaper tier, the main model itself becomes the best fit, so the card says "doing it here"
- Clearer tier definitions in the block. In the benchmark, a behaviour-preserving refactor was tiered T2 and sent to Sonnet

### Added
- `bench/`: a reproducible benchmark. It runs 16 tasks (T1–T3, 12 small and 4 large) with ModelScout off and on, on the same main model in fresh project copies. Cost is measured net from the main session and subagent transcripts, and quality from hidden tests. A run counts only if its isolation checks pass. Results are kept as one JSON file per run
- The benchmark fingerprints the plugin files at start and marks any run invalid if they change mid-run
- `MODELSCOUT_STATE_DIR` moves ModelScout's settings and outcome log (used by the benchmark). `modelscout: savings` skips benchmark sessions

## [0.3.11] - 2026-11-13

### Added
- Grok Build host (beta). The package installs as a Grok plugin, and `modelscout: grok setup` writes `~/.grok/rules/modelscout.md`, because Grok discards prompt-hook context. That file is refreshed at session start and on settings changes, and only if ModelScout wrote it. Picks use Grok's plain xAI models plus custom `[model.*]` entries priced from the catalog. Routing goes through `spawn_subagent`'s `model` argument. Hooks recognise Grok via `GROK_SESSION_ID`, and the prompt hook stays silent there except for `modelscout:` commands
- Discovery detects Azure OpenAI, AWS Bedrock and Google Vertex AI from environment variables alone (no cloud API calls) and lists the models.dev catalog for each, marked as not your actual deployments

## [0.3.10] - 2026-11-12

### Fixed
- The card instructions now tell the model to run `outcomes.py weak` when it had to redo a routed subagent's work. In 0.3.9 only `SKILL.md` said so, and the block tells the model not to load the skill, so weak results were only recorded when you typed `modelscout: weak`

### Changed
- README: a section on how ModelScout learns from weak results, and an updated roadmap
- Plugin descriptions mention learning from weak results

## [0.3.9] - 2026-11-12

### Added
- The model catalog keeps itself fresh. New models and prices show up with no manual step.
  - **Claude Code, Codex and Gemini CLI:** when the catalog is more than 7 days old, the session-start hook refreshes it in the background with one public GET to models.dev (no keys). A failed attempt waits 6 hours before retrying.
  - **Hermes:** ModelScout merges in Hermes's own `models_dev_cache.json`, which Hermes keeps fresh, and makes no network calls.
- New `scripts/catalog.py`, one catalog loader for picks and savings prices. It merges the files per model, and the newer file wins.
- New commands:
  - `modelscout: refresh` updates the catalog now. On Hermes it reports the age of Hermes's cache instead.
  - `modelscout: catalog off` / `catalog on` turns the background refresh off or back on.
  - `modelscout: status` now shows the catalog's age.
- Regression tests in `tests/test_catalog.py`
- Outcome tracking, the first step toward routing that learns. ModelScout records how each routed subagent ended, in `~/.claude/modelscout-outcomes.jsonl`. It stores the tier, model and status only, no goal text.
  - Three statuses: `ok` (finished), `weak` (poor result) and `error` (usage limit, outage, denied permission, interrupt). Only `weak` counts against a model; errors are neutral.
  - Claude Code: hooks on the Agent tool and on `SubagentStop`. A background agent is recorded as pending at launch and resolved when it stops.
  - Hermes: a new `subagent_stop` hook; the child's model is read from `state.db`.
  - `modelscout: weak` marks the last finished result as poor, and the main model runs `outcomes.py weak` when it had to redo the work. `modelscout: outcomes` lists the outcomes per tier and model.
- Routed subagents are now tagged with their tier: `ModelScout: T1 · <goal>`
- Routing that learns from those outcomes. When a model's recent results for a tier are weak (at least 3 finished in the last 30 days, 40% or more weak, counting the 20 most recent), that tier moves one step up, for example T1 from Haiku to Sonnet. The card instructions say why in one "Learned:" line, and `modelscout: status` lists it.
  - It is keyed by tier and model, so errors never trigger it, and it expires on its own after 30 days so the cheaper model gets another try.
  - On Hermes, where routing uses your own named routes, the line tells the model which route's model to avoid.
  - `modelscout: forget` clears what was learned; `modelscout: reset` does too.

### Fixed
- The catalog fetch works on Python builds without root certificates (python.org builds on macOS): it falls back to `curl`
- Picks: Opus-class models priced at exactly $20 were treated as T2, so T3 work went to the frontier model. $20 and above is now the frontier band: T4 is the newest model in it, and T3 is the newest one priced below T4
- Picks: a provider whose current flagship is cheap (no $20+ model in the last 6 months) now uses that flagship for T3 and T4 instead of an older, pricier model
- Picks: the filter for dated snapshots and `-pro-N` models never matched (a regex typo); it now works, and also drops moving `-latest` aliases
- Picks: an inventory whose models have no prices now falls back to the catalog instead of giving no picks
- Security: model ids from the catalog and inventory are checked before they reach the prompt block; anything that is not plain id text is dropped
- Security: model ids in the outcomes log get the same check, when written and again when read, so `status` and `outcomes` never print anything else
- Security: `discover-models.sh` passes API keys to `curl` through owner-only header files, not command-line arguments
- `discover-models.sh` refreshes the catalog through `catalog.py`, which validates it, instead of overwriting it with whatever came back
- The hook no longer reads typed text such as "Set model to haiku…" as a model switch, and prefers a model named in the hook payload over the transcript guess
- Prompts that start with a file path or an HTML tag are no longer skipped as slash commands or harness messages
- "audit" and "code review" prompts are hinted as T3
- The "ModelScout active" notice is no longer repeated after a resume or compaction
- Savings: context-tiered prices (for example Haiku 5.5 above 100K) are applied per request for Claude Code subagents

## [0.3.8] - 2026-11-12

First end-to-end run on a real Hermes setup (`gpt-6-sol` on a Codex subscription, `advanced-delegation` model routes): a T1 rename was routed to a `gpt-6-luna` child on the `light` route and verified by the main model.

### Fixed
- Savings: Hermes children were never counted, because Hermes titles them `Subagent: ModelScout: …` and the scan only checked the title start. It now checks the cleaned title and the child's goal. Regression test in `tests/test_savings_hermes.py`
- Hermes: the card instructions now point the model at the `delegate_task` model routes (`option`) instead of "see the modelscout skill", which sent it off to load the skill, read config files and run scripts first
- Hermes: price-band picks now follow the current model's provider (OpenAI, Anthropic or Gemini) instead of giving none
- T4 pick is now the newest frontier-priced model, not simply the most expensive (which picked old `-pro` models)
- On non-Claude hosts the card goes at the top of the final reply when the model calls tools before writing any text

## [0.3.7] - 2026-11-12

### Added
- Native Hermes Agent plugin (`plugin.yaml` + `__init__.py`). It registers:
  - the `pre_llm_call` card hook in-process (no `config.yaml` edit needed);
  - the `modelscout:modelscout` skill;
  - a `/modelscout` slash command.
  Settings commands are answered without a model call. Passes `hermes plugins validate` and `hermes plugins doctor --ci` on Hermes v0.23.0
- `plugins/modelscout/README.md`: plugin page text with full disclosures
- `savings.py`: `text_report()` for in-process use; honours `HERMES_HOME`

### Changed
- The hook loads `prefs.py` / `savings.py` by path under private module names (no `sys.path` edits, no subprocess for `savings`)
- `modelscout: status` now says "ModelScout settings" instead of "settings saved"
- `discover-models.sh` sends the Gemini key in the `x-goog-api-key` header instead of the URL

### Fixed
- Only recognised settings (`auto`, `status`, `T1 stay`…) count as `modelscout:` commands. Before, a delegated goal such as "ModelScout: rename the field…" was blocked as a settings command, so the routed task never ran (all hosts)
- Hermes: a `subagent_start` hook marks delegated children, so a child never gets a card or re-routes the task it was given
- Regression tests in `tests/test_commands.py`

## [0.3.6] - 2026-11-06

### Added
- Plugin icon (telescope with a sparkle on an indigo → violet → cyan gradient) in `plugins/modelscout/assets/`: `icon.svg`, `icon-dark.svg` and a 512×512 `icon.png`
- Claude Code manifest: `icon`, `repository`, `documentationUrl` and `supportUrl`
- Codex / ChatGPT plugin page: `logo`, `logoDark`, `composerIcon`, `brandColor`, `websiteURL` (it showed "Unavailable"), `developerName`, short and long descriptions, and three suggested prompts

## [0.3.5] - 2026-11-06

### Fixed
- Short follow-ups that open with an acknowledgement plus a brief clause ("yes, test it", "ok, go on", "no, use postgres instead", "ได้เลย ทดสอบด้วย") no longer get a routing card. A prompt counts as a follow-up when it is 30 characters or less and has at most 3 words after the acknowledgement; task keywords still win, and "sure, write a poem about cats" still counts as a new task ([#1](https://github.com/iknowterry/modelscout/issues/1), reported by @Kanyarit)

### Added
- `tests/test_is_trivial.py`: regression cases for the follow-up filter (`python3 -m unittest discover tests`)

## [0.3.4] - 2026-11-06

### Added
- Savings report reads Hermes Agent's session database (`~/.hermes/state.db`, read-only): delegated child sessions whose goal starts with `ModelScout:`, with per-model token usage and run time
- Savings are now compared by price, not by Claude model family, so OpenAI, Gemini and mixed-provider routes (e.g. GPT → Claude) are priced correctly from the models.dev catalog

### Changed
- New positioning everywhere (README, skill, manifests): ModelScout knows which models you actually have, picks the right one for every task, and proves what that saved, across every agent
- On non-Claude hosts (Hermes `delegate_task`), the routing rule tags delegated goals with `ModelScout:` so savings can be measured

## [0.3.3] - 2026-11-06

### Added
- Hermes Agent support:
  - `hermes skills install iknowterry/modelscout/plugins/modelscout/skills/modelscout` installs the skill; Hermes's security scan rates it SAFE
  - The prompt hook understands Hermes's `pre_llm_call` shell-hook payload and replies in Hermes's `{"context": …}` format, using the current model reported in the payload
  - Tested with Hermes v0.22.7

## [0.3.2] - 2026-11-06

### Changed
- The per-task card now stands out from normal replies: a quote block with a code-styled `🔭 ModelScout` badge, bold tier, highlighted model names and a ⚡ action line (Claude Code, Codex, Gemini and claude.ai)

## [0.3.1] - 2026-11-05

### Fixed
- Savings report showed 0 min of run time for subagents that ran in the background; duration now falls back to the subagent log's own timestamps
- Run times under a minute are shown in seconds

## [0.3.0] - 2026-11-05

### Added
- Per-task ModelScout card on every new task: tier, best-fit model, a one-line reason, and what happens next, in the user's language
- Default `auto` mode routes each mismatched task straight to a best-fit subagent, up-tier (Opus) as well as down (Haiku/Sonnet), then verifies the result
- `ask` mode popup: Run in subagent / Stay / Always subagent for this tier / Always stay for this tier
- Per-tier defaults (`modelscout: T1 stay`, `modelscout: T3 ask`) that override the mode; new `inform` and `off` modes
- `/modelscout:prefs` command: view and change defaults through a popup
- `scripts/prefs.py`: the single writer of the profile; keeps other fields like declared subscriptions
- Current-model detection from the session transcript, including `/model` changes made mid-session

- Measured savings report: `modelscout: savings` or `scripts/savings.py` reads Claude Code transcripts and reports tokens on lighter models, the cost-weighted % saved (= share of quota freed for subscribers), main-model budget freed, and measured run time. API messages are deduplicated, and every price used is named
- Cross-host packaging based on the open Agent Skills standard:
  - Codex CLI and the ChatGPT desktop app install with `codex plugin marketplace add iknowterry/modelscout` (root `plugin.json` plus `.agents/plugins/marketplace.json`)
  - Gemini CLI gets `gemini-extension.json` and `BeforeAgent` hook support
- Host-aware hook output (JSON `additionalContext` everywhere); Codex and Gemini get price-band model picks from the user's inventory or the catalog

### Changed
- Repo layout: the plugin now lives in `plugins/modelscout/`, and the skill is self-contained (`references/heuristics.md`, `scripts/`), so a standalone skill install works on any host
- SKILL.md follows the agentskills.io spec (license, compatibility, metadata) and is written by host capability rather than for Claude only
- Removed the paste-in Codex and Gemini adapters; native plugin and skill installs replace them
- The hook now injects a compact block on every new task prompt instead of once per session, so ModelScout stays active in long sessions and after compaction
- `modelscout: …` settings commands are handled inside the hook: saved instantly, with no model turn
- Short follow-ups ("yes", "continue", "ต่อเลย") never trigger a card
- Legacy `"mode": "suggest"` profiles are read as `ask`

## [0.2.1] - 2026-07-17

### Added
- SessionStart hook: announces "ModelScout active" in the first working reply so users see it running from prompt one
- Always-on tier receipts by default ("T2 — model fits" on every real task); "modelscout: quiet receipts" reverts to mismatch-only
- Stronger (MANDATORY) instruction framing so per-task tier classification is never skipped

## [0.2.0] - 2026-07-09

### Added
- Proactive mode: suggest model switches via hooks without being asked, with one-line nudges on mismatches and popup prompts on large ones
- Auto mode: automatically route mechanical tasks to right-sized subagents based on task complexity
- Mode configuration via ~/.claude/modelscout-profile.json with "Always auto-route" toggle
- Hook auto-registration for plugin installs

## [0.1.0] - 2026-07-09

### Added
- Inventory-grounded AI model recommendations based on user's API keys and subscriptions
- Core discovery script supporting Anthropic, OpenAI, Gemini, and OpenRouter
- T1-T4 task-tier heuristics with price-band mapping and honesty rules
- Claude Code adapter with subagent routing and /model advice command
- Adapters for Codex AGENTS.md, Gemini CLI, and ChatGPT Custom GPT
- No-key path: declared subscriptions via ~/.claude/modelscout-profile.json
- Live pricing data integration from models.dev
