# July paired robustness check

The primary comparison is paired by delivery period. To avoid treating 2,976 quarter-hours as independent observations, uncertainty is checked by resampling **whole delivery days**.

- Overall MAE difference, Ridge minus D-1: **1.61 EUR/MWh**.
- 95% day-block bootstrap interval: **[-3.49, 6.46] EUR/MWh**.
- Ridge beats D-1 on **11 of 31** July days.

The overall interval includes zero, so the project does **not** claim that Ridge has lower average MAE than D-1.

For periods in the highest realised DAM-price decile:

- Ridge-minus-D-1 absolute-error difference: **-14.29 EUR/MWh**.
- 95% day-block bootstrap interval: **[-21.39, -5.82] EUR/MWh**.

Here negative values favour Ridge. The tail result is therefore materially stronger than the overall-MAE comparison.

This is a forecast-error robustness diagnostic, not a trading-P&L confidence interval.
