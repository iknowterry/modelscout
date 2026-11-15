# ModelScout benchmark results

Main model `opus` · ModelScout 0.3.11 · 2.1.319 (Claude Code) · 1 run(s) per task and arm · started 2026-11-15T18:12:56

**Overall:** $0.15 → $0.10 over 1 tasks (**29% less**). Pass rate 1/1 without ModelScout, 1/1 with it. Cross-check with Claude Code's own cost figures: 29% less.

| Tier | Tasks | Without ModelScout | With ModelScout | Saved | Pass (without → with) |
|---|---|---|---|---|---|
| T1 mechanical | 1 | $0.15 | $0.10 | 29% | 1/1 → 1/1 |

| Task | Tier | Without | With | Saved | Pass without | Pass with | Subagents (with) |
|---|---|---|---|---|---|---|---|
| t1-rename-function | T1 | $0.15 | $0.10 | 29% | 1/1 | 1/1 | 1.0 |

Where the money went with ModelScout: `claude-opus-5-5` 93%, `claude-haiku-5-5` 7%

Method: same tasks, same main model, fresh copy of the sample project per run; cost = every API request in the main session and its subagents, priced per request with models.dev prices (identical for both arms), so the main model's briefing and checking are included. Pass = hidden tests and the project's own tests both pass.
