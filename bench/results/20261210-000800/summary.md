# ModelScout benchmark results

Main model `opus` · ModelScout 0.3.11 · 2.1.319 (Claude Code) · 3 run(s) per task and arm · started 2026-12-10T00:08:00

**Overall:** $4.84 → $4.47 over 16 tasks (**8% less**). Pass rate 48/48 without ModelScout, 48/48 with it. Cross-check with Claude Code's own cost figures: 7% less.

| Tier | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| T1 mechanical | 5 | $1.55 | $1.09 | 30% less | 15/15 → 15/15 |
| T2 standard | 8 | $2.51 | $2.58 | 3% more | 24/24 → 24/24 |
| T3 hard | 3 | $0.77 | $0.80 | 4% more | 9/9 → 9/9 |

| Job size | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| small | 12 | $2.60 | $2.47 | 5% less | 36/36 → 36/36 |
| large | 4 | $2.24 | $2.00 | 11% less | 12/12 → 12/12 |

| Task | Tier | Size | Without | With | Saved | Pass without | Pass with | Subagents (with) |
|---|---|---|---|---|---|---|---|---|
| l1-docs-and-hints | T1 | large | $0.62 | $0.34 | 45% | 3/3 | 3/3 | 1.0 |
| l1-rename-price-cents | T1 | large | $0.36 | $0.34 | 5% | 3/3 | 3/3 | 0.0 |
| t1-docstrings | T1 | small | $0.16 | $0.15 | 9% | 3/3 | 3/3 | 1.0 |
| t1-rename-function | T1 | small | $0.17 | $0.12 | 32% | 3/3 | 3/3 | 1.0 |
| t1-type-hints | T1 | small | $0.23 | $0.14 | 40% | 3/3 | 3/3 | 1.0 |
| l2-returns-module | T2 | large | $0.56 | $0.57 | -2% | 3/3 | 3/3 | 0.0 |
| l2-test-suite | T2 | large | $0.70 | $0.74 | -7% | 3/3 | 3/3 | 0.0 |
| t2-cancel-crash | T2 | small | $0.13 | $0.14 | -7% | 3/3 | 3/3 | 0.0 |
| t2-cli-low-stock | T2 | small | $0.17 | $0.15 | 11% | 3/3 | 3/3 | 0.0 |
| t2-csv-category | T2 | small | $0.25 | $0.25 | -1% | 3/3 | 3/3 | 0.0 |
| t2-inventory-search | T2 | small | $0.14 | $0.14 | -5% | 3/3 | 3/3 | 0.0 |
| t2-report-tests | T2 | small | $0.37 | $0.38 | -3% | 3/3 | 3/3 | 0.0 |
| t2-tax-config | T2 | small | $0.21 | $0.20 | 2% | 3/3 | 3/3 | 0.0 |
| t3-atomic-order-placement | T3 | small | $0.30 | $0.31 | -6% | 3/3 | 3/3 | 0.0 |
| t3-dedupe-price-parsing | T3 | small | $0.33 | $0.32 | 2% | 3/3 | 3/3 | 0.0 |
| t3-discount-stacking | T3 | small | $0.15 | $0.17 | -13% | 3/3 | 3/3 | 0.0 |

Where the money went with ModelScout: `claude-opus-5-5` 98%, `claude-haiku-5-5` 2%

Method: same tasks, same main model, fresh copy of the sample project per run; cost = every API request in the main session and its subagents, priced per request with models.dev prices (identical for both arms), so the main model's briefing and checking are included. Pass = hidden tests and the project's own tests both pass.
