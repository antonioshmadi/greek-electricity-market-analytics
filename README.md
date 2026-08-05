# Greek Electricity Market Analytics and Day-Ahead Price Forecasting

A reproducible analysis of the Greek electricity market at 15-minute resolution, focused on:

1. the structure and drivers of Day-Ahead Market (DAM) prices;
2. the role of load, renewable generation and interconnection flows;
3. leakage-free day-ahead price forecasting; and
4. forecast-error and balancing-risk analysis.

The project is designed as a one-week, portfolio-grade study for an entry-level energy-trading application. It is an analytical project, not a claim of a profitable trading strategy.

## Research questions

- What intraday, weekly and seasonal patterns are visible in Greek DAM prices?
- How are prices related to residual demand, scheduled renewables, conventional generation and net imports?
- How much do transparent statistical and machine-learning models improve over persistence baselines?
- Under which market conditions do forecasts fail most severely?
- How do day-ahead load/RES forecast errors relate to balancing-market outcomes?

## Study period

Primary sample: **2026-01-01 to 2026-07-31**, using 15-minute Market Time Units (MTUs).

Suggested temporal split:

- training: January-May 2026;
- validation: June 2026;
- final untouched test: July 2026.

No random train/test split is used.

## Official data sources

### HEnEx

- Day-Ahead Market Results: clearing prices and traded volumes by asset/technology.
- Day-Ahead Pre-Market Summary: nominations and pre-market production, demand and border-flow information.

The HEnEx publication pages provide automated-download URL patterns. Raw files are not committed to this repository; users download them from the official source and remain responsible for complying with HEnEx terms of use.

### IPTO / ADMIE

The official Operation & Market Files API provides, among other series:

- `ISP1DayAheadLoadForecast`
- `ISP1DayAheadRESForecast`
- `RealTimeSCADASystemLoad`
- `RealTimeSCADARES`
- `RealTimeSCADAImportsExports`
- `IMBABE` (activated balancing energy and settlement prices)

This repository currently selects **version 1** of the ISP1 day-ahead Load and RES forecasts. Later revisions are not used as predictive inputs because their publication time must be assessed separately.

### Optional weather extension

Archived one-day-ahead weather forecasts can be obtained from Open-Meteo's Previous Runs API. Weather is an extension, not a prerequisite for the core model.

## Leakage policy

The forecasting dataset may contain only variables that were known before the relevant delivery period. In particular:

- pre-market nominations and official day-ahead forecasts are admissible;
- lagged prices are admissible;
- same-period cleared generation, actual load, actual RES injections and balancing outcomes are **not** admissible forecast features;
- contemporaneous outcomes may be used only in descriptive and ex-post error analysis.

## Models

Baselines:

- previous-day same-MTU price;
- previous-week same-MTU price;
- expanding hour-of-week median.

Candidate models:

- Ridge regression as an interpretable benchmark;
- HistGradientBoostingRegressor for nonlinear effects;
- optional quantile models for prediction intervals.

Evaluation:

- MAE;
- RMSE;
- median absolute error;
- MAE in the highest-price decile;
- separate performance for negative-price and price-spike periods.

## Repository structure

```text
data/raw/                 downloaded source files; git-ignored
 data/interim/            normalized source tables; git-ignored
 data/processed/          modelling panel; git-ignored
 notebooks/               numbered analytical notebooks
 reports/figures/         publication-ready charts
 scripts/                 command-line entry points
 src/greek_power/         reusable Python package
 tests/                   data-contract and transformation tests
```

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
pip install -e .

python scripts/download_henex.py --start 2026-01-01 --end 2026-07-31
python scripts/build_henex_panel.py

python scripts/download_ipto_forecasts.py --start 2026-01-01 --end 2026-07-31 --version 1 --output data/raw/ip_to/isp1_v1
python scripts/build_ipto_forecast_panel.py
python scripts/build_market_panel.py --exclude-date 2026-03-29

python scripts/generate_day1_report.py
python -m pytest -q
```

The HEnEx and IPTO grids disagree on 2026-03-29: HEnEx publishes 92 MTUs, whereas the inspected IPTO ISP1 files contain 96. The first merged panel excludes this date explicitly and records the decision in `data/processed/time_grid_audit.csv`; no four-interval deletion rule is imposed without an authoritative mapping.

## Planned outputs

- a tested data-ingestion pipeline;
- a tidy 15-minute modelling table;
- a concise EDA notebook;
- a leakage-free rolling backtest;
- an error-analysis notebook;
- 6-8 polished figures;
- a short market note in `reports/market_note.md`;
- a reproducible README with final results and limitations.

## Validated data layer

For 2026-01-01 through 2026-07-31, the current pipeline produces:

- a HEnEx panel with 20,348 MTUs across 212 dates;
- 96 MTUs on ordinary days and 92 MTUs on 2026-03-29;
- no duplicated `(delivery_date, mtu)` keys and no missing MCP or normalized pre-market values;
- an IPTO ISP1 v1 Load/RES panel with 20,352 rows across the same 212 dates;
- an audited merged panel with 20,256 rows across 211 compatible dates.

The generated Day 1 report is `reports/data_quality_henex.md`.

## Status

- [x] Project architecture and methodology fixed
- [x] Full January-July HEnEx ingestion
- [x] HEnEx data-quality report and executable contracts
- [x] IPTO ISP1 v1 forecast pipeline
- [x] Audited HEnEx-IPTO integration layer
- [ ] EDA
- [ ] Forecasting models
- [ ] Actual-load/RES and balancing-risk extension
- [ ] Final report and GitHub release
