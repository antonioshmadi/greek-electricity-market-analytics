# 02 - Market EDA

## Question

What structure is visible in Greek Day-Ahead Market prices before fitting a model, using only variables that can be interpreted economically?

## Audited sample

The modelling layer covers **1 January-31 July 2026** at 15-minute resolution. After joining HEnEx with the selected IPTO ISP1 version-1 Load/RES forecasts and excluding the unresolved 29 March time-grid mismatch, it contains **20,256 MTUs across 211 compatible dates**.

The target is highly non-Gaussian: mean MCP is about **95.0 EUR/MWh**, the median is **107.12**, the observed range is **-50.00 to 519.29**, 1,384 MTUs are negative and 460 exceed 200 EUR/MWh.

## Intraday shape

The median price profile is strongly time-dependent. In the pooled Jan-Jul sample, the lowest median quarter-hour is around slot 39 (late morning) at roughly **0.01 EUR/MWh**, while the highest median quarter-hour is around slot 75 (early evening) at roughly **156.5 EUR/MWh**.

![Intraday DAM profile](../reports/figures/intraday_price_profile.png)

This is why a model should not receive much credit for learning time-of-day structure that a simple calendar baseline can capture.

## Weekday versus weekend

The pooled median is about **111.4 EUR/MWh on weekdays** and **93.9 EUR/MWh on weekends**.

![Weekday/weekend profile](../reports/figures/weekday_weekend_profile.png)

Again, this is descriptive rather than causal: weekday effects coexist with demand, RES, outages, fuel prices and cross-border conditions.

## Forecast residual load

Define the pre-decision residual-load forecast

```text
IPTO Load forecast - IPTO RES forecast.
```

Across the full sample, its simple Pearson correlation with DAM price is about **0.85**. The individual Load-forecast correlation is close to zero in the pooled sample, while RES forecast is strongly negative; the difference is much more informative than either headline alone.

![Residual load versus price](../reports/figures/residual_load_vs_price.png)

This is an important market interpretation, but not a pricing law. The same residual load can clear at different prices depending on available thermal/hydro units, imports, outages, constraints and bidding conditions.

## Extreme periods

The maximum observed price is **519.29 EUR/MWh at 21:00 on 30 June 2026**. Nine of the ten largest MTUs occur either on 13 January, 30 June or 1 July, with forecast residual load around 5.9-6.3 GW.

The exact top-ten table is in `reports/interview_results/top_10_price_mtus.csv`.

## Information discipline

EDA is split conceptually into two layers.

**Pre-decision variables** may become predictors: official day-ahead Load/RES forecasts, HEnEx pre-market publications, calendar information and lagged prices.

**Realised variables** are ex-post diagnostics only: actual Load/RES, same-period realised outcomes and balancing/settlement information.

This avoids explaining the past with information that was not available at the forecasting decision.

## DST is a modelling issue, not formatting

On 29 March 2026 HEnEx contains 92 MTUs while the inspected IPTO ISP1 version-1 files contain 96 rows. The pipeline records the disagreement and excludes the date rather than deleting four observations to force a join.

![DST mismatch](../reports/figures/dst_time_grid_mismatch_20260329.png)

The same issue motivates timestamp-based D-1/D-7 lag joins instead of fixed row offsets.
