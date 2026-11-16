# ModelScout benchmark results

Main model `opus` · ModelScout 0.3.11 · 2.1.319 (Claude Code) · 3 run(s) per task and arm · started 2026-11-15T22:24:38

**Overall:** $4.19 → $4.58 over 16 tasks (**9% more**). Pass rate 44/48 without ModelScout, 45/48 with it. Cross-check with Claude Code's own cost figures: 7% more.

| Tier | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| T1 mechanical | 6 | $1.42 | $1.43 | 1% more | 16/18 → 15/18 |
| T2 standard | 7 | $2.12 | $2.47 | 16% more | 19/21 → 21/21 |
| T3 hard | 3 | $0.64 | $0.69 | 6% more | 9/9 → 9/9 |

| Job size | Tasks | Without ModelScout | With ModelScout | Change | Pass (without → with) |
|---|---|---|---|---|---|
| small | 12 | $2.25 | $2.38 | 6% more | 36/36 → 36/36 |
| large | 4 | $1.94 | $2.20 | 14% more | 8/12 → 9/12 |

| Task | Tier | Size | Without | With | Saved | Pass without | Pass with | Subagents (with) |
|---|---|---|---|---|---|---|---|---|
| l1-docs-and-hints | T1 | large | $0.48 | $0.44 | 8% | 1/3 | 0/3 | 0.3 |
| l1-rename-price-cents | T1 | large | $0.29 | $0.33 | -13% | 3/3 | 3/3 | 0.3 |
| t1-docstrings | T1 | small | $0.13 | $0.14 | -11% | 3/3 | 3/3 | 0.0 |
| t1-rename-function | T1 | small | $0.14 | $0.16 | -10% | 3/3 | 3/3 | 0.0 |
| t1-tax-config | T1 | small | $0.18 | $0.19 | -7% | 3/3 | 3/3 | 0.7 |
| t1-type-hints | T1 | small | $0.20 | $0.16 | 18% | 3/3 | 3/3 | 0.3 |
| l2-returns-module | T2 | large | $0.49 | $0.53 | -8% | 1/3 | 3/3 | 1.0 |
| l2-test-suite | T2 | large | $0.68 | $0.90 | -33% | 3/3 | 3/3 | 1.0 |
| t2-cancel-crash | T2 | small | $0.11 | $0.12 | -8% | 3/3 | 3/3 | 0.0 |
| t2-cli-low-stock | T2 | small | $0.13 | $0.19 | -44% | 3/3 | 3/3 | 1.0 |
| t2-csv-category | T2 | small | $0.24 | $0.22 | 5% | 3/3 | 3/3 | 0.3 |
| t2-inventory-search | T2 | small | $0.12 | $0.17 | -40% | 3/3 | 3/3 | 0.7 |
| t2-report-tests | T2 | small | $0.36 | $0.34 | 6% | 3/3 | 3/3 | 0.7 |
| t3-atomic-order-placement | T3 | small | $0.25 | $0.24 | 5% | 3/3 | 3/3 | 0.0 |
| t3-dedupe-price-parsing | T3 | small | $0.27 | $0.31 | -16% | 3/3 | 3/3 | 0.0 |
| t3-discount-stacking | T3 | small | $0.13 | $0.14 | -10% | 3/3 | 3/3 | 0.0 |

Where the money went with ModelScout: `claude-opus-5-5` 73%, `claude-sonnet-5-5` 27%, `claude-haiku-5-5` 0%

Quality regressions (lower pass rate with ModelScout): l1-docs-and-hints

Method: same tasks, same main model, fresh copy of the sample project per run; cost = every API request in the main session and its subagents, priced per request with models.dev prices (identical for both arms), so the main model's briefing and checking are included. Pass = hidden tests and the project's own tests both pass.
