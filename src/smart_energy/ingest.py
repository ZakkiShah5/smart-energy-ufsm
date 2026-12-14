"""Read ISSO WHITE BOX CSV exports into a standard DataFrame."""

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


COLUMN_MAP = {
    "Data": "ts",
    "P. Ativa Fund+Harm": "active_power_total_w",
    "P. Ativa Fund+Harm A": "active_power_phase_a_w",
    "P. Ativa Fund+Harm B": "active_power_phase_b_w",
    "P. Ativa Fund+Harm C": "active_power_phase_c_w",
}

POWER_COLUMNS = [name for name in COLUMN_MAP.values() if name != "ts"]
TS_FORMAT = "%d/%m/%Y %H:%M:%S"
LOCAL_TZ = "America/Sao_Paulo"


class SchemaError(Exception):
    """Raised when an export is missing expected columns."""


def parse_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    """Turn the text 'ts' column into a tz-aware datetime in local Brazil time."""
    df = df.copy()

    # TODO 1: parse df["ts"] with pd.to_datetime using TS_FORMAT
    df["ts"] = pd.to_datetime(df["ts"], format=TS_FORMAT)

    # TODO 2: make it aware with .dt.tz_localize(LOCAL_TZ, ambiguous="raise", nonexistent="raise")
    df["ts"] = df["ts"].dt.tz_localize(LOCAL_TZ, ambiguous="raise", nonexistent="raise")
    return df


def read_export(path: Path) -> pd.DataFrame:
    """Read one ISSO export and return it with standard column names."""
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str)

    missing = set(COLUMN_MAP) - set(df.columns)

    if missing:
        raise SchemaError(f"{path.name}: missing columns {sorted(missing)}")

    df = df[list(COLUMN_MAP)]
    df = df.rename(columns=COLUMN_MAP)

    for col in POWER_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = parse_timestamps(df)

    df["source_file"] = path.name

    logger.info("Read %s, %d rows", path.name, len(df))

    return df
