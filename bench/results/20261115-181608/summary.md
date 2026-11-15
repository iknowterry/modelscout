# ModelScout benchmark results

Main model `opus` · ModelScout 0.3.11 · 2.1.319 (Claude Code) · 3 run(s) per task and arm · started 2026-11-15T18:16:08

**Overall:** $2.25 → $2.36 over 12 tasks (**5% more**). Pass rate 36/36 without ModelScout, 36/36 with it. Cross-check with Claude Code's own cost figures: 1% more.

| Tier | Tasks | Without ModelScout | With ModelScout | Saved | Pass (without → with) |
|---|---|---|---|---|---|
| T1 mechanical | 4 | $0.65 | $0.62 | 5% | 12/12 → 12/12 |
| T2 standard | 5 | $0.95 | $1.10 | -15% | 15/15 → 15/15 |
| T3 hard | 3 | $0.64 | $0.64 | 1% | 9/9 → 9/9 |

| Task | Tier | Size | Without | With | Saved | Pass without | Pass with | Subagents (with) |
|---|---|---|---|---|---|---|---|---|
| t1-docstrings | T1 | small | $0.13 | $0.13 | -5% | 3/3 | 3/3 | 0.7 |
| t1-rename-function | T1 | small | $0.15 | $0.12 | 17% | 3/3 | 3/3 | 0.7 |
| t1-tax-config | T1 | small | $0.18 | $0.19 | -7% | 3/3 | 3/3 | 0.3 |
| t1-type-hints | T1 | small | $0.20 | $0.18 | 14% | 3/3 | 3/3 | 0.3 |
| t2-cancel-crash | T2 | small | $0.10 | $0.17 | -60% | 3/3 | 3/3 | 0.7 |
| t2-cli-low-stock | T2 | small | $0.15 | $0.18 | -18% | 3/3 | 3/3 | 1.0 |
| t2-csv-category | T2 | small | $0.21 | $0.21 | -4% | 3/3 | 3/3 | 0.7 |
| t2-inventory-search | T2 | small | $0.15 | $0.16 | -9% | 3/3 | 3/3 | 1.0 |
| t2-report-tests | T2 | small | $0.34 | $0.38 | -10% | 3/3 | 3/3 | 1.0 |
| t3-atomic-order-placement | T3 | small | $0.24 | $0.20 | 16% | 3/3 | 3/3 | 0.0 |
| t3-dedupe-price-parsing | T3 | small | $0.28 | $0.29 | -2% | 3/3 | 3/3 | 1.0 |
| t3-discount-stacking | T3 | small | $0.11 | $0.14 | -23% | 3/3 | 3/3 | 0.0 |

Where the money went with ModelScout: `claude-opus-5-5` 72%, `claude-sonnet-5-5` 28%, `claude-haiku-5-5` 1%

Method: same tasks, same main model, fresh copy of the sample project per run; cost = every API request in the main session and its subagents, priced per request with models.dev prices (identical for both arms), so the main model's briefing and checking are included. Pass = hidden tests and the project's own tests both pass.
