from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_SOURCES_DIR = PROJECT_ROOT / "dataset-pipeline" / "raw_sources"
OUTPUT_DIR = PROJECT_ROOT / "dataset-pipeline" / "output"
CACHE_DIR = PROJECT_ROOT / "dataset-pipeline" / "cache"
LOGS_DIR = PROJECT_ROOT / "dataset-pipeline" / "logs"

REQUEST_TIMEOUT = 30
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/138.0 Safari/537.36"
)