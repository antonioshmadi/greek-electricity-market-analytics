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

The official Operation & Market Files API provides:

- `DayAheadLoadForecast`
- `DayAheadRESForecast`
- `RealTimeSCADASystemLoad`
- `RealTimeSCADARES`
- `RealTimeSCADAImportsExports`
- `IMBABE` (activated balancing energy and settlement prices)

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
pytest
```

IPTO download and parsing are added in the second project stage after inspecting the returned file schemas.

## Planned outputs

- a tested data-ingestion pipeline;
- a tidy 15-minute modelling table;
- a concise EDA notebook;
- a leakage-free rolling backtest;
- an error-analysis notebook;
- 6-8 polished figures;
- a short market note in `reports/market_note.md`;
- a reproducible README with final results and limitations.

## Status

- [x] Project architecture and methodology fixed
- [x] HEnEx downloader and result/pre-market parsers scaffolded
- [ ] Full 2026 data ingestion
- [ ] Data-quality report
- [ ] IPTO pipeline
- [ ] EDA
- [ ] Forecasting models
- [ ] Balancing-risk extension
- [ ] Final report and GitHub release
