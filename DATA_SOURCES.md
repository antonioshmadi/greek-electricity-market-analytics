# Data sources and intended use

| Source | Dataset | Timing | Project use |
|---|---|---:|---|
| HEnEx | DAM Results | post-auction | target MCP; descriptive cleared volumes |
| HEnEx | DAM Pre-Market Summary | pre-auction | admissible predictive features |
| IPTO | ISP1DayAheadLoadForecast, version 1 | day-ahead | admissible predictive feature |
| IPTO | ISP1DayAheadRESForecast, version 1 | day-ahead | admissible predictive feature |
| IPTO | RealTimeSCADASystemLoad | ex-post | load forecast error and diagnostics |
| IPTO | RealTimeSCADARES | ex-post | RES forecast error and diagnostics |
| IPTO | RealTimeSCADAImportsExports | ex-post | market-state diagnostics |
| IPTO | IMBABE | ex-post, weekly | balancing-risk extension |
| Open-Meteo | Previous Runs API, day-1 | day-ahead | optional weather forecast features |

## Primary keys

The robust market key is `(delivery_date, mtu)` rather than a naive local timestamp. HEnEx documentation allows 92 MTUs on spring daylight-saving days and 100 MTUs on autumn daylight-saving days.

## Unit discipline

Every parsed table must carry an explicit unit in the data dictionary. MW and MWh must not be silently mixed. Market prices are reported in EUR/MWh.


## Implemented time-grid decision

For 2026-03-29, HEnEx contains 92 MTUs while the inspected IPTO ISP1 v1 Load and RES files contain 96 MTUs. The first merged modelling panel excludes this date explicitly and writes the decision to `data/processed/time_grid_audit.csv`. The raw source panels are preserved unchanged.

## Reproducible Day 1 audit

Run `python scripts/generate_day1_report.py` after building the HEnEx panel. The command validates calendar coverage, raw workbook versions, key uniqueness, permitted DST day lengths, contiguous MTU numbering, MCP completeness and finiteness, pre-market missingness, and total/component accounting. It writes `reports/data_quality_henex.md` and exits with a non-zero status when a contract fails.
