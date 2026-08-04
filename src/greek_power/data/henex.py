from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import requests

LOGGER = logging.getLogger(__name__)

RESULTS_URL = (
    "https://www.enexgroup.gr/documents/20126/200106/"
    "{yyyymmdd}_EL-DAM_Results_EN_v{version:02d}.xlsx"
)
PREMARKET_URL = (
    "https://www.enexgroup.gr/documents/20126/249422/"
    "{yyyymmdd}_EL-DAM_PreMarketSummary_EN_v{version:02d}.xlsx"
)


@dataclass(frozen=True)
class DownloadRecord:
    delivery_date: date
    kind: str
    version: int
    path: Path
    url: str


def _date_range(start: date, end: date) -> Iterable[date]:
    if end < start:
        raise ValueError("end must not precede start")
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def download_henex_file(
    delivery_date: date,
    kind: str,
    destination: Path,
    *,
    versions: Iterable[int] = range(5, 0, -1),
    timeout: float = 45.0,
    session: requests.Session | None = None,
) -> DownloadRecord:
    """Download the highest available file version for one delivery date.

    Files are validated as XLSX ZIP containers before being written. Existing
    files are reused. HEnEx terms of use remain applicable to downloaded data.
    """
    templates = {"results": RESULTS_URL, "premarket": PREMARKET_URL}
    if kind not in templates:
        raise ValueError(f"Unknown HEnEx kind: {kind!r}")

    destination.mkdir(parents=True, exist_ok=True)
    yyyymmdd = delivery_date.strftime("%Y%m%d")
    client = session or requests.Session()
    client.headers.setdefault("User-Agent", "greek-market-analytics/0.1")

    for version in versions:
        filename = (
            f"{yyyymmdd}_EL-DAM_"
            f"{'Results' if kind == 'results' else 'PreMarketSummary'}_EN_v{version:02d}.xlsx"
        )
        path = destination / filename
        url = templates[kind].format(yyyymmdd=yyyymmdd, version=version)
        if path.exists() and path.stat().st_size > 0:
            return DownloadRecord(delivery_date, kind, version, path, url)

        response = client.get(url, timeout=timeout)
        if response.status_code == 404:
            continue
        response.raise_for_status()
        content = response.content
        if not content.startswith(b"PK"):
            LOGGER.warning("Rejected non-XLSX response from %s", url)
            continue
        path.write_bytes(content)
        return DownloadRecord(delivery_date, kind, version, path, url)

    raise FileNotFoundError(f"No {kind} file found for {delivery_date.isoformat()}")


def download_henex_range(
    start: date,
    end: date,
    destination: Path,
    kinds: tuple[str, ...] = ("results", "premarket"),
) -> tuple[list[DownloadRecord], list[tuple[date, str, str]]]:
    records: list[DownloadRecord] = []
    failures: list[tuple[date, str, str]] = []
    with requests.Session() as session:
        for delivery_date in _date_range(start, end):
            for kind in kinds:
                try:
                    records.append(
                        download_henex_file(
                            delivery_date, kind, destination / kind, session=session
                        )
                    )
                except Exception as exc:  # continue and report complete gap list
                    failures.append((delivery_date, kind, str(exc)))
                    LOGGER.error("%s %s: %s", delivery_date, kind, exc)
    return records, failures


def _slug(value: object) -> str:
    text = str(value).strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def parse_results(path: str | Path) -> pd.DataFrame:
    """Parse one HEnEx DAM Results file into a clean long table."""
    raw = pd.read_excel(path)
    raw.columns = [str(column).strip().upper() for column in raw.columns]
    required = {
        "DDAY",
        "SIDE_DESCR",
        "ASSET_DESCR",
        "CLASSIFICATION",
        "DELIVERY_MTU",
        "DELIVERY_DURATION",
        "SORT",
        "MCP",
        "TOTAL_TRADES",
    }
    missing = required.difference(raw.columns)
    if missing:
        raise ValueError(f"Missing Results columns in {path}: {sorted(missing)}")

    frame = raw.rename(
        columns={
            "SIDE_DESCR": "side",
            "ASSET_DESCR": "asset",
            "CLASSIFICATION": "classification",
            "DELIVERY_MTU": "delivery_timestamp_local",
            "DELIVERY_DURATION": "duration_minutes",
            "SORT": "mtu",
            "MCP": "mcp_eur_mwh",
            "TOTAL_TRADES": "traded_mw",
        }
    ).copy()
    dday = frame["DDAY"].astype(str).str.replace(r"\.0$", "", regex=True)
    frame["delivery_date"] = pd.to_datetime(dday, format="%Y%m%d", errors="raise").dt.date
    frame["delivery_timestamp_local"] = pd.to_datetime(
        frame["delivery_timestamp_local"], errors="raise"
    )
    for column in ["duration_minutes", "mtu", "mcp_eur_mwh", "traded_mw"]:
        frame[column] = pd.to_numeric(frame[column], errors="raise")

    price_count = frame.groupby(["delivery_date", "mtu"])["mcp_eur_mwh"].nunique()
    if (price_count > 1).any():
        bad = price_count[price_count > 1].index.tolist()[:5]
        raise ValueError(f"Multiple MCP values for the same MTU: {bad}")

    return frame[
        [
            "delivery_date",
            "mtu",
            "delivery_timestamp_local",
            "duration_minutes",
            "mcp_eur_mwh",
            "side",
            "asset",
            "classification",
            "traded_mw",
        ]
    ].sort_values(["delivery_date", "mtu", "side", "asset", "classification"])


def build_results_panel(results_long: pd.DataFrame) -> pd.DataFrame:
    """Aggregate tidy Results rows into one row per delivery MTU."""
    keys = ["delivery_date", "mtu"]
    base = (
        results_long.groupby(keys, as_index=False)
        .agg(
            delivery_timestamp_local=("delivery_timestamp_local", "first"),
            duration_minutes=("duration_minutes", "first"),
            mcp_eur_mwh=("mcp_eur_mwh", "first"),
        )
    )

    labelled = results_long.copy()
    labelled["trade_key"] = (
        labelled["side"].map(_slug)
        + "__"
        + labelled["asset"].map(_slug)
        + "__"
        + labelled["classification"].map(_slug)
    )
    trades = (
        labelled.pivot_table(
            index=keys,
            columns="trade_key",
            values="traded_mw",
            aggfunc="sum",
            fill_value=0.0,
        )
        .reset_index()
    )
    trades.columns.name = None
    return base.merge(trades, on=keys, how="left", validate="one_to_one")


def _numeric_mtu_columns(raw: pd.DataFrame) -> tuple[int, list[int], date]:
    for row_idx in range(min(10, len(raw))):
        first = pd.to_datetime(raw.iat[row_idx, 0], errors="coerce")
        if pd.isna(first):
            continue
        cols: list[int] = []
        expected = 1
        for col_idx in range(1, raw.shape[1]):
            value = raw.iat[row_idx, col_idx]
            if pd.isna(value):
                if cols:
                    break
                continue
            try:
                number = int(float(value))
            except (TypeError, ValueError):
                break
            if number != expected:
                break
            cols.append(col_idx)
            expected += 1
        if len(cols) in {92, 96, 100}:
            return row_idx, cols, first.date()
    raise ValueError("Could not identify MTU header row")



def fill_premarket_structural_zeros(panel: pd.DataFrame) -> pd.DataFrame:
    """Replace HEnEx blank component cells by zero after accounting checks.

    In the Pre-Market Summary, inactive technology and border-flow components
    are represented by blank cells.  We fill those blanks only when the
    available section total equals the sum of components after treating blanks
    as zero.  A mismatch raises instead of silently changing the data.
    """
    cleaned = panel.copy()
    section_totals = {
        "production": "premarket__production__production",
        "demand": "premarket__demand__demand",
        "imports": "premarket__imports__total_imports",
        "exports": "premarket__exports__total_exports",
    }

    for section, total_column in section_totals.items():
        if total_column not in cleaned.columns:
            continue
        prefix = f"premarket__{section}__"
        component_columns = [
            column
            for column in cleaned.columns
            if column.startswith(prefix) and column != total_column
        ]
        if not component_columns:
            continue

        has_total = cleaned[total_column].notna()
        component_sum = cleaned[component_columns].fillna(0.0).sum(axis=1)
        discrepancy = (component_sum - cleaned[total_column]).abs()
        bad = has_total & discrepancy.gt(1e-8)
        if bad.any():
            examples = cleaned.loc[bad, ["delivery_date", "mtu"]].head().to_dict("records")
            raise ValueError(
                f"Pre-market {section} components do not reconcile with "
                f"{total_column}: {examples}"
            )

        cleaned.loc[has_total, component_columns] = cleaned.loc[
            has_total, component_columns
        ].fillna(0.0)

    return cleaned

def parse_premarket_summary(path: str | Path) -> pd.DataFrame:
    """Parse one HEnEx Pre-Market Summary into one row per MTU.

    The parser retains every labelled series and prefixes it with its logical
    section, avoiding hard-coded row numbers.
    """
    raw = pd.read_excel(path, header=None)
    header_row, mtu_cols, delivery_date = _numeric_mtu_columns(raw)
    n_mtu = len(mtu_cols)
    panel = pd.DataFrame(
        {
            "delivery_date": [delivery_date] * n_mtu,
            "mtu": np.arange(1, n_mtu + 1, dtype=int),
        }
    )

    section = "general"
    section_markers = {
        "total_buy_nominations": "buy_nominations",
        "total_sell_nominations": "sell_nominations",
        "production_technology_mtu": "production",
        "demand_mtu": "demand",
        "border_imports": "imports",
        "border_exports": "exports",
    }
    skip_labels = set(section_markers)

    for row_idx in range(header_row + 1, len(raw)):
        label_raw = raw.iat[row_idx, 0]
        if pd.isna(label_raw):
            continue
        label = _slug(label_raw)
        if label in section_markers:
            section = section_markers[label]
            continue

        values = pd.to_numeric(raw.iloc[row_idx, mtu_cols], errors="coerce")
        if values.notna().sum() == 0:
            continue
        column = f"premarket__{section}__{label}"
        # Duplicate labels can occur in separate sections, but not within one.
        if column in panel.columns:
            raise ValueError(f"Duplicate pre-market series {column!r} in {path}")
        panel[column] = values.to_numpy(dtype=float)

    if panel.shape[1] <= 2:
        raise ValueError(f"No pre-market series extracted from {path}")
    return panel
