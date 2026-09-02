# Greek Electricity Market Analytics

**15-minute HEnEx + IPTO market data, leakage-aware day-ahead forecasting, and trading-risk diagnostics for the Greek electricity market.**

> The project started as a DAM price-forecasting exercise. The more useful trading question turned out to be broader: **not only when is a forecast wrong, but when is being wrong economically important?**

## Headline result

The first frozen chronological backtest produced a result that is more useful than a simple machine-learning win:

| Model | June validation MAE | July test MAE | July RMSE | July MAE, highest-price 10% |
|---|---:|---:|---:|---:|
| D-1 same timestamp | 25.25 | **27.00** | 39.99 | 37.66 |
| D-7 same timestamp | 24.44 | 27.14 | 40.98 | 36.11 |
| Expanding hour-of-week median | 25.47 | 30.06 | 39.26 | 54.66 |
| Ridge | 24.98 | 28.62 | **35.24** | **23.37** |
| HistGradientBoosting | **18.11** | 37.57 | 49.59 | 57.44 |

All errors are in EUR/MWh. July was held out from model selection. The modelling design was frozen after Jan-May training and June validation; subsequent July reruns were used only to verify reproducibility and were not used to retune the models.

Three conclusions matter:

1. **The simple D-1 baseline wins July MAE.** Complexity is not automatically useful out of sample.
2. **The nonlinear model does not generalise to the July holdout.** HGB looks excellent in June but its July MAE more than doubles. The result is consistent with a non-stationary/covariate-shift problem, but does not by itself identify the cause.
3. **Metric choice changes the trading interpretation.** Ridge does not win average July MAE, but it has lower RMSE and much lower error in the highest-price decile.

![July metric comparison](reports/figures/july_metric_comparison.png)

A paired whole-day bootstrap reinforces that distinction. The overall Ridge-minus-D-1 MAE difference is not statistically stable at day level (95% interval includes zero), while in the highest realised price decile the Ridge absolute-error advantage is about **14.3 EUR/MWh**, with a 95% day-block interval of roughly **5.8 to 21.4 EUR/MWh in Ridge's favour**.

See [`reports/interview_results/`](reports/interview_results/) for the exact generated tables and robustness note.

## What is validated

For **1 Jan-31 Jul 2026**, the pipeline produces:

- **20,348 HEnEx MTUs** across 212 delivery dates;
- **20,352 IPTO ISP1 v1 Load/RES rows** across the same period;
- **20,256 merged MTUs** across 211 compatible dates after the explicit exclusion of 29 Mar 2026;
- no duplicated `(delivery_date, mtu)` keys in the validated HEnEx panel.

![Audited data pipeline](reports/figures/audited_data_pipeline.png)

A useful data-engineering edge case appears on **29 Mar 2026**: HEnEx contains 92 MTUs while the inspected IPTO ISP1 version-1 files contain 96. The project records the mismatch and excludes the date rather than deleting four observations without an authoritative mapping.

![DST mismatch](reports/figures/dst_time_grid_mismatch_20260329.png)

## Forecasting design

The modelling rule is simple: **a predictor must have been available by the forecast decision time, not merely before physical delivery.**

Admissible examples include official day-ahead Load/RES forecasts, HEnEx pre-market publications, deterministic calendar variables and lagged DAM prices. Same-period actual Load/RES, realised outcomes, balancing prices and settlement information are excluded.

The evaluation split is fixed chronologically:

| Period | Role |
|---|---|
| Jan-May 2026 | training |
| Jun 2026 | validation |
| Jul 2026 | test |

No random train/test split is used.

The D-1/D-7 features are matched by **calendar timestamp**, not by `shift(96)`. This prevents silent misalignment around 92/100-MTU daylight-saving days.

## What the test failure taught me

July was a different environment. Mean DAM price increased from about **92.9 EUR/MWh in June to 110.0 EUR/MWh in July**, and several pre-decision features also shifted materially. For example, mean IPTO load forecast rose from about **5.87 GW to 7.07 GW**. HEnEx nomination/export variables also moved.

That does not prove one causal explanation for the HGB failure. It does show why a validation win is not enough in a non-stationary power market.

![Validation to July](reports/figures/validation_to_july_mae.png)

A post-hoc robustness check using only calendar/lags plus IPTO Load/RES forecasts reduces the HGB failure but does not remove it: D-1 still has the best July MAE. Those post-hoc scores are reported separately from the original held-out evaluation and are not used to retune the primary models.

## One useful failure case

On 30 June the DAM reached **519.29 EUR/MWh**. A D-1 persistence forecast therefore carries extreme previous-day values into 1 July. On 1 July, D-1 MAE is about **66.0 EUR/MWh**, whereas the stable-input Ridge robustness model is about **35.4 EUR/MWh**.

![1 July hero day](reports/figures/hero_day_20260701.png)

The point is not that Ridge is always better. It is that different models fail in different regimes, and a trader should care about the *shape and economic location* of errors rather than only one average score.

## Reproduce the backtest

The script accepts either the processed CSV or Parquet panel:

```bash
python scripts/run_interview_backtest.py \
  --input data/processed/market_panel.parquet \
  --output-dir reports/interview_results
```

## From price error to balancing risk

The ex-post extension separates DAM forecast quality from physical portfolio exposure. For a producer, a useful simplified diagnostic is

```text
Delta P&L = (MQ - MS) x (P_I - P_DA)
```

where `MQ-MS` is the realised quantity imbalance and `P_I-P_DA` is the imbalance spread. This is not a complete settlement ledger; it is a transparent way to show why the same quantity error can have very different economic consequences in quiet and stressed periods.

## Recent market snapshot

The repository also contains a **separate August 2026 Greek-market interpretation case**, using recent public DAM statistics, HEnEx market information, IPTO forecast vintages and operational announcements. It is not used to train the Jan-Jul models.

See [`reports/live_market_snapshot_aug2026.md`](reports/live_market_snapshot_aug2026.md).

## Interview route

For a five-minute visual route through the project, start with [`reports/project_walkthrough.md`](reports/project_walkthrough.md). The technical case is in [`reports/interview_case_study.md`](reports/interview_case_study.md).

The core message is:

> **In short-term power trading, prediction quality, information timing, regime stability and the economic consequence of error have to be analysed together.**

## Repository map

```text
data/raw/                  downloaded official files; git-ignored
data/interim/              normalized source tables; git-ignored
data/processed/            audited modelling panel; git-ignored
notebooks/                 analytical notes / notebook specifications
reports/figures/           public figures
reports/interview_results/ audited model outputs
scripts/                   command-line entry points
src/greek_power/           reusable Python package
tests/                     transformation and evaluation tests
```

## Limitations and next steps

This is an analytical portfolio project, **not a claim of a profitable trading strategy**. Important extensions are multiple forecast vintages with publication timestamps, actual Load/RES for ex-post forecast-error attribution, probabilistic price/system-direction forecasts, complete intraday and imbalance cash-flow reconstruction, archived weather forecasts, liquidity/execution costs and position optimisation under explicit risk limits.
