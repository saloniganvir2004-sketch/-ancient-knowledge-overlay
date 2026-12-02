from pathlib import Path
from collections import Counter

from config import OUTPUT_DIR, LOGS_DIR
from utils import setup_logger, load_json, save_json

logger = setup_logger(LOGS_DIR / "validation.log")

REQUIRED_FIELDS = [
    "category",
    "source_file",
    "title",
    "content",
]


def validate_entry(entry):
    missing = [
        field for field in REQUIRED_FIELDS
        if not str(entry.get(field, "")).strip()
    ]

    content = entry.get("content", "")
    source_ok = "SOURCE_URL:" in content

    return {
        "valid": not missing and source_ok,
        "missing_fields": missing,
        "source_url_present": source_ok,
    }


def main():
    staging_path = OUTPUT_DIR / "dataset_staging.json"
    dataset = load_json(staging_path)

    valid_dataset = []
    validation_report = []
    id_counts = Counter()

    for entry in dataset:
        result = validate_entry(entry)

        if result["valid"]:
            category = entry["category"].strip().lower()
            source_stem = Path(entry["source_file"]).stem
            base_id = f"{category}_{source_stem}"

            id_counts[base_id] += 1
            entry["id"] = (
                base_id if id_counts[base_id] == 1
                else f"{base_id}_{id_counts[base_id]}"
            )

            valid_dataset.append(entry)
        else:
            logger.warning(
                f"Invalid entry: {entry.get('source_file')} | {result}"
            )

        validation_report.append({
            "id": entry.get("id", "unknown"),
            **result,
        })

    ids = [entry["id"] for entry in valid_dataset]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate IDs detected. Dataset not saved.")

    save_json(valid_dataset, OUTPUT_DIR / "dataset.json")
    save_json(validation_report, OUTPUT_DIR / "validation_report.json")

    print("VALIDATION COMPLETE")
    print("Total staging entries:", len(dataset))
    print("Valid entries:", len(valid_dataset))
    print("Unique IDs:", len(set(ids)))
    print("Invalid entries:", len(dataset) - len(valid_dataset))


if __name__ == "__main__":
    main()
