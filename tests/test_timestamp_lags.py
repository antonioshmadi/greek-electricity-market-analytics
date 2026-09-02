import pandas as pd

from greek_power.features import add_price_lags


def test_calendar_lags_match_by_timestamp_not_row_count():
    # Simulate a short spring-forward day by omitting 03:00 on day 2.
    ts = pd.to_datetime([
        "2026-03-28 02:45", "2026-03-28 03:00", "2026-03-28 03:15",
        "2026-03-29 02:45", "2026-03-29 03:15",
        "2026-03-30 02:45", "2026-03-30 03:00", "2026-03-30 03:15",
    ])
    frame = pd.DataFrame({"delivery_timestamp_local": ts, "mcp_eur_mwh": range(len(ts))})
    out = add_price_lags(frame)

    row = out.loc[out["delivery_timestamp_local"].eq(pd.Timestamp("2026-03-30 03:00"))].iloc[0]
    assert pd.isna(row["mcp_lag_1d"])

    row = out.loc[out["delivery_timestamp_local"].eq(pd.Timestamp("2026-03-30 03:15"))].iloc[0]
    expected = frame.loc[frame["delivery_timestamp_local"].eq(pd.Timestamp("2026-03-29 03:15")), "mcp_eur_mwh"].iloc[0]
    assert row["mcp_lag_1d"] == expected
