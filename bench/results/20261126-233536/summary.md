# ModelScout benchmark results

Main model `opus` · ModelScout 0.3.11 · 2.1.319 (Claude Code) · 3 run(s) per task and arm · started 2026-11-26T23:35:36

**Overall:** $4.12 → $4.15 over 16 tasks (**1% more**). Pass rate 48/48 without ModelScout, 48/48 with it. Cross-check with Claude Code's own cost figures: 1% more.

| Tier | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| T1 mechanical | 6 | $1.43 | $1.36 | 5% less | 18/18 → 18/18 |
| T2 standard | 7 | $2.05 | $2.14 | 4% more | 21/21 → 21/21 |
| T3 hard | 3 | $0.65 | $0.65 | 1% more | 9/9 → 9/9 |

| Job size | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| small | 12 | $2.20 | $2.19 | 0% less | 36/36 → 36/36 |
| large | 4 | $1.92 | $1.96 | 2% more | 12/12 → 12/12 |

| Task | Tier | Size | Without | With | Saved | Pass without | Pass with | Subagents (with) |
|---|---|---|---|---|---|---|---|---|
| l1-docs-and-hints | T1 | large | $0.48 | $0.40 | 16% | 3/3 | 3/3 | 0.3 |
| l1-rename-price-cents | T1 | large | $0.29 | $0.33 | -16% | 3/3 | 3/3 | 0.0 |
| t1-docstrings | T1 | small | $0.14 | $0.13 | 5% | 3/3 | 3/3 | 0.7 |
| t1-rename-function | T1 | small | $0.14 | $0.14 | -1% | 3/3 | 3/3 | 0.7 |
| t1-tax-config | T1 | small | $0.18 | $0.18 | 2% | 3/3 | 3/3 | 0.0 |
| t1-type-hints | T1 | small | $0.20 | $0.18 | 12% | 3/3 | 3/3 | 0.3 |
| l2-returns-module | T2 | large | $0.49 | $0.53 | -8% | 3/3 | 3/3 | 0.0 |
| l2-test-suite | T2 | large | $0.66 | $0.69 | -5% | 3/3 | 3/3 | 0.0 |
| t2-cancel-crash | T2 | small | $0.12 | $0.12 | -1% | 3/3 | 3/3 | 0.0 |
| t2-cli-low-stock | T2 | small | $0.13 | $0.14 | -14% | 3/3 | 3/3 | 0.0 |
| t2-csv-category | T2 | small | $0.20 | $0.20 | 1% | 3/3 | 3/3 | 0.0 |
| t2-inventory-search | T2 | small | $0.14 | $0.14 | 2% | 3/3 | 3/3 | 0.0 |
| t2-report-tests | T2 | small | $0.31 | $0.31 | -1% | 3/3 | 3/3 | 0.0 |
| t3-atomic-order-placement | T3 | small | $0.25 | $0.22 | 10% | 3/3 | 3/3 | 0.0 |
| t3-dedupe-price-parsing | T3 | small | $0.27 | $0.28 | -6% | 3/3 | 3/3 | 0.0 |
| t3-discount-stacking | T3 | small | $0.13 | $0.15 | -10% | 3/3 | 3/3 | 0.0 |

Where the money went with ModelScout: `claude-opus-5-5` 99%, `claude-haiku-5-5` 1%

Method: same tasks, same main model, fresh copy of the sample project per run; cost = every API request in the main session and its subagents, priced per request with models.dev prices (identical for both arms), so the main model's briefing and checking are included. Pass = hidden tests and the project's own tests both pass.
