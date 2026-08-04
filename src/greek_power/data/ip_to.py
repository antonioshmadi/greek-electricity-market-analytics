from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
import re
from typing import Any, Iterable

import pandas as pd
import requests

FILE_SEARCH_URL = "https://www.admie.gr/getOperationMarketFilewRange"

ISP1_FORECAST_CATEGORIES = {
    "load": "ISP1DayAheadLoadForecast",
    "res": "ISP1DayAheadRESForecast",
}


@dataclass(frozen=True)
class ISP1ForecastDownloadRecord:
    delivery_date: date
    forecast_type: str
    forecast_version: int
    published_at: datetime
    source_url: str
    description: str
    path: Path


def _date_range(start: date, end: date) -> Iterable[date]:
    if end < start:
        raise ValueError("end must not precede start")
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


CORE_FILE_TYPES = (
    "DayAheadLoadForecast",
    "DayAheadRESForecast",
    "RealTimeSCADASystemLoad",
    "RealTimeSCADARES",
    "RealTimeSCADAImportsExports",
    "IMBABE",
)


def list_operation_market_files(
    start: date,
    end: date,
    file_type: str,
    *,
    timeout: float = 45.0,
    session: requests.Session | None = None,
) -> list[dict[str, Any]]:
    """Query the official IPTO Operation & Market Files API."""
    client = session or requests.Session()
    response = client.get(
        FILE_SEARCH_URL,
        params={
            "dateStart": start.isoformat(),
            "dateEnd": end.isoformat(),
            "FileCategory": file_type,
        },
        timeout=timeout,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list):
        raise ValueError(f"Unexpected IPTO API response for {file_type}")
    return payload


def download_url(url: str, path: Path, *, timeout: float = 60.0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    path.write_bytes(response.content)
    return path


_ISP1_FORECAST_NAME = re.compile(
    r"^(?P<delivery_date>\d{8})_ISP1DayAhead(?P<kind>Load|RES)Forecast_"
    r"(?P<version>\d{2})\.xlsx$",
    re.IGNORECASE,
)


def _as_mtu_number(value: object) -> int | None:
    """Return an integer MTU label when *value* is exactly integer-like."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not number.is_integer():
        return None
    return int(number)


def _find_mtu_header(ws: Any) -> tuple[int, list[int]]:
    """Locate the ordered 1,...,N MTU header in an IPTO workbook.

    Official ISP1 workbooks may insert blank spacer columns inside the MTU
    block (for example between MTU 28 and MTU 29).  Such layout-only gaps
    are ignored, while missing, duplicated, or out-of-order MTU labels are
    still rejected.
    """
    accepted_lengths = {92, 96, 100}
    for row in range(1, min(ws.max_row, 10) + 1):
        numeric_headers = [
            (col, number)
            for col in range(1, ws.max_column + 1)
            if (number := _as_mtu_number(ws.cell(row, col).value)) is not None
        ]
        for start_index, (_, number) in enumerate(numeric_headers):
            if number != 1:
                continue
            columns: list[int] = []
            expected = 1
            for col, candidate in numeric_headers[start_index:]:
                if candidate != expected:
                    break
                columns.append(col)
                expected += 1
            if len(columns) in accepted_lengths:
                return row, columns
    raise ValueError("Could not identify an ordered 92/96/100-MTU header")


def _find_forecast_data_row(ws: Any, header_row: int, mtu_columns: list[int]) -> int:
    """Find the first row below the MTU header containing all forecast values."""
    for row in range(header_row + 1, min(ws.max_row, header_row + 5) + 1):
        values = [ws.cell(row, col).value for col in mtu_columns]
        if all(value is not None for value in values):
            try:
                [float(value) for value in values]
            except (TypeError, ValueError):
                continue
            return row
    raise ValueError("Could not identify the IPTO forecast data row")


def parse_isp1_day_ahead_forecast(path: str | Path) -> pd.DataFrame:
    """Parse one IPTO ISP1 day-ahead Load or RES forecast workbook.

    The official files store MTUs horizontally.  The parser locates the
    contiguous MTU sequence rather than relying on fixed Excel columns, so it
    supports ordinary 96-MTU days and the 92/100-MTU daylight-saving cases.
    It returns one row per delivery MTU and retains the forecast type and file
    version inferred from the official filename.
    """
    from openpyxl import load_workbook

    source = Path(path)
    match = _ISP1_FORECAST_NAME.match(source.name)
    if match is None:
        raise ValueError(f"Unexpected ISP1 forecast filename: {source.name}")

    filename_date = datetime.strptime(match.group("delivery_date"), "%Y%m%d").date()
    forecast_type = match.group("kind").lower()
    version = int(match.group("version"))

    workbook = load_workbook(source, read_only=True, data_only=True)
    if len(workbook.sheetnames) != 1:
        raise ValueError(
            f"Expected one worksheet in {source.name}, found {workbook.sheetnames}"
        )
    worksheet = workbook[workbook.sheetnames[0]]

    header_row, mtu_columns = _find_mtu_header(worksheet)
    data_row = _find_forecast_data_row(worksheet, header_row, mtu_columns)

    workbook_dates: list[date] = []
    for row in range(1, min(worksheet.max_row, data_row) + 1):
        for col in range(1, min(worksheet.max_column, 12) + 1):
            value = worksheet.cell(row, col).value
            if isinstance(value, datetime):
                workbook_dates.append(value.date())
            elif isinstance(value, date):
                workbook_dates.append(value)
    unique_dates = sorted(set(workbook_dates))
    if unique_dates and unique_dates != [filename_date]:
        raise ValueError(
            f"Workbook date {unique_dates} does not match filename date "
            f"{filename_date} in {source.name}"
        )

    mtu = [_as_mtu_number(worksheet.cell(header_row, col).value) for col in mtu_columns]
    expected_mtu = list(range(1, len(mtu_columns) + 1))
    if mtu != expected_mtu:
        raise ValueError(f"Non-contiguous MTU labels in {source.name}")

    raw_values = [worksheet.cell(data_row, col).value for col in mtu_columns]
    values = pd.to_numeric(pd.Series(raw_values), errors="coerce")
    if values.isna().any():
        bad = [expected_mtu[i] for i, missing in enumerate(values.isna()) if missing]
        raise ValueError(f"Missing/non-numeric forecasts at MTUs {bad[:5]} in {source.name}")

    return pd.DataFrame(
        {
            "delivery_date": [filename_date] * len(expected_mtu),
            "mtu": expected_mtu,
            "forecast_type": [forecast_type] * len(expected_mtu),
            "forecast_version": [version] * len(expected_mtu),
            "forecast_value": values.astype(float).to_numpy(),
            "source_file": [source.name] * len(expected_mtu),
        }
    )


def _parse_isp1_metadata_item(item: dict[str, Any]) -> dict[str, Any]:
    """Normalize one ISP1 forecast record returned by the official API."""
    url = str(item.get("file_path", ""))
    filename = Path(url).name
    match = _ISP1_FORECAST_NAME.match(filename)
    if match is None:
        raise ValueError(f"Unexpected ISP1 forecast URL: {url!r}")

    published_raw = str(item.get("file_published", ""))
    try:
        published_at = datetime.strptime(published_raw, "%d.%m.%Y %H:%M")
    except ValueError as exc:
        raise ValueError(
            f"Unexpected publication timestamp {published_raw!r} for {filename}"
        ) from exc

    return {
        "delivery_date": datetime.strptime(
            match.group("delivery_date"), "%Y%m%d"
        ).date(),
        "forecast_type": match.group("kind").lower(),
        "forecast_version": int(match.group("version")),
        "published_at": published_at,
        "source_url": url,
        "description": str(item.get("file_description", "")),
        "filename": filename,
    }


def select_isp1_forecast_metadata(
    start: date,
    end: date,
    *,
    version: int = 1,
    session: requests.Session | None = None,
) -> tuple[list[dict[str, Any]], list[tuple[date, str, str]]]:
    """Select one official ISP1 Load/RES forecast file per date and type.

    Missing or duplicate date/type/version records are returned as explicit
    failures rather than resolved silently.
    """
    expected_dates = list(_date_range(start, end))
    selected: dict[tuple[date, str], dict[str, Any]] = {}
    duplicate_keys: set[tuple[date, str]] = set()
    failures: list[tuple[date, str, str]] = []

    for expected_type, category in ISP1_FORECAST_CATEGORIES.items():
        items = list_operation_market_files(
            start, end, category, session=session
        )
        for item in items:
            try:
                metadata = _parse_isp1_metadata_item(item)
            except ValueError:
                continue
            if metadata["forecast_type"] != expected_type:
                continue
            if metadata["forecast_version"] != version:
                continue
            delivery_date = metadata["delivery_date"]
            if not (start <= delivery_date <= end):
                continue
            key = (delivery_date, expected_type)
            if key in duplicate_keys:
                continue
            if key in selected:
                failures.append(
                    (delivery_date, expected_type, f"duplicate v{version} metadata")
                )
                selected.pop(key)
                duplicate_keys.add(key)
                continue
            selected[key] = metadata

        for delivery_date in expected_dates:
            key = (delivery_date, expected_type)
            if key not in selected and key not in duplicate_keys:
                failures.append(
                    (delivery_date, expected_type, f"missing v{version} metadata")
                )

    records = [selected[key] for key in sorted(selected)]
    failures.sort()
    return records, failures


def download_isp1_forecast_range(
    start: date,
    end: date,
    destination: Path,
    *,
    version: int = 1,
) -> tuple[list[ISP1ForecastDownloadRecord], list[tuple[date, str, str]]]:
    """Download one ISP1 Load and RES forecast version per delivery date."""
    destination = Path(destination)
    records: list[ISP1ForecastDownloadRecord] = []

    with requests.Session() as session:
        metadata, failures = select_isp1_forecast_metadata(
            start, end, version=version, session=session
        )
        for item in metadata:
            path = destination / item["forecast_type"] / item["filename"]
            try:
                if not (path.exists() and path.stat().st_size > 0):
                    download_url(item["source_url"], path)
                if not path.read_bytes()[:2] == b"PK":
                    raise ValueError("download is not an XLSX ZIP container")
                records.append(
                    ISP1ForecastDownloadRecord(
                        delivery_date=item["delivery_date"],
                        forecast_type=item["forecast_type"],
                        forecast_version=item["forecast_version"],
                        published_at=item["published_at"],
                        source_url=item["source_url"],
                        description=item["description"],
                        path=path,
                    )
                )
            except Exception as exc:  # keep batch downloads auditable
                failures.append(
                    (item["delivery_date"], item["forecast_type"], str(exc))
                )

    records.sort(key=lambda record: (record.delivery_date, record.forecast_type))
    failures.sort()
    return records, failures


def write_isp1_manifest(
    records: Iterable[ISP1ForecastDownloadRecord], path: Path
) -> Path:
    """Write a deterministic CSV manifest for downloaded ISP1 forecasts."""
    columns = [
        "delivery_date",
        "forecast_type",
        "forecast_version",
        "published_at",
        "source_url",
        "description",
        "local_path",
    ]
    rows = [
        {
            "delivery_date": record.delivery_date.isoformat(),
            "forecast_type": record.forecast_type,
            "forecast_version": record.forecast_version,
            "published_at": record.published_at.isoformat(timespec="minutes"),
            "source_url": record.source_url,
            "description": record.description,
            "local_path": str(record.path),
        }
        for record in records
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False)
    return path


def build_isp1_forecast_panel(frames: Iterable[pd.DataFrame]) -> pd.DataFrame:
    """Build one wide Load/RES forecast panel from parsed ISP1 workbooks.

    The resulting keys are ``(delivery_date, mtu)``.  Load and RES forecasts
    remain neutrally named ``*_forecast_value`` because the workbooks do not
    state the unit explicitly.  File versions and source filenames are retained
    separately for auditability.
    """
    frame_list = [frame.copy() for frame in frames]
    if not frame_list:
        raise ValueError("No ISP1 forecast frames supplied")

    long = pd.concat(frame_list, ignore_index=True)
    required = {
        "delivery_date",
        "mtu",
        "forecast_type",
        "forecast_version",
        "forecast_value",
        "source_file",
    }
    missing_columns = sorted(required.difference(long.columns))
    if missing_columns:
        raise ValueError(f"Missing ISP1 columns: {missing_columns}")

    allowed_types = {"load", "res"}
    observed_types = set(long["forecast_type"].dropna().astype(str))
    if not observed_types.issubset(allowed_types):
        raise ValueError(f"Unexpected ISP1 forecast types: {sorted(observed_types)}")

    key = ["delivery_date", "mtu", "forecast_type"]
    duplicates = long.duplicated(key, keep=False)
    if duplicates.any():
        sample = long.loc[duplicates, key].head().to_dict("records")
        raise ValueError(f"Duplicate ISP1 date/MTU/type rows: {sample}")

    type_counts = (
        long[["delivery_date", "forecast_type"]]
        .drop_duplicates()
        .groupby("delivery_date")["forecast_type"]
        .agg(lambda values: set(values))
    )
    incomplete_dates = type_counts[type_counts != allowed_types]
    if not incomplete_dates.empty:
        details = {str(day): sorted(types) for day, types in incomplete_dates.items()}
        raise ValueError(f"Dates missing Load or RES forecasts: {details}")

    values = long.pivot(
        index=["delivery_date", "mtu"],
        columns="forecast_type",
        values="forecast_value",
    ).rename(
        columns={
            "load": "ipto_load_forecast_value",
            "res": "ipto_res_forecast_value",
        }
    )
    versions = long.pivot(
        index=["delivery_date", "mtu"],
        columns="forecast_type",
        values="forecast_version",
    ).rename(
        columns={
            "load": "ipto_load_forecast_version",
            "res": "ipto_res_forecast_version",
        }
    )
    sources = long.pivot(
        index=["delivery_date", "mtu"],
        columns="forecast_type",
        values="source_file",
    ).rename(
        columns={
            "load": "ipto_load_source_file",
            "res": "ipto_res_source_file",
        }
    )

    panel = pd.concat([values, versions, sources], axis=1).reset_index()
    panel.columns.name = None
    panel = panel.sort_values(["delivery_date", "mtu"]).reset_index(drop=True)

    required_values = ["ipto_load_forecast_value", "ipto_res_forecast_value"]
    if panel[required_values].isna().any().any():
        raise ValueError("Load/RES MTU grids do not match within at least one date")

    return panel
