# Interview case study: from market data to trading risk

## One-sentence question

**Can I build a Greek power-market forecast using only information that was genuinely available at decision time, and then distinguish ordinary forecast error from economically important error?**

## 1. Data first

The project aligns official HEnEx and IPTO publications at 15-minute resolution. The audited Jan-Jul sample contains **20,256 merged MTUs across 211 compatible dates**.

![Audited data pipeline](figures/audited_data_pipeline.png)

On 29 March 2026 HEnEx has 92 MTUs while the inspected IPTO ISP1 version-1 files contain 96. Rather than deleting four observations to manufacture a match, the pipeline records the mismatch and excludes the date.

![DST mismatch](figures/dst_time_grid_mismatch_20260329.png)

**Interview point:** electricity-market forecasting is a time-grid and information-lineage problem before it is a machine-learning problem.

## 2. Freeze the information set

Same-period actual Load/RES, realised generation, balancing outcomes and settlement information are forbidden day-ahead predictors. Official pre-decision forecasts, HEnEx pre-market publications, calendar effects and lagged prices are admissible.

D-1/D-7 lags are matched by calendar timestamp rather than row count.

## 3. The test did not give the easy ML story

The June validation ranking is led by HGB with MAE **18.11 EUR/MWh**. On July, HGB deteriorates to **37.57**. The simple D-1 baseline is best on July average MAE at **27.00**.

Ridge is slightly worse on July MAE (**28.62**) but materially better on RMSE (**35.24**) and on the highest-price-decile MAE (**23.37**, versus **37.66** for D-1).

![July metrics](figures/july_metric_comparison.png)

This is the central project result: **validation improvement does not guarantee robustness, and the model ranking depends on the economic loss function.**

A paired whole-day bootstrap does not support a claim that Ridge beats D-1 on average MAE, but it does support a meaningful Ridge advantage in the highest-price decile.

## 4. A concrete failure case

30 June contains an extreme evening price spike, including **519.29 EUR/MWh at 21:00**. D-1 persistence carries that pattern into 1 July. On 1 July its daily MAE rises to roughly **66.0 EUR/MWh**. A stable-input Ridge robustness model is around **35.4 EUR/MWh** that day.

![1 July](figures/hero_day_20260701.png)

This is not evidence that Ridge is always superior; later July days contain the opposite ranking. It demonstrates why failure-regime analysis matters.

## 5. Why the nonlinear model may have failed

The project does not claim a single causal explanation. July has a higher target-price distribution and material shifts in several pre-decision covariates. For example, mean IPTO Load forecast rises from roughly **5.87 GW in June to 7.07 GW in July**. Flexible tree models can be especially sensitive when learned conditional relationships move across regimes.

![Daily error](figures/july_daily_mae.png)

A post-hoc stable-input robustness specification reduces but does not eliminate the nonlinear degradation. That result is explicitly labelled post-hoc and is kept separate from the original held-out evaluation.

## 6. From forecast error to trading risk

A trader ultimately cares about exposure, not just statistical score. For a producer, a simplified ex-post spread diagnostic is

`Delta P&L = (MQ - MS) x (P_I - P_DA)`.

The same 20 MWh quantity error can be almost irrelevant at a small imbalance spread and severe during a stressed period.

**Interview point:** the eventual object is the joint distribution of quantity uncertainty and price uncertainty, followed by a position decision under risk constraints.

## 7. What I would build next

The next production-oriented extension is an as-of dataset containing multiple official forecast vintages, actual Load/RES, unit availability, intraday information and balancing publications with their release timestamps. That supports probabilistic forecasts of system direction and imbalance spread rather than a single DAM point forecast.

> **Takeaway: in short-term power trading, information timing, out-of-sample robustness and the economic location of forecast error matter more than winning one validation metric.**
