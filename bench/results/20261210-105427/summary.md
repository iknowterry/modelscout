# ModelScout benchmark results

Main model `sonnet` · ModelScout 0.3.12 · 2.1.319 (Claude Code) · 3 run(s) per task and arm · started 2026-12-10T10:54:27

**Overall:** $2.02 → $1.86 over 16 tasks (**8% less**). Pass rate 48/48 without ModelScout, 46/48 with it. Cross-check with Claude Code's own cost figures: 7% less.

| Tier | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| T1 mechanical | 5 | $0.65 | $0.45 | 31% less | 15/15 → 15/15 |
| T2 standard | 8 | $1.13 | $1.18 | 4% more | 24/24 → 23/24 |
| T3 hard | 3 | $0.24 | $0.23 | 3% less | 9/9 → 8/9 |

| Job size | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| small | 12 | $0.93 | $0.89 | 3% less | 36/36 → 34/36 |
| large | 4 | $1.10 | $0.97 | 12% less | 12/12 → 12/12 |

| Task | Tier | Size | Without | With | Saved | Pass without | Pass with | Subagents (with) |
|---|---|---|---|---|---|---|---|---|
| l1-docs-and-hints | T1 | large | $0.27 | $0.11 | 59% | 3/3 | 3/3 | 1.0 |
| l1-rename-price-cents | T1 | large | $0.16 | $0.15 | 7% | 3/3 | 3/3 | 0.0 |
| t1-docstrings | T1 | small | $0.06 | $0.07 | -15% | 3/3 | 3/3 | 1.0 |
| t1-rename-function | T1 | small | $0.08 | $0.06 | 22% | 3/3 | 3/3 | 1.0 |
| t1-type-hints | T1 | small | $0.09 | $0.07 | 26% | 3/3 | 3/3 | 1.0 |
| l2-returns-module | T2 | large | $0.25 | $0.25 | -0% | 3/3 | 3/3 | 0.0 |
| l2-test-suite | T2 | large | $0.43 | $0.47 | -9% | 3/3 | 3/3 | 0.0 |
| t2-cancel-crash | T2 | small | $0.05 | $0.05 | -3% | 3/3 | 3/3 | 0.0 |
| t2-cli-low-stock | T2 | small | $0.06 | $0.06 | -2% | 3/3 | 3/3 | 0.0 |
| t2-csv-category | T2 | small | $0.08 | $0.08 | -4% | 3/3 | 2/3 | 0.0 |
| t2-inventory-search | T2 | small | $0.05 | $0.05 | -5% | 3/3 | 3/3 | 0.0 |
| t2-report-tests | T2 | small | $0.15 | $0.15 | -4% | 3/3 | 3/3 | 0.0 |
| t2-tax-config | T2 | small | $0.07 | $0.06 | 11% | 3/3 | 3/3 | 0.0 |
| t3-atomic-order-placement | T3 | small | $0.07 | $0.06 | 3% | 3/3 | 3/3 | 0.0 |
| t3-dedupe-price-parsing | T3 | small | $0.12 | $0.11 | 6% | 3/3 | 2/3 | 0.0 |
| t3-discount-stacking | T3 | small | $0.06 | $0.06 | -2% | 3/3 | 3/3 | 0.0 |

Where the money went with ModelScout: `claude-sonnet-5-5` 97%, `claude-haiku-5-5` 3%

Quality regressions (lower pass rate with ModelScout): t2-csv-category, t3-dedupe-price-parsing

Method: same tasks, same main model, fresh copy of the sample project per run; cost = every API request in the main session and its subagents, priced per request with models.dev prices (identical for both arms), so the main model's briefing and checking are included. Pass = hidden tests and the project's own tests both pass.
