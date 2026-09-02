# July held-out test summary

Best persistence baseline: **D-1 same timestamp**, MAE **27.002 EUR/MWh**.

Among the fitted candidate models, **Ridge** has the lowest July MAE, at **28.617 EUR/MWh**.

Ridge is therefore about **6.0% worse than D-1 on average July MAE**, so the project does not claim an overall forecasting improvement over persistence.

However, Ridge has lower July RMSE (**35.244 EUR/MWh** versus **39.988 EUR/MWh** for D-1) and substantially lower MAE in the highest realised price decile (**23.374 EUR/MWh** versus **37.663 EUR/MWh**).

The paired whole-day bootstrap does not establish an overall Ridge MAE advantage, but the high-price-decile error advantage is materially more stable.

These are forecast-error diagnostics, not trading P&L.
