# Interview backtest results

These files are generated from the local audited `market_panel.parquet`. Raw exchange data are not redistributed.

## Frozen first run

`validation_metrics.csv` and `july_test_metrics.csv` contain the original fixed Jan-May / June / July comparison.

Headline July results:

- D-1 MAE: **27.00 EUR/MWh**;
- D-7 MAE: **27.14 EUR/MWh**;
- Ridge MAE / RMSE / high-price-decile MAE: **28.62 / 35.24 / 23.37**;
- HGB MAE: **37.57 EUR/MWh**, after **18.11** on June validation.

The HGB validation-to-test deterioration is reported rather than tuned away.

## Paired uncertainty check

`robustness_summary.md` resamples complete July delivery days. It does not support a claim that Ridge beats D-1 on overall MAE, but it does support a sizeable Ridge absolute-error advantage in the highest realised price decile.

## Post-hoc stable-input check

`stable_feature_robustness.csv` removes the more strongly shifting HEnEx pre-market variables and uses calendar/lags plus IPTO Load/RES forecasts and forecast residual load. It is explicitly **post-hoc** and is reported separately from the original held-out evaluation.

The broad result survives: simple persistence remains difficult to beat on average July MAE, while model rankings differ in stressed periods.
