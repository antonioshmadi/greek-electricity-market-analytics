# Greek electricity market analytics - interview note

## What the project demonstrates

This project uses official HEnEx and IPTO data to build a reproducible 15-minute view of the Greek electricity market. It demonstrates time-aware data engineering, strict information timing and out-of-sample model evaluation rather than a claim of a profitable trading strategy.

## Data layer

For 1 January-31 July 2026, the pipeline produces 20,348 HEnEx MTUs and 20,352 IPTO ISP1 version-1 Load/RES rows. After excluding the unresolved 29 March grid mismatch, the modelling panel contains **20,256 rows across 211 delivery dates**.

The 29 March case is deliberate: HEnEx has 92 MTUs while the inspected IPTO ISP1 files contain 96. The raw sources are preserved; no arbitrary four-row deletion is used.

## Forecasting result

The fixed design is Jan-May training, June validation and July test.

The nonlinear HGB model wins June validation MAE at **18.11 EUR/MWh**, but deteriorates to **37.57** in July. D-1 persistence is best on July MAE at **27.00**. Ridge has July MAE **28.62**, but lower RMSE (**35.24**) and much lower highest-price-decile MAE (**23.37**) than D-1 (**37.66**).

The result changes the project narrative. The point is not that a complex model beats persistence; it is that validation ranking can fail under market shift, and different loss functions emphasise different trading risks.

A paired day-block robustness check does not show a stable overall-MAE Ridge win over D-1, but does show a sizeable Ridge advantage in the highest-price decile.

## Trading interpretation

For a physical producer, a useful simplified ex-post diagnostic is

`(actual quantity - final market position) x (imbalance price - DAM price)`.

It is not a complete Greek settlement formula. It simply makes clear that quantity error becomes economically important through its interaction with the price spread.

## Limitations

The current dataset does not yet integrate a fully vintage-aware history of actual Load/RES, intraday execution and balancing outcomes. The natural next step is an as-of dataset with publication timestamps, followed by probabilistic system-direction/spread forecasts and position optimisation under risk limits.
