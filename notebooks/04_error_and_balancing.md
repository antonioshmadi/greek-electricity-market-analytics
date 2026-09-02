# 04 — From forecast error to balancing risk

## Why this stage matters

The most trading-relevant question is not simply “when was the model wrong?” It is “when did being wrong matter economically?”

A DAM-price model can be assessed with MAE and RMSE. A physical portfolio, however, is exposed to a different object: the interaction between its quantity error and the price at which the residual imbalance is settled.

## Producer-side simplified exposure

Let

- `MS` be the final market position for the settlement period;
- `MQ` be realised metered production;
- `P_DA` be the Day-Ahead price;
- `P_I` be the imbalance price.

Define the realised producer position error as

`position_error = MQ - MS`.

Relative to valuing the same realised energy at the DAM price, the simplified imbalance-spread contribution is

`ΔΠ = (MQ - MS) × (P_I - P_DA)`.

Examples:

- `MQ = 100`, `MS = 80`, `P_DA = 100`, `P_I = 140` gives `+€800`;
- the same prices with `MS = 120` gives `-€800`;
- a long 20 MWh position with `P_I = 500` and `P_DA = 100` has an €8,000 absolute spread exposure.

This is an educational decomposition, not a complete settlement ledger. Intraday trades, fees, penalties and exact market rules can add further cash flows.

## Direction is not enough

An upward system condition does **not** mathematically imply `P_I > P_DA`, and a downward condition does not mathematically imply the opposite. The realised spread is what determines the simplified P&L contribution.

Similarly, an observed balancing activation is not identical to a load-forecast error. The system state aggregates load error, RES error, outages, conventional deviations, interconnector effects and other operational factors.

## Ex-post balancing analysis

Actual load/RES and balancing outcomes may be used here because this section is explicitly ex post. They must not be fed back into the day-ahead model.

The useful diagnostics are:

1. load forecast error by MTU;
2. RES forecast error by MTU;
3. an approximate unexpected residual-demand shock;
4. system balancing direction / activated energy;
5. imbalance spread `P_I - P_DA`;
6. absolute imbalance exposure for a specified portfolio error.

The key interview message is that forecast accuracy and economic exposure are different objects. A 20 MWh error with a €2/MWh spread is qualitatively different from the same 20 MWh error with a €400/MWh spread.

## What is empirically complete today

The current Jan-Jul panel does **not** yet contain the fully aligned imbalance-price / balancing-outcome history needed to claim a realised trading P&L. That extension is therefore kept separate from the day-ahead model.

What can already be measured honestly is **where the DAM forecast errors occur**. On the July test, Ridge does not beat D-1 on overall MAE, but it reduces error substantially in the highest realised price decile. A paired whole-day bootstrap places the Ridge-minus-D-1 high-price error difference at about `-14.3 EUR/MWh`, with a 95% interval roughly `[-21.4, -5.8]`.

That is not imbalance P&L. It is evidence that an average-error metric can hide a materially different stress-period error profile.

The next data-engineering step is to join balancing and imbalance publications **as of their actual publication / settlement timestamps**, then evaluate quantity-price exposure without feeding those ex-post variables back into the day-ahead forecast.
