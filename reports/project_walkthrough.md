# Five-minute project walkthrough

This is the shortest interview route through the repository.

## 1. Problem - 30 seconds

The modelling task is Greek DAM price forecasting at 15-minute resolution using official HEnEx and IPTO information.

The trading question is broader:

> **When is the forecast wrong, and when is being wrong economically important?**

## 2. Data audit - 60 seconds

The Jan-Jul layer contains 20,348 HEnEx MTUs, 20,352 IPTO ISP1 v1 Load/RES rows and 20,256 merged observations across 211 compatible dates.

![Audited data pipeline](figures/audited_data_pipeline.png)

On 29 March 2026, HEnEx contains 92 MTUs while the inspected IPTO files contain 96. The project records the mismatch and excludes the day instead of silently deleting four intervals.

![DST mismatch](figures/dst_time_grid_mismatch_20260329.png)

**Point:** power-market modelling is a time-grid/data-lineage problem before it is an ML problem.

## 3. Information discipline - 45 seconds

The model can use only information available before the forecast decision: historical prices, calendar variables, official day-ahead Load/RES forecasts and pre-market publications. Same-period actuals, balancing and settlement outcomes are excluded.

Jan-May is training, June validation, July test. D-1/D-7 lags use calendar timestamps rather than `shift(96)`.

## 4. Real result - 90 seconds

HGB wins June validation MAE (**18.11**) but fails on July (**37.57**). D-1 is the best July average-MAE model (**27.00**). Ridge is slightly worse on MAE (**28.62**) but better on RMSE (**35.24**) and far better on the highest-price-decile MAE (**23.37** versus **37.66** for D-1).

![Model comparison](figures/july_metric_comparison.png)

The correct conclusion is not “Ridge wins” or “ML wins”. It is:

> **model ranking is regime- and loss-function-dependent.**

The whole-day bootstrap does not support a stable Ridge win on average MAE; it does support a meaningful Ridge error reduction in the highest-price tail.

## 5. One memorable day - 45 seconds

30 June has an extreme evening spike, up to **519.29 EUR/MWh**. D-1 carries those values into 1 July and posts daily MAE around **66 EUR/MWh**. A stable-input Ridge robustness model is around **35 EUR/MWh** that day.

![Hero day](figures/hero_day_20260701.png)

This is a clean example of why persistence can be dangerous after a transient spike.

## 6. Why this matters to a trader - 45 seconds

Average DAM error is not the final objective. A simplified producer exposure is

```text
(MQ - MS) * (P_I - P_DA)
```

so the economic importance of a quantity error depends on the contemporaneous price spread. The next extension is therefore a publication-time-aware dataset of forecast revisions, actual Load/RES, intraday actions and balancing outcomes.

## Closing sentence

> **The project taught me that information timing and failure regimes matter more than a good validation score: a model is useful only if it survives out of sample and improves the errors that matter economically.**
