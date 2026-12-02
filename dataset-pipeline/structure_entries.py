

import json
from pathlib import Path
from tqdm import tqdm

from config import RAW_SOURCES_DIR, OUTPUT_DIR, LOGS_DIR
from utils import setup_logger, save_json

logger = setup_logger(LOGS_DIR / "structure.log")


def build_entry(category: str, file_path: Path):
    text = file_path.read_text(encoding="utf-8", errors="ignore")

    return {
        "id": file_path.stem,
        "category": category,
        "source_file": str(file_path.relative_to(RAW_SOURCES_DIR)),
        "title": file_path.stem.replace("_", " ").title(),
        "content": text,
    }


def main():
    dataset = []

    for category_dir in sorted(RAW_SOURCES_DIR.iterdir()):
        if not category_dir.is_dir() or category_dir.name.startswith("_"):
            continue

        for txt_file in tqdm(sorted(category_dir.glob("*.txt")), desc=category_dir.name):
            try:
                dataset.append(build_entry(category_dir.name, txt_file))
            except Exception as exc:
                logger.error(f"Failed to process {txt_file}: {exc}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    save_json(dataset, OUTPUT_DIR / "dataset_staging.json")

    print(f"Structured {len(dataset)} entries.")


if __name__ == "__main__":
    main()