# HEnEx Day 1 Data-Quality Report

## Scope

This report audits the HEnEx Day-Ahead Market Results and Pre-Market Summary panel for **2026-01-01 to 2026-07-31**. It is generated from `data/interim/henex_panel.parquet` and the raw workbook inventory under `data/raw/henex`.

No value is repaired by the reporting step. Contract violations are reported as failures; structural pre-market blanks were converted to zero only during ingestion after section totals reconciled with their components.

## Executive status

**Overall status: PASS.**

| check | result | status |
| --- | --- | --- |
| Unique (delivery_date, mtu) key | 0 rows belong to duplicated keys | PASS |
| Complete calendar coverage | 0 missing and 0 unexpected dates | PASS |
| Allowed 92/96/100-MTU day lengths | 0 dates have an invalid MTU count | PASS |
| Contiguous MTU numbering from 1 | 0 dates have gaps, duplicates or shifted numbering | PASS |
| MCP completeness and finiteness | 0 missing and 0 non-finite values | PASS |
| Numeric infinity check | 0 positive/negative infinity cells | PASS |
| Pre-market completeness after structural-zero reconciliation | 0 missing cells across 22 columns | PASS |
| Pre-market section accounting | 0 applicable sections fail the tolerance | PASS |
| 15-minute delivery duration | 0 rows differ from 15 minutes | PASS |
| Raw Results and Pre-Market file coverage | 424 recognized files; 0 unrecognized XLSX files | PASS |

## Panel overview

| metric | value |
| --- | --- |
| rows | 20,348 |
| columns | 53 |
| delivery dates | 212 |
| first delivery date | 2026-01-01 |
| last delivery date | 2026-07-31 |
| pre-market columns | 22 |
| cleared-trade columns | 26 |
| total missing cells | 0 |

## Delivery-grid audit

Daily MTU-count distribution:

| mtu_count | delivery_dates |
| --- | --- |
| 92 | 1 |
| 96 | 211 |

Dates with a non-96-MTU grid:

| delivery_date | mtu_count | sequence_ok | allowed_count |
| --- | --- | --- | --- |
| 2026-03-29 | 92 | 1 | 1 |

HEnEx therefore preserves the market-day grid directly rather than constructing MTUs from a naive local-time sequence.

## MCP distribution

| metric | value |
| --- | --- |
| count | 20,348 |
| mean | 94.924 |
| standard deviation | 59.9036 |
| minimum | -50 |
| 1st percentile | -5 |
| 5th percentile | -0.010000 |
| 25th percentile | 60.05 |
| median | 107.195 |
| 75th percentile | 133.4325 |
| 95th percentile | 175.38 |
| 99th percentile | 229.9648 |
| maximum | 519.29 |
| negative-price MTUs | 1,384 |
| negative-price share | 6.8017% |
| zero-price MTUs | 1,384 |
| MTUs above EUR 200/MWh | 460 |

The distribution is descriptive. It is not evidence of a trading edge and does not use a train/test split.

## Missingness

No missing cells were found in the normalized HEnEx panel.

## Pre-market accounting reconciliation

| section | total_column | component_count | rows_checked | max_abs_difference | rows_above_tolerance | status |
| --- | --- | --- | --- | --- | --- | --- |
| production | premarket__production__production | 4 | 20,348 | 0.000000 | 0 | PASS |
| demand | premarket__demand__demand | 3 | 20,348 | 0 | 0 | PASS |
| imports | premarket__imports__total_imports | 4 | 20,348 | 0 | 0 | PASS |
| exports | premarket__exports__total_exports | 5 | 20,348 | 0 | 0 | PASS |

For each applicable section, blank component cells are treated as zero only when the component sum equals the published section total within the stated numerical tolerance.

## Raw workbook inventory

| kind | files | unique_dates | first_date | last_date | missing_dates | unexpected_dates | duplicate_file_rows | versions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| results | 212 | 212 | 2026-01-01 | 2026-07-31 | 0 | 0 | 0 | v01: 207, v02: 4, v03: 1 |
| premarket | 212 | 212 | 2026-01-01 | 2026-07-31 | 0 | 0 | 0 | v01: 212 |

Version counts are derived from the official HEnEx filenames. The ingestion contract requires exactly one recognized Results file and one recognized Pre-Market Summary file per delivery date.

## Column inventory

| group | column_count | columns |
| --- | --- | --- |
| identifier/time | 4 | delivery_date, mtu, delivery_timestamp_local, duration_minutes |
| target price | 1 | mcp_eur_mwh |
| HEnEx pre-market | 22 | premarket__buy_nominations__greece_mainland, premarket__sell_nominations__greece_mainland, premarket__production__lignite, premarket__production__gas, premarket__production__renewables, premarket__production__production, premarket__demand__hv_load, premarket__demand__lv_load, premarket__demand__mv_load, premarket__demand__demand, premarket__imports__al_gr, premarket__imports__tr_gr, premarket__imports__total_imports, premarket__exports__gr_al, premarket__exports__gr_mk, premarket__exports__gr_bg, premarket__exports__gr_tr, premarket__exports__total_exports, premarket__production__hydro, premarket__exports__gr_it, premarket__imports__mk_gr, premarket__imports__bg_gr |
| HEnEx cleared trades | 26 | buy__gr_al__exports, buy__gr_bg__exports, buy__gr_it__exports, buy__gr_mk__exports, buy__gr_tr__exports, buy__load__crete_load, buy__load__hv, buy__load__losses, buy__load__lv, buy__load__mv, buy__load__pump, buy__storage__storage, buy__supply__res, sell__al_gr__imports, sell__bg_gr__imports, sell__it_gr__imports, sell__load__hv, sell__mk_gr__imports, sell__storage__storage, sell__supply__big_hydro, sell__supply__crete_conventional, sell__supply__crete_renewables, sell__supply__lignite, sell__supply__natural_gas, sell__supply__res, sell__tr_gr__imports |

## Cross-source time-grid note

The following table is not part of the HEnEx validation itself. It records the later HEnEx/IPTO alignment decision so that the DST exception is not lost during downstream analysis.

| status | dates |
| --- | --- |
| matched | 211 |
| excluded_mismatch | 1 |

Explicit exclusions:

| delivery_date | henex_mtu_count | ipto_mtu_count | count_match | excluded | status |
| --- | --- | --- | --- | --- | --- |
| 2026-03-29 | 92 | 96 | 0 | 1 | excluded_mismatch |

## Reproduction

```bash
python scripts/build_henex_panel.py
python scripts/generate_day1_report.py
python -m pytest -q
```

## Day 1 exit condition

Day 1 is complete when this report has overall status **PASS**, the test suite passes, and both the report generator and this generated report are committed.
