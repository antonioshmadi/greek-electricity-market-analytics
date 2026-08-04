# Data sources and intended use

| Source | Dataset | Timing | Project use |
|---|---|---:|---|
| HEnEx | DAM Results | post-auction | target MCP; descriptive cleared volumes |
| HEnEx | DAM Pre-Market Summary | pre-auction | admissible predictive features |
| IPTO | DayAheadLoadForecast | day-ahead | admissible predictive feature |
| IPTO | DayAheadRESForecast | day-ahead | admissible predictive feature |
| IPTO | RealTimeSCADASystemLoad | ex-post | load forecast error and diagnostics |
| IPTO | RealTimeSCADARES | ex-post | RES forecast error and diagnostics |
| IPTO | RealTimeSCADAImportsExports | ex-post | market-state diagnostics |
| IPTO | IMBABE | ex-post, weekly | balancing-risk extension |
| Open-Meteo | Previous Runs API, day-1 | day-ahead | optional weather forecast features |

## Primary keys

The robust market key is `(delivery_date, mtu)` rather than a naive local timestamp. HEnEx documentation allows 92 MTUs on spring daylight-saving days and 100 MTUs on autumn daylight-saving days.

## Unit discipline

Every parsed table must carry an explicit unit in the data dictionary. MW and MWh must not be silently mixed. Market prices are reported in EUR/MWh.
