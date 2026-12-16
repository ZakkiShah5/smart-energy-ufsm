"""Meter data sources behind one interface (adapter pattern)."""

import json
import os
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd
import requests

from smart_energy.config import LAPES_API_URL, RAW_DATA_DIR
from smart_energy.ingest import LOCAL_TZ, POWER_COLUMNS, load_all

STANDARD_COLUMNS = ["ts", *POWER_COLUMNS]


class MeterSource(ABC):
    """Anything that can deliver meter readings in the standard schema."""

    @abstractmethod
    def fetch(self, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
        """Return readings with start <= ts < end, using STANDARD_COLUMNS."""


class CsvSource(MeterSource):
    """Manual ISSO WHITE BOX exports in the raw landing zone."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def fetch(self, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
        df = load_all(self.folder)

        mask = (df["ts"] >= start) & (df["ts"] < end)
        return df.loc[mask, STANDARD_COLUMNS].reset_index(drop=True)


API_FIELDS = {
    "potenciaAtivaFundamentalHarmonicaTotal": "active_power_total_w",
    "potenciaAtivaFundamentalHarmonicaA": "active_power_phase_a_w",
    "potenciaAtivaFundamentalHarmonicaB": "active_power_phase_b_w",
    "potenciaAtivaFundamentalHarmonicaC": "active_power_phase_c_w",
}


def _utc_iso(ts: pd.Timestamp) -> str:
    return ts.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


class ApiSource(MeterSource):
    """LAPES supervisory API (UFSM network only). Hourly averages = same values as the CSVs."""

    def __init__(self, base_url: str, meter_id: int = 14, timeout: int = 30) -> None:
        self.base_url = base_url.rstrip("/")
        self.meter_id = meter_id
        self.timeout = timeout

    def _get_all_pages(self, start: pd.Timestamp, end: pd.Timestamp) -> list[dict]:
        params = {
            "meterId": self.meter_id,
            "startDate": _utc_iso(start),
            "endDate": _utc_iso(end),
            "aggregation": "1 hour",
            "fields": json.dumps(list(API_FIELDS)),
            "limit": 1000,
        }
        items: list[dict] = []
        while True:
            r = requests.get(f"{self.base_url}/telemetry", params=params, timeout=self.timeout)
            r.raise_for_status()
            body = r.json()
            items.extend(body["data"])
            pagination = body.get("pagination", {})
            if not pagination.get("hasNextPage"):
                break
            params["cursor"] = pagination["nextCursor"]
        return items

    def fetch(self, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
        items = self._get_all_pages(start, end)
        rows = [
            {"ts": d["time"], **d["measurements"]}
            for d in items
            if d["status"] == "success" and d["measurements"]
        ]
        df = pd.DataFrame(rows, columns=["ts", *API_FIELDS])
        df = df.rename(columns=API_FIELDS)
        df["ts"] = pd.to_datetime(df["ts"], utc=True).dt.tz_convert(LOCAL_TZ)
        mask = (df["ts"] >= start) & (df["ts"] < end)
        return df.loc[mask].sort_values("ts").loc[:, STANDARD_COLUMNS].reset_index(drop=True)


def get_source() -> MeterSource:
    """Factory: pick the source from the METER_SOURCE setting (default 'csv')."""

    kind = os.getenv("METER_SOURCE", "csv")

    if kind == "csv":
        return CsvSource(RAW_DATA_DIR)
    elif kind == "api":
        if not LAPES_API_URL:
            raise RuntimeError("METER_SOURCE=api but LAPES_API_URL is not set in .env")
        return ApiSource(LAPES_API_URL)
    else:
        raise ValueError(f"Unknow METER_SOURCE: {kind}")
