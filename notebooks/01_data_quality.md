# 01 — Data quality and source contracts

The Day 1 audit is deliberately implemented as reusable package code rather than as notebook-only transformations. This prevents the displayed report from drifting away from the ingestion contracts.

## Reproduce the audit

```bash
python scripts/build_henex_panel.py
python scripts/generate_day1_report.py
python -m pytest -q
```

The generated analytical deliverable is [`reports/data_quality_henex.md`](../reports/data_quality_henex.md).

## Contracts evaluated

1. The study period contains every delivery date from 2026-01-01 through 2026-07-31.
2. `(delivery_date, mtu)` is unique.
3. Every day contains exactly 92, 96 or 100 MTUs and MTUs are numbered contiguously from 1.
4. Every row has a finite MCP and a 15-minute delivery duration.
5. The normalized pre-market columns contain no unresolved missing values.
6. Production, demand, import and export components reconcile with their published totals whenever both a total and components are present.
7. The raw directory contains exactly one recognized Results workbook and one recognized Pre-Market Summary workbook per delivery date; filename versions are inventoried.
8. The later HEnEx/IPTO grid mismatch is recorded separately and never resolved by silently dropping arbitrary intervals.

The report is descriptive. Post-auction HEnEx Results columns may be used for market analysis, but only pre-auction variables may enter a day-ahead forecasting feature set.
