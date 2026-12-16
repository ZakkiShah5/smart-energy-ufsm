"""Meter data sources behind one interface (adapter pattern)."""

import os
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from smart_energy.config import RAW_DATA_DIR
from smart_energy.ingest import POWER_COLUMNS, load_all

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


class ApiSource(MeterSource):
    """Placeholder for the ISSO White Box API or the UFSM supervisory API."""

    def fetch(self, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
        raise NotImplementedError("API access is not available yet; use METER_SOURCE=csv")


def get_source() -> MeterSource:
    """Factory: pick the source from the METER_SOURCE setting (default 'csv')."""

    kind = os.getenv("METER_SOURCE", "csv")

    if kind == "csv":
        return CsvSource(RAW_DATA_DIR)
    elif kind == "api":
        return ApiSource()
    else:
        raise ValueError(f"Unknow METER_SOURCE: {kind}")
