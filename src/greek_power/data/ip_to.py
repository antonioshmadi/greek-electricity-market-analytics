from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import requests

FILE_SEARCH_URL = "https://www.admie.gr/getOperationMarketFilewRange"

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
