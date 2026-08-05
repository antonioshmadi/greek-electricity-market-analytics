# Seven-day execution plan

## Day 1 — Data contracts and HEnEx pipeline ✅

- Download HEnEx Results and Pre-Market Summary files for the full study period.
- Parse all files into tidy 15-minute tables.
- Validate uniqueness of `(delivery_date, mtu)` and one clearing price per MTU.
- Log missing dates, revised versions, 92/96/100-MTU daylight-saving days and schema changes.
- Produce `reports/data_quality_henex.md`.

**Exit condition:** one clean HEnEx panel with no silent duplicates or missing-day ambiguity. **Completed:** executable audit, generated report, raw-version inventory and explicit DST handling.

## Day 2 — IPTO forecasts and actuals

- Query the IPTO file API for load forecast, RES forecast, actual load, actual RES and interconnection flows.
- Inspect and document each source schema before writing parsers.
- Normalize frequencies and units; align all series to HEnEx MTUs.
- Compare day-ahead forecasts with actual realizations.

**Exit condition:** forecast-error columns for load and RES, with unit and timestamp checks.

## Day 3 — Exploratory market analysis

- Price distribution and duration curve.
- Hour-of-day × weekday heatmap.
- Negative-price and top-5% price episodes.
- Generation mix, net imports and residual-demand analysis.
- Forecast-error distributions for load and RES.

**Exit condition:** 6-8 defensible figures and a written list of findings, each linked to a chart/table.

## Day 4 — Forecasting design and baselines

- Freeze the feature-availability table.
- Implement D-1, D-7 and hour-of-week median baselines.
- Build expanding-window validation without random shuffling.
- Fit Ridge regression and inspect coefficients.

**Exit condition:** validated baseline table and one transparent statistical model.

## Day 5 — Nonlinear model and error analysis

- Fit HistGradientBoostingRegressor with limited validation tuning.
- Compare models on the untouched July test set.
- Analyse errors by hour, weekday, price regime, RES forecast and residual demand.
- Add permutation importance; avoid causal language.

**Exit condition:** final model comparison and a clear explanation of when the model fails.

## Day 6 — Balancing-market extension

- Integrate IMBABE settlement-price data if alignment is reliable.
- Study whether load/RES forecast errors are associated with balancing-price stress.
- If the data contract is unstable, document the limitation rather than forcing a result.

**Exit condition:** a small, rigorous extension or a transparent documented exclusion.

## Day 7 — Reproducibility and presentation

- Clean notebooks and move reusable code to `src/`.
- Add tests, type hints, logging and reproducibility instructions.
- Write a 2-3 page market note and a concise README results section.
- Run the project from a clean environment.
- Tag `v1.0.0` and publish the GitHub repository.

**Exit condition:** another person can reproduce the central tables and figures from the instructions.

# Scope control

Core deliverable: HEnEx + IPTO day-ahead price forecasting and forecast-error analysis.

Stretch deliverables, in order:

1. balancing settlement-price analysis;
2. archived day-ahead weather forecasts;
3. quantile prediction intervals;
4. a small Streamlit dashboard.

Do not start a dashboard before the data pipeline, tests and backtest are complete.
