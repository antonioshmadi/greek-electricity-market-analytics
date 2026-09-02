# 03 - Leakage-free day-ahead forecasting

## Question

Can transparent models improve on simple persistence baselines when evaluated strictly out of sample, and does the answer change in stressed price periods?

The target is the HEnEx Day-Ahead Market clearing price by 15-minute MTU.

## Frozen chronological design

- **Train:** January-May 2026
- **Validation:** June 2026
- **Test:** July 2026

No random split is used. Power prices are non-stationary time series; random splitting can put future regimes into training and materially overstate operational performance.

## Baselines before complexity

The benchmark ladder is:

1. D-1 price at the same local delivery timestamp;
2. D-7 price at the same local delivery timestamp;
3. expanding median for the same weekday and quarter-hour;
4. Ridge regression;
5. Histogram Gradient Boosting.

D-1 and D-7 are calendar-timestamp joins rather than row-based `shift(96)` / `shift(672)` operations.

## Information contract

The model can use deterministic calendar variables, historical DAM prices, official day-ahead Load/RES forecasts and HEnEx pre-market information available before the decision. It excludes same-period actual/SCADA data, balancing and imbalance outcomes, realised forecast errors and settlement information.

## First frozen results

| Model | June MAE | July MAE | July RMSE | July top-decile MAE |
|---|---:|---:|---:|---:|
| D-1 | 25.25 | **27.00** | 39.99 | 37.66 |
| D-7 | 24.44 | 27.14 | 40.98 | 36.11 |
| Hour-of-week median | 25.47 | 30.06 | 39.26 | 54.66 |
| Ridge | 24.98 | 28.62 | **35.24** | **23.37** |
| HistGradientBoosting | **18.11** | 37.57 | 49.59 | 57.44 |

The HGB result is the key warning. It improves strongly on validation and then fails badly in July. The test is not used to tune it away; the failure is reported.

![Validation to July](../reports/figures/validation_to_july_mae.png)

## Why one metric is not enough

D-1 has the best July MAE. Ridge has worse average MAE but lower RMSE and much lower error in the highest realised price decile.

A paired whole-day bootstrap gives a Ridge-minus-D-1 overall MAE interval of roughly `[-3.49, 6.46] EUR/MWh`, so there is no robust claim that Ridge wins on average. In the highest-price decile, the Ridge-minus-D-1 error difference is about `-14.29 EUR/MWh`, with a day-block interval roughly `[-21.39, -5.82]`.

That is the more trading-relevant result: the model ranking changes when the loss function focuses on stressed periods.

## Regime / covariate shift

July is not statistically identical to the previous months. Mean DAM price increases from about 92.9 EUR/MWh in June to 110.0 EUR/MWh in July, while several pre-decision features also move materially. For example, mean IPTO Load forecast rises from about 5.87 GW to 7.07 GW.

![Price distribution shift](../reports/figures/price_distribution_shift.png)

This does not identify a unique cause of the HGB failure. It does show that a flexible model can learn conditional relationships that are unstable across market regimes.

## Post-hoc robustness check

After observing the full-feature test result, I ran a labelled **post-hoc** robustness specification using only calendar/lags plus IPTO Load/RES forecasts and forecast residual load. It is reported separately from the original held-out evaluation.

The broad conclusion survives: D-1 remains the best July MAE baseline; Ridge remains relatively stronger in large-error/high-price regimes; HGB still degrades materially from validation to July.

See `reports/interview_results/stable_feature_robustness.csv`.

## Reproduce

```bash
python scripts/run_interview_backtest.py \
  --input data/processed/market_panel.parquet \
  --output-dir reports/interview_results
```

## Interpretation discipline

A lower DAM-price MAE is not automatically a profitable trading strategy. Forecasting is one input into a decision. Position size, uncertainty, liquidity, intraday execution and imbalance exposure determine economic value.
