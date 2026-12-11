import logging
import pandas as pd
from smart_energy.config import RAW_DATA_DIR
from smart_energy.logging_setup import setup_logging

logger = logging.getLogger(__name__)   # one named logger per module

def main() -> None:
    setup_logging()
    files = sorted(RAW_DATA_DIR.glob("*.csv"))
    logger.info("Found %d CSV files in %s", len(files), RAW_DATA_DIR)
    for path in files:
        df = pd.read_csv(path, encoding="utf-8-sig")
        
        # TODO 1: log INFO with the file name and its number of rows
        logger.info("Loaded %s with %d rows", path.name, len(df))
        
        # TODO 2: count rows where the "P. Ativa Fund+Harm" column is empty
        empty_count = int(df["P. Ativa Fund+Harm"].isna().sum())
        
        # TODO 3: if that count > 0, log a WARNING with the file name and the count
        if empty_count > 0:
            logger.warning("%s has %d rows with empty 'P. Ativa Fund+Harm'", path.name, empty_count)
            
    logger.info("Inspection finished")

if __name__ == "__main__":
    main()