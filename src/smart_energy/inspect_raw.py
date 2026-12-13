import logging
from pathlib import Path                                   # 🆕
import pandas as pd
from smart_energy.config import RAW_DATA_DIR
from smart_energy.logging_setup import setup_logging

logger = logging.getLogger(__name__)

TOTAL_POWER_COL = "P. Ativa Fund+Harm"                     # 🆕
EXPECTED_COLUMNS = {"Data", TOTAL_POWER_COL, "P. Ativa Fund+Harm A",
                    "P. Ativa Fund+Harm B", "P. Ativa Fund+Harm C"}   # 🆕

class SchemaError(Exception):                              # 🆕
    """An ISSO export doesn't have the expected columns."""

def read_export(path: Path) -> pd.DataFrame:               # 🆕
    df = pd.read_csv(path, encoding="utf-8-sig")
    missing = EXPECTED_COLUMNS - set(df.columns)
    if missing:
        raise SchemaError(f"missing columns {sorted(missing)}")
    return df

def main(folder: Path = RAW_DATA_DIR) -> None:             # 🆕 folder is now a parameter
    setup_logging()
    files = sorted(folder.glob("*.csv"))
    logger.info("Found %d CSV files in %s", len(files), folder)
    # TODO A: if there are no files, log CRITICAL and raise SystemExit(1)
    if not files:
        logger.critical("No CSV files found in %s", folder)
        raise SystemExit(1)

    failed = []                                            # 🆕
    for path in files:
        try:                                               # 🆕
            df = read_export(path)
        except (SchemaError, pd.errors.EmptyDataError) as exc:
            logger.error("Skipping %s: %s", path.name, exc)
            failed.append(path.name)
            continue

        logger.info("Loaded %s with %d rows", path.name, len(df))
        empty_count = int(df[TOTAL_POWER_COL].isna().sum())
        if empty_count > 0:
            logger.warning("%s has %d outage marker rows", path.name, empty_count)

    # TODO B: if `failed` is not empty, log ERROR listing the files, then raise SystemExit(1)
    if failed:
        logger.error("Failed to load %d file(s): %s", len(failed), ", ".join(failed))
        raise SystemExit(1)
    
    logger.info("Inspection finished")

if __name__ == "__main__":
    main()