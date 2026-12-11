import logging
from smart_energy.config import PROJECT_ROOT

LOG_DIR = PROJECT_ROOT / "logs"

def setup_logging(level: int = logging.INFO) -> None:
    LOG_DIR.mkdir(exist_ok=True) 
    logging.basicConfig(
        level=level,                                      # 2
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",  # 3
        handlers=[
            logging.StreamHandler(),                      # 4
            logging.FileHandler(LOG_DIR / "pipeline.log", encoding="utf-8"),  # 5
        ],
    )