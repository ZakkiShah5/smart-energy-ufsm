import pandas as pd
import pytest
from conftest import row

from smart_energy.ingest import (
    POWER_COLUMNS,
    SchemaError,
    find_missing_hours,
    load_all,
    read_export,
)
from smart_energy.sources import CsvSource

TZ = "America/Sao_Paulo"


def test_read_export_uses_standard_columns(write_csv):
    path = write_csv("a.csv", [row("01/03/2026 00:00:00")])
    assert list(read_export(path).columns) == ["ts", *POWER_COLUMNS, "source_file"]


def test_day_comes_before_month(write_csv):
    path = write_csv("a.csv", [row("01/03/2026 00:00:00")])
    ts = read_export(path)["ts"].iloc[0]
    assert (ts.day, ts.month) == (1, 3)
    assert str(ts.tz) == TZ


def test_missing_column_raises_schema_error(write_csv):
    path = write_csv(
        "bad.csv", ['"01/03/2026 00:00:00","3000"'], header='"Data","P. Ativa Fund+Harm"'
    )
    with pytest.raises(SchemaError):
        read_export(path)


def test_marker_rows_are_dropped(write_csv, tmp_path):
    write_csv(
        "meter.csv",
        [
            row("01/03/2026 00:00:00"),
            row("01/03/2026 01:00:00"),
            '"01/03/2026 01:59:59","","","",""',
            row("01/03/2026 02:00:00"),
        ],
    )
    df = load_all(tmp_path)
    assert len(df) == 3
    assert not (df["ts"].dt.second == 59).any()


def test_missing_hour_is_found(write_csv, tmp_path):
    # TODO 2: write 00:00, 01:00, 03:00 (02:00 missing)
    #         missing = find_missing_hours(load_all(tmp_path))
    #         assert list(missing) == [pd.Timestamp("2026-03-01 02:00", tz=TZ)]
    write_csv(
        "missing.csv",
        [
            row("01/03/2026 00:00:00"),
            row("01/03/2026 01:00:00"),
            row("01/03/2026 03:00:00"),
            row("01/03/2026 04:00:00"),
        ],
    )
    missing = find_missing_hours(load_all(tmp_path))
    assert list(missing) == [pd.Timestamp("2026-03-01 02:00", tz=TZ)]


def test_identical_duplicates_are_dropped(write_csv, tmp_path):
    # TODO 3: write the SAME row in two files ("a.csv", "b.csv"); assert load_all gives 1 row
    write_csv("a.csv", [row("01/03/2026 00:00:00")])
    write_csv("b.csv", [row("01/03/2026 00:00:00")])
    assert len(load_all(tmp_path)) == 1


def test_conflicting_duplicates_raise(write_csv, tmp_path):
    # TODO 4: same timestamp in two files but a different total (e.g. row(..., total="9999"))
    #         assert load_all raises ValueError (pytest.raises)
    write_csv("a.csv", [row("01/03/2026 00:00:00", total="100")])
    write_csv("b.csv", [row("01/03/2026 00:00:00", total="99999")])
    with pytest.raises(ValueError):
        load_all(tmp_path)


def test_csv_source_end_is_exclusive(write_csv, tmp_path):
    # TODO 5: write 00:00, 01:00, 02:00
    write_csv(
        "a.csv",
        [row("01/03/2026 00:00:00"), row("01/03/2026 01:00:00"), row("01/03/2026 02:00:00")],
    )
    start = pd.Timestamp("2026-03-01 00:00", tz=TZ)
    end = pd.Timestamp("2026-03-01 02:00", tz=TZ)
    df = CsvSource(tmp_path).fetch(start, end)

    assert len(df) == 2
    assert df["ts"].max() < end
