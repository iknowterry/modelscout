# ModelScout benchmark results

Main model `opus` · ModelScout 0.3.12 · 2.1.319 (Claude Code) · 3 run(s) per task and arm · started 2026-12-10T09:10:12

**Overall:** $4.88 → $4.63 over 16 tasks (**5% less**). Pass rate 48/48 without ModelScout, 48/48 with it. Cross-check with Claude Code's own cost figures: 5% less.

| Tier | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| T1 mechanical | 5 | $1.44 | $1.06 | 27% less | 15/15 → 15/15 |
| T2 standard | 8 | $2.60 | $2.74 | 5% more | 24/24 → 24/24 |
| T3 hard | 3 | $0.83 | $0.83 | 0% less | 9/9 → 9/9 |

| Job size | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| small | 12 | $2.75 | $2.58 | 6% less | 36/36 → 36/36 |
| large | 4 | $2.12 | $2.05 | 4% less | 12/12 → 12/12 |

| Task | Tier | Size | Without | With | Saved | Pass without | Pass with | Subagents (with) |
|---|---|---|---|---|---|---|---|---|
| l1-docs-and-hints | T1 | large | $0.52 | $0.28 | 46% | 3/3 | 3/3 | 1.0 |
| l1-rename-price-cents | T1 | large | $0.35 | $0.35 | 1% | 3/3 | 3/3 | 0.0 |
| t1-docstrings | T1 | small | $0.17 | $0.15 | 14% | 3/3 | 3/3 | 1.0 |
| t1-rename-function | T1 | small | $0.17 | $0.12 | 28% | 3/3 | 3/3 | 1.0 |
| t1-type-hints | T1 | small | $0.23 | $0.16 | 32% | 3/3 | 3/3 | 1.0 |
| l2-returns-module | T2 | large | $0.55 | $0.53 | 3% | 3/3 | 3/3 | 0.0 |
| l2-test-suite | T2 | large | $0.70 | $0.89 | -26% | 3/3 | 3/3 | 0.0 |
| t2-cancel-crash | T2 | small | $0.12 | $0.15 | -25% | 3/3 | 3/3 | 0.0 |
| t2-cli-low-stock | T2 | small | $0.17 | $0.16 | 7% | 3/3 | 3/3 | 0.0 |
| t2-csv-category | T2 | small | $0.29 | $0.24 | 16% | 3/3 | 3/3 | 0.0 |
| t2-inventory-search | T2 | small | $0.15 | $0.14 | 3% | 3/3 | 3/3 | 0.0 |
| t2-report-tests | T2 | small | $0.40 | $0.42 | -7% | 3/3 | 3/3 | 0.0 |
| t2-tax-config | T2 | small | $0.23 | $0.21 | 8% | 3/3 | 3/3 | 0.0 |
| t3-atomic-order-placement | T3 | small | $0.30 | $0.32 | -4% | 3/3 | 3/3 | 0.0 |
| t3-dedupe-price-parsing | T3 | small | $0.36 | $0.36 | 2% | 3/3 | 3/3 | 0.0 |
| t3-discount-stacking | T3 | small | $0.17 | $0.16 | 7% | 3/3 | 3/3 | 0.0 |

Where the money went with ModelScout: `claude-opus-5-5` 99%, `claude-haiku-5-5` 1%

Method: same tasks, same main model, fresh copy of the sample project per run; cost = every API request in the main session and its subagents, priced per request with models.dev prices (identical for both arms), so the main model's briefing and checking are included. Pass = hidden tests and the project's own tests both pass.
