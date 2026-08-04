from __future__ import annotations

from collections.abc import Iterable
from datetime import date

import pandas as pd


KEY_COLUMNS = ["delivery_date", "mtu"]


def _validate_unique_keys(frame: pd.DataFrame, *, label: str) -> None:
    missing = [column for column in KEY_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"{label} panel is missing key columns: {missing}")
    duplicates = frame.duplicated(KEY_COLUMNS, keep=False)
    if duplicates.any():
        sample = frame.loc[duplicates, KEY_COLUMNS].head().to_dict("records")
        raise ValueError(f"{label} panel has duplicate date/MTU keys: {sample}")


def build_time_grid_audit(
    henex: pd.DataFrame,
    ipto: pd.DataFrame,
    *,
    excluded_dates: Iterable[date] = (),
) -> pd.DataFrame:
    """Compare daily HEnEx and IPTO MTU counts and mark explicit exclusions."""
    _validate_unique_keys(henex, label="HEnEx")
    _validate_unique_keys(ipto, label="IPTO")

    h_counts = henex.groupby("delivery_date").size().rename("henex_mtu_count")
    i_counts = ipto.groupby("delivery_date").size().rename("ipto_mtu_count")
    audit = pd.concat([h_counts, i_counts], axis=1).reset_index()
    audit["count_match"] = audit["henex_mtu_count"].eq(audit["ipto_mtu_count"])

    excluded = set(excluded_dates)
    observed_dates = set(audit["delivery_date"])
    unknown = sorted(excluded.difference(observed_dates))
    if unknown:
        raise ValueError(f"Excluded dates are absent from both panels: {unknown}")

    audit["excluded"] = audit["delivery_date"].isin(excluded)
    audit["status"] = "matched"
    audit.loc[~audit["count_match"], "status"] = "mismatch"
    audit.loc[audit["excluded"], "status"] = "excluded_mismatch"

    excluded_without_mismatch = audit[audit["excluded"] & audit["count_match"]]
    if not excluded_without_mismatch.empty:
        dates = excluded_without_mismatch["delivery_date"].tolist()
        raise ValueError(f"Explicit exclusions are not time-grid mismatches: {dates}")

    unresolved = audit[~audit["count_match"] & ~audit["excluded"]]
    if not unresolved.empty:
        details = unresolved[
            ["delivery_date", "henex_mtu_count", "ipto_mtu_count"]
        ].to_dict("records")
        raise ValueError(f"Unresolved HEnEx/IPTO time-grid mismatches: {details}")

    return audit.sort_values("delivery_date").reset_index(drop=True)


def merge_henex_ipto_panels(
    henex: pd.DataFrame,
    ipto: pd.DataFrame,
    *,
    excluded_dates: Iterable[date] = (),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Merge HEnEx and IPTO panels after explicit time-grid reconciliation.

    Dates with different daily MTU counts are never removed silently.  Every
    such date must be supplied in ``excluded_dates`` and is recorded in the
    returned audit table.
    """
    audit = build_time_grid_audit(
        henex,
        ipto,
        excluded_dates=excluded_dates,
    )
    excluded = set(excluded_dates)

    h = henex.loc[~henex["delivery_date"].isin(excluded)].copy()
    i = ipto.loc[~ipto["delivery_date"].isin(excluded)].copy()

    key_check = h[KEY_COLUMNS].merge(
        i[KEY_COLUMNS],
        on=KEY_COLUMNS,
        how="outer",
        indicator=True,
        validate="one_to_one",
    )
    unmatched = key_check[key_check["_merge"] != "both"]
    if not unmatched.empty:
        sample = unmatched.head().to_dict("records")
        raise ValueError(f"HEnEx/IPTO keys do not align after exclusions: {sample}")

    merged = h.merge(
        i,
        on=KEY_COLUMNS,
        how="inner",
        validate="one_to_one",
    ).sort_values(KEY_COLUMNS).reset_index(drop=True)

    if len(merged) != len(h) or len(merged) != len(i):
        raise ValueError("Merged row count does not match both reconciled inputs")

    return merged, audit
