from __future__ import annotations

import pandas as pd


def fixed_2026_split(frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """January-May train, June validation, July held-out test."""
    ts = pd.to_datetime(frame["delivery_timestamp_local"])
    return {
        "train": frame.loc[(ts >= "2026-01-01") & (ts < "2026-06-01")].copy(),
        "validation": frame.loc[(ts >= "2026-06-01") & (ts < "2026-07-01")].copy(),
        "test": frame.loc[(ts >= "2026-07-01") & (ts < "2026-08-01")].copy(),
    }
