# Greek Electricity Market Analytics  
## Project status, completed work, and execution roadmap

**Status date:** 5 August 2026  
**Target release:** `v1.0.0`  
**Primary study period:** 1 January 2026–31 July 2026  
**Resolution:** 15-minute Market Time Units (MTUs)

---

## 1. Project objective

This project is a reproducible, portfolio-grade analysis of the Greek short-term electricity market. Its core objectives are:

1. to describe the structure and drivers of Greek Day-Ahead Market prices;
2. to study the relationship between prices, load, renewable production, residual demand and interconnection flows;
3. to build leakage-free day-ahead price forecasts;
4. to compare transparent baselines, a linear model and a limited nonlinear model;
5. to analyse when forecasts fail and whether load/RES forecast errors are associated with balancing-market stress.

The project is intended for an entry-level energy-trading application. It is an analytical and forecasting project, **not** a claim of a profitable trading strategy.

---

## 2. Fixed methodological decisions

### 2.1 Study split

The temporal split is fixed in advance:

- **Training:** January–May 2026
- **Validation:** June 2026
- **Final untouched test:** July 2026

No random train/test split will be used.

### 2.2 Primary key

The robust market key is:

```text
(delivery_date, mtu)
```

A naive local timestamp is not used as the sole key because market days may contain 92, 96 or 100 MTUs around daylight-saving transitions.

### 2.3 Leakage policy

Only information available before the relevant delivery period may enter the day-ahead forecasting feature set.

Admissible examples:

- official version-1 day-ahead load and RES forecasts;
- HEnEx pre-market nominations and scheduled quantities;
- calendar variables;
- lagged prices and lagged outcomes available before forecast issuance.

Forbidden predictive inputs:

- contemporaneous cleared generation;
- actual same-period load or RES;
- same-period balancing outcomes;
- any revised forecast published after the selected forecast cut-off;
- any feature computed using future observations.

Post-auction and ex-post variables may be used for descriptive analysis and error diagnostics, but not as forecast features.

### 2.4 Scope control

The core deliverable is:

> HEnEx + IPTO day-ahead price forecasting and load/RES forecast-error analysis.

Stretch work is attempted only after the core pipeline, backtest, tests and written report are complete.

---

# 3. What has been completed

## 3.1 Repository and engineering foundation

The project now has:

- a Python package under `src/greek_power/`;
- command-line scripts under `scripts/`;
- contract tests under `tests/`;
- numbered analytical documentation under `notebooks/`;
- generated reports under `reports/`;
- raw, interim and processed data directories excluded from Git;
- signed Git commits for each validated milestone.

The working tree was clean at the final Day 1 checkpoint.

---

## 3.2 HEnEx ingestion

Implemented:

- automated retrieval of Day-Ahead Market Results workbooks;
- automated retrieval of Day-Ahead Pre-Market Summary workbooks;
- parsing of all workbooks into tidy MTU-level tables;
- detection of workbook structure and MTU headers;
- normalization of result and pre-market column names;
- one market-clearing-price value per `(delivery_date, mtu)`;
- explicit preservation of source filenames for auditability.

Study-period inventory:

- **212 Results workbooks**
- **212 Pre-Market Summary workbooks**
- **424 HEnEx workbooks in total**
- coverage from **2026-01-01 through 2026-07-31**

Observed Results-file versions:

- `v01`: 207 files
- `v02`: 4 files
- `v03`: 1 file

Pre-Market Summary versions:

- `v01`: 212 files

---

## 3.3 Structural-zero reconciliation

Some HEnEx Pre-Market Summary component cells are blank when the relevant technology or border flow is inactive.

The pipeline does not fill such cells blindly. It:

1. treats candidate blanks as zero;
2. recomputes the corresponding section total;
3. checks that the component sum equals the published total;
4. fills the blanks only when the accounting identity holds;
5. raises an error when reconciliation fails.

This logic is implemented for:

- production;
- demand;
- imports;
- exports.

All four sections reconcile across the complete panel.

---

## 3.4 Validated HEnEx panel

Generated file:

```text
data/interim/henex_panel.parquet
```

Validated dimensions:

- **20,348 rows**
- **53 columns**
- **212 delivery dates**
- **96 MTUs on 211 dates**
- **92 MTUs on 2026-03-29**

Validated properties:

- no duplicate `(delivery_date, mtu)` keys;
- no missing MCP values;
- no unresolved missing normalized pre-market values;
- no positive or negative infinity values;
- all MTU sequences begin at 1 and are contiguous;
- every row has a 15-minute delivery duration;
- all required calendar dates are present;
- no unexpected dates are present.

MCP descriptive summary:

- mean: **94.924 EUR/MWh**
- standard deviation: **59.904 EUR/MWh**
- minimum: **−50 EUR/MWh**
- median: **107.195 EUR/MWh**
- maximum: **519.29 EUR/MWh**

These statistics are descriptive and are not yet a backtested forecasting result.

---

## 3.5 IPTO ISP1 day-ahead forecast pipeline

The initially assumed generic API categories did not return the required files. The correct inspected categories are:

```text
ISP1DayAheadLoadForecast
ISP1DayAheadRESForecast
```

Implemented:

- official API metadata queries;
- exact version selection;
- conservative selection of **version 1**;
- reproducible file download;
- deterministic manifest creation;
- parser for the ISP1 workbook layout;
- support for blank spacer columns in the source workbook;
- filename/date/version validation;
- rejection of missing or non-numeric forecast values;
- support for 92/96/100-value workbook contracts.

Version 1 is used because it is the earliest inspected day-ahead publication. Later revisions are not admitted as predictive inputs unless their publication timing is separately audited.

Downloaded archive:

- **212 Load forecast files**
- **212 RES forecast files**
- **424 IPTO forecast files in total**
- no duplicate date/type manifest entries;
- no missing publication timestamps;
- all files present and nonempty.

Generated manifest:

```text
data/raw/ip_to/isp1_v1/manifest.csv
```

---

## 3.6 Validated IPTO forecast panel

Generated file:

```text
data/interim/ipto_isp1_v1_panel.parquet
```

Validated dimensions:

- **20,352 rows**
- **8 columns**
- **212 delivery dates**
- **96 MTUs per delivery date**
- no duplicate `(delivery_date, mtu)` keys;
- no missing Load forecasts;
- no missing RES forecasts;
- only forecast version 1.

The panel preserves:

- Load forecast value;
- RES forecast value;
- Load forecast version;
- RES forecast version;
- Load source file;
- RES source file.

---

## 3.7 HEnEx–IPTO time-grid audit

A source-level disagreement exists on **2026-03-29**:

- HEnEx: **92 MTUs**
- IPTO ISP1 v1: **96 MTUs**

No arbitrary four-interval deletion rule was imposed.

The implemented policy is:

1. preserve both source panels unchanged;
2. record daily MTU counts for both sources;
3. reject unresolved mismatches;
4. allow only explicitly declared exclusions;
5. exclude 2026-03-29 from the first merged modelling panel;
6. record the exclusion in an audit table.

Generated audit:

```text
data/processed/time_grid_audit.csv
```

Audit result:

- **211 matched dates**
- **1 explicitly excluded mismatch date**

---

## 3.8 Audited merged market panel

Generated file:

```text
data/processed/market_panel.parquet
```

Validated dimensions:

- **20,256 rows**
- **59 columns**
- **211 compatible delivery dates**

Validated properties:

- no duplicate `(delivery_date, mtu)` keys;
- no missing MCP values;
- no missing IPTO Load forecasts;
- no missing IPTO RES forecasts;
- one-to-one HEnEx/IPTO key alignment after the explicit exclusion.

---

## 3.9 Executable Day 1 data-quality audit

Implemented:

```text
scripts/generate_day1_report.py
src/greek_power/data_quality.py
tests/test_data_quality.py
```

Generated report:

```text
reports/data_quality_henex.md
```

The report passed **10 of 10** checks:

1. unique `(delivery_date, mtu)` keys;
2. complete calendar coverage;
3. permitted 92/96/100-MTU day lengths;
4. contiguous MTU numbering;
5. complete and finite MCP values;
6. no infinity values in numeric columns;
7. complete pre-market values after audited structural-zero handling;
8. production/demand/import/export accounting;
9. 15-minute delivery duration;
10. complete recognized raw workbook coverage.

Final signed Day 1 commit:

```text
7078bcd Complete Day 1 data-quality audit and documentation
```

Relevant earlier signed milestones:

```text
8192527 Build validated HEnEx January-July 2026 ingestion pipeline
2f7b5ea Add validated IPTO ISP1 forecast parser
efaa8f8 Add reproducible IPTO v1 forecast downloader
ebb6041 Build validated IPTO ISP1 forecast panel
f10a29e Build audited HEnEx and IPTO market panel
7078bcd Complete Day 1 data-quality audit and documentation
```

---

# 4. Current project status

The original Day 1 scope is complete.

The project also completed a substantial part of the original Day 2 scope:

- IPTO version-1 Load forecasts;
- IPTO version-1 RES forecasts;
- forecast parser;
- full forecast archive;
- forecast panel;
- HEnEx/IPTO integration;
- explicit DST mismatch policy.

The remaining work begins with IPTO **actual** series, forecast-error construction and source timing documentation.

---

# 5. Remaining execution plan

## Day 2 — IPTO actuals, forecast errors and the feature contract

**Status:** partially completed.

### 5.1 Inspect actual-series metadata

Query and inspect candidate IPTO categories for:

- actual system load;
- actual RES production/injection;
- imports and exports;
- any revised forecast files needed only for revision diagnostics.

The candidate source names must be confirmed from returned metadata and real files before parser code is written.

### 5.2 Build parsers only after schema inspection

For every actual series:

- retain the original source file;
- document workbook sheet names and header structure;
- determine whether values are MW, MWh or another unit;
- determine whether intervals are 15-minute, hourly or mixed;
- verify delivery date and MTU semantics;
- record publication or availability timing;
- test DST-day behaviour;
- reject duplicate or ambiguous records.

### 5.3 Build normalized actuals panels

Target interim outputs:

```text
data/interim/ipto_actual_load_panel.parquet
data/interim/ipto_actual_res_panel.parquet
data/interim/ipto_interconnection_panel.parquet
```

### 5.4 Construct ex-post forecast errors

Proposed definitions, subject to unit confirmation:

```text
load_forecast_error = actual_load - day_ahead_load_forecast
res_forecast_error  = actual_res  - day_ahead_res_forecast
```

Also retain absolute and signed errors.

Forecast errors are diagnostic/ex-post variables. They must not enter the day-ahead price model contemporaneously.

### 5.5 Freeze the column-availability contract

Create a machine-readable table with at least:

```text
column
source
unit
publication_timing
availability_class
allowed_for_day_ahead_model
reason
```

Required classes:

- identifier;
- pre-auction feature;
- lagged admissible feature;
- target;
- post-auction descriptive variable;
- ex-post diagnostic variable;
- audit-only metadata.

### Day 2 deliverables

```text
DATA_DICTIONARY.md
reports/ipto_schema_audit.md
data/processed/feature_availability.csv
notebooks/02_ipto_forecast_errors.md
```

### Day 2 exit condition

Day 2 is complete when:

- actual Load and RES series are parsed and validated, or a specific source is transparently excluded;
- units and timing are documented;
- signed Load and RES forecast errors exist on an audited common grid;
- the feature-availability table is frozen;
- no ex-post variable can enter the forecasting matrix by accident.

---

## Day 3 — Exploratory market analysis

### 5.6 Price structure

Produce:

1. MCP distribution;
2. price-duration curve;
3. intraday price profile;
4. weekday/weekend comparison;
5. hour-of-day × weekday heatmap;
6. negative-price episode analysis;
7. top-5% or top-decile price-spike analysis.

### 5.7 Market fundamentals

Analyse:

- scheduled load;
- scheduled RES;
- residual demand;
- net import nominations;
- conventional production schedule;
- actual Load and RES, when available;
- signed and absolute forecast errors.

A leakage distinction must be visible in every table and chart:

- pre-auction variables for forecasting interpretation;
- post-auction/actual variables for ex-post diagnosis only.

### 5.8 Written findings

Every stated finding must be linked to:

- a figure;
- a table;
- a reproducible calculation.

Avoid causal claims. Use language such as “associated with,” “coincides with” or “is predictive within this sample.”

### Day 3 deliverables

```text
notebooks/03_market_eda.ipynb
reports/figures/...
reports/eda_findings.md
```

Target:

- **6–8 polished figures**
- a concise written findings list
- no unsupported market narrative

### Day 3 exit condition

Day 3 is complete when the principal price patterns, extreme-price regimes, residual-demand relationship and forecast-error distributions are documented reproducibly.

---

## Day 4 — Forecasting design, feature engineering and baselines

### 5.9 Build the leakage-safe modelling table

Candidate admissible features:

- day of week;
- month;
- weekend indicator;
- MTU or cyclical time-of-day encoding;
- official Load forecast;
- official RES forecast;
- forecast residual demand;
- HEnEx pre-market demand/production/border nominations;
- net import nominations;
- D−1 same-MTU MCP;
- D−7 same-MTU MCP;
- expanding historical hour-of-week statistics.

Feature engineering must use only information available at forecast time.

### 5.10 Baselines

Implement:

1. previous-day same-MTU price;
2. previous-week same-MTU price;
3. expanding hour-of-week median.

These are mandatory. A complex model is useful only if it improves on them out of sample.

### 5.11 Validation design

Use chronological evaluation:

- fit on January–May;
- select model/hyperparameters using June;
- keep July untouched until final comparison.

Within training/validation work, use expanding-window or rolling-origin evaluation. Do not shuffle observations.

### 5.12 Ridge regression

Fit Ridge regression as the interpretable statistical benchmark.

Inspect:

- standardized coefficients;
- coefficient stability;
- residual patterns;
- effect of highly correlated market variables;
- performance relative to all baselines.

### Day 4 deliverables

```text
src/greek_power/features.py
src/greek_power/splits.py
src/greek_power/baselines.py
src/greek_power/models.py
tests/test_features.py
tests/test_splits.py
notebooks/04_baselines_and_ridge.ipynb
reports/validation_baselines.csv
```

### Day 4 exit condition

Day 4 is complete when:

- the feature contract is executable;
- the chronological split is tested;
- all three baselines are evaluated;
- Ridge has a reproducible June validation result;
- July remains untouched.

---

## Day 5 — Nonlinear model, final test and failure analysis

### 5.13 Nonlinear model

Fit:

```text
HistGradientBoostingRegressor
```

Use limited, documented tuning on the validation period. Avoid a large hyperparameter search that is not justified by the sample size.

### 5.14 Final July evaluation

After model selection is frozen, evaluate baselines, Ridge and the nonlinear model on July.

Primary metrics:

- MAE;
- RMSE;
- median absolute error;
- MAE in the highest-price decile;
- performance during negative-price MTUs;
- performance during price spikes.

### 5.15 Error decomposition

Analyse forecast errors by:

- MTU/hour of day;
- weekday;
- month;
- price regime;
- Load forecast;
- RES forecast;
- residual demand;
- net import nominations;
- actual Load/RES forecast error, ex post;
- negative-price and spike episodes.

### 5.16 Model interpretation

Use permutation importance for the nonlinear model.

Do not interpret predictive importance as causality.

### Day 5 deliverables

```text
notebooks/05_model_comparison.ipynb
notebooks/06_error_analysis.ipynb
reports/model_comparison.csv
reports/test_metrics.json
reports/figures/model_...
```

### Day 5 exit condition

Day 5 is complete when:

- July has been evaluated exactly under the frozen design;
- model rankings are reported against all baselines;
- failure regimes are described;
- claims are proportionate to the observed evidence.

---

## Day 6 — Balancing-market extension

### 5.17 Inspect balancing data

Investigate the IPTO/ADMIE IMBABE files for:

- settlement prices;
- activated balancing energy;
- direction/sign conventions;
- temporal frequency;
- publication revisions;
- alignment with DAM MTUs.

### 5.18 Extension question

Study whether large Load/RES forecast errors are associated with:

- balancing-price stress;
- balancing-energy activation;
- specific directional imbalance regimes.

This is an ex-post risk analysis, not a day-ahead trading-strategy backtest.

### 5.19 Decision rule

Proceed only when:

- units are unambiguous;
- timestamps and MTUs align reliably;
- signs and settlement definitions are understood;
- missingness does not invalidate the analysis.

Otherwise, write a transparent exclusion note explaining why the extension was not forced.

### Day 6 deliverables

Successful integration:

```text
notebooks/07_balancing_risk.ipynb
reports/balancing_extension.md
```

or documented exclusion:

```text
reports/balancing_data_limitation.md
```

### Day 6 exit condition

Day 6 is complete when a small rigorous balancing-risk extension exists, or the repository contains a defensible source-contract explanation for excluding it.

---

## Day 7 — Reproducibility, writing and release

### 5.20 Refactor and clean

- keep reusable transformations in `src/`;
- keep notebooks focused on analysis and presentation;
- remove exploratory dead code;
- add type hints where useful;
- ensure scripts fail clearly on contract violations;
- ensure generated outputs are reproducible;
- confirm that raw/interim/processed data remain Git-ignored.

### 5.21 Final documentation

Complete:

```text
README.md
DATA_SOURCES.md
DATA_DICTIONARY.md
PROJECT_STATUS_AND_ROADMAP.md
reports/market_note.md
```

The README must include:

- objective;
- official data sources;
- study period;
- leakage policy;
- methodology;
- final model comparison;
- principal findings;
- limitations;
- reproduction instructions;
- repository structure.

### 5.22 Market note

Write a concise **2–3 page** market note containing:

1. question and data;
2. key descriptive findings;
3. forecast design;
4. out-of-sample results;
5. failure regimes;
6. balancing extension or limitation;
7. practical interpretation;
8. limitations.

### 5.23 Clean-environment reproduction

From a fresh environment:

```bash
python -m venv .venv
source .venv/bin/activate.csh
pip install -r requirements.txt
pip install -e .
python -m pytest -q
```

Then execute the documented pipeline from download through final reports.

### 5.24 Release

- inspect every tracked file;
- verify no raw data, credentials or local paths are committed;
- verify all commits intended for release;
- push to GitHub;
- create tag:

```text
v1.0.0
```

### Day 7 exit condition

The project is complete when another person can reproduce the central tables, metrics and figures from the documented commands and understand the methodological limitations without private explanation.

---

# 6. Final deliverables

The `v1.0.0` release should contain:

## Data engineering

- HEnEx downloader and parsers;
- IPTO downloader and parsers;
- source manifests;
- executable data contracts;
- DST/time-grid audit;
- reproducible normalized-panel builders.

## Analysis

- data-quality report;
- IPTO schema/forecast-error report;
- exploratory market analysis;
- 6–8 polished figures;
- written findings.

## Forecasting

- leakage-safe feature contract;
- chronological train/validation/test design;
- D−1 baseline;
- D−7 baseline;
- expanding hour-of-week baseline;
- Ridge regression;
- HistGradientBoostingRegressor;
- untouched July comparison;
- error-regime analysis;
- model interpretation with appropriate caveats.

## Extension

- balancing-risk analysis, when source alignment is reliable;
- otherwise, a documented technical exclusion.

## Presentation

- concise final README;
- data-source and data-dictionary documentation;
- 2–3 page market note;
- reproducible commands;
- signed Git history;
- GitHub release tagged `v1.0.0`.

---

# 7. Definition of done

The project is finished only when all of the following are true:

- [x] HEnEx ingestion is automated and validated.
- [x] Structural pre-market blanks are handled only after accounting reconciliation.
- [x] January–July HEnEx panel is complete.
- [x] IPTO version-1 Load/RES forecasts are downloaded and parsed.
- [x] HEnEx/IPTO mismatch on 2026-03-29 is explicit and audited.
- [x] Day 1 data-quality report passes all contracts.
- [ ] Actual Load and RES series are integrated or explicitly excluded.
- [ ] Forecast-error variables are validated.
- [ ] Feature timing and leakage classification are frozen.
- [ ] EDA figures and findings are complete.
- [ ] All mandatory baselines are implemented.
- [ ] Ridge and HistGradientBoosting models are validated chronologically.
- [ ] July test results are reported once under the frozen design.
- [ ] Failure regimes are analysed.
- [ ] Balancing extension is completed or transparently excluded.
- [ ] Final README and market note are complete.
- [ ] Clean-environment reproduction succeeds.
- [ ] Repository is published and tagged `v1.0.0`.

---

# 8. Stretch work after `v1.0.0`

Only after the core release:

1. archived one-day-ahead weather forecasts;
2. quantile forecasts and prediction intervals;
3. comparison of IPTO forecast revisions;
4. a small Streamlit dashboard.

A dashboard must not displace data validation, backtesting or written analysis.
