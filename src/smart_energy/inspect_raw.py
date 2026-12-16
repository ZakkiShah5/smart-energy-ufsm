import logging

from smart_energy.config import RAW_DATA_DIR
from smart_energy.ingest import SchemaError, load_all
from smart_energy.logging_setup import setup_logging

import utils.transport
import utils.session
logger = logging.getLogger(__name__)


def main(folder=RAW_DATA_DIR) -> None:
    setup_logging()
    try:
        load_all(folder)
    except (FileNotFoundError, SchemaError, ValueError) as exc:
        logger.critical("Ingestion failed for %s: %s", folder, exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
