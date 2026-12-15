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

    df["ts"] = pd.to_datetime(df["ts"], format=TS_FORMAT)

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


def read_all(folder: Path) -> pd.DataFrame:
    """Read every ISSO export in a folder and stack them into one DataFrame."""
    files = sorted(folder.glob("*.csv"))

    if not files:
        raise FileNotFoundError(f"No CSV files found in {folder}")

    df = pd.concat([read_export(p) for p in files], ignore_index=True)
    return df.sort_values("ts", ignore_index=True)


def drop_marker_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Remove the empty HH:59:59 rows that ISSO writes after an outage."""

    is_marker = (
        (df["ts"].dt.minute == 59)
        & (df["ts"].dt.second == 59)
        & df[POWER_COLUMNS].isna().all(axis=1)
    )
    n_markers = is_marker.sum()

    # TODO 1: log a WARNING with how many marker rows were found (is_marker.sum())
    if n_markers:
        logger.warning("%d marker rows found.", n_markers)

    # TODO 2: return df without those rows (hint: df[~is_marker]) and reset the index
    df = df[~is_marker].reset_index(drop=True)
    return df


def drop_duplicate_readings(df: pd.DataFrame) -> pd.DataFrame:
    """Keep one row per timestamp; fail loudly if duplicates disagree."""

    dup_mask = df["ts"].duplicated(keep=False)

    if not dup_mask.any():
        return df

    # Drop identical copies first; if a timestamp is STILL repeated, its values differ
    distinct = df[dup_mask].drop_duplicates(subset=["ts", *POWER_COLUMNS])
    has_conflict = distinct["ts"].duplicated().any()

    # TODO 3: if has_conflict, raise ValueError with a clear message
    if has_conflict:
        bad_ts = distinct.loc[distinct["ts"].duplicated(keep=False), "ts"].unique()
        raise ValueError(f"Conflicting readings for the same timestamp(s): {list(bad_ts)}")
    # TODO 4: otherwise log a WARNING with the number of duplicate rows, then

    logger.warning("Dropped %d identical duplicate rows", dup_mask.sum() - len(distinct))

    return df.drop_duplicates(subset="ts", keep="first", ignore_index=True)


def find_missing_hours(df: pd.DataFrame) -> pd.DatetimeIndex:
    """Roll call: every expected hourly timestamp that has no reading."""
    # TODO 5: expected = pd.date_range(start=..., end=..., freq="h")  (use min and max of df["ts"])
    min_ts = df["ts"].min()
    max_ts = df["ts"].max()
    expected = pd.date_range(start=min_ts, end=max_ts, freq="h")

    # TODO 6: return expected.difference(df["ts"])
    return expected.difference(df["ts"])


def load_all(folder: Path) -> pd.DataFrame:
    """Read, combine and check all exports. Gaps are reported, not filled (Stage 4)."""
    df = read_all(folder)
    df = drop_marker_rows(df)
    df = drop_duplicate_readings(df)
    missing = find_missing_hours(df)

    logger.info("Loaded %d readings from %s to %s", len(df), df["ts"].min(), df["ts"].max())
    if len(missing):
        logger.warning("%d missing hours: %s", len(missing), ", ".join(str(t) for t in missing))
    return df
