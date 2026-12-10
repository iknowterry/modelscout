# ModelScout benchmark results

Main model `sonnet` · ModelScout 0.3.12 · 2.1.319 (Claude Code) · 5 run(s) per task and arm · started 2026-12-10T12:02:45

**Overall:** $0.19 → $0.21 over 2 tasks (**10% more**). Pass rate 7/10 without ModelScout, 9/10 with it. Cross-check with Claude Code's own cost figures: 10% more.

| Tier | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| T2 standard | 1 | $0.07 | $0.08 | 7% more | 2/5 → 4/5 |
| T3 hard | 1 | $0.11 | $0.13 | 12% more | 5/5 → 5/5 |

| Task | Tier | Size | Without | With | Saved | Pass without | Pass with | Subagents (with) |
|---|---|---|---|---|---|---|---|---|
| t2-csv-category | T2 | small | $0.07 | $0.08 | -7% | 2/5 | 4/5 | 0.0 |
| t3-dedupe-price-parsing | T3 | small | $0.11 | $0.13 | -12% | 5/5 | 5/5 | 0.0 |

Where the money went with ModelScout: `claude-sonnet-5-5` 100%

Method: same tasks, same main model, fresh copy of the sample project per run; cost = every API request in the main session and its subagents, priced per request with models.dev prices (identical for both arms), so the main model's briefing and checking are included. Pass = hidden tests and the project's own tests both pass.
