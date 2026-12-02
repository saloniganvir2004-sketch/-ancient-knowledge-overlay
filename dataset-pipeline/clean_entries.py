import re
import hashlib
from collections import Counter
from pathlib import Path

from config import OUTPUT_DIR, LOGS_DIR
from utils import setup_logger, load_json, save_json

logger = setup_logger(LOGS_DIR / "cleaning.log")

STAGING_FILE = OUTPUT_DIR / "dataset_staging.json"
CLEANED_FILE = OUTPUT_DIR / "cleaned_dataset.json"
REPORT_FILE = OUTPUT_DIR / "cleaning_report.json"

NAVIGATION_LINES = {
    "home", "about us", "contact us", "privacy policy",
    "terms and conditions", "sign in", "log in",
    "skip to main content", "skip to main navigation",
    "shopping cart", "view cart", "advertisement",
    "advertise with us", "subscribe now", "write for us",
}

PROMOTIONAL_LINES = {
    "buy now", "shop now", "add to cart",
    "limited time offer", "special discount", "order today",
}

def normalize_line(line):
    return re.sub(r"\s+", " ", line).strip()


def clean_content(content):
    original_words = len(content.split())

    source_match = re.search(
        r"SOURCE_URL:\s*(https?://\S+)",
        content,
        re.IGNORECASE,
    )

    source_url = (
        source_match.group(1).rstrip(".,)")
        if source_match else ""
    )

    if source_match:
        content = content.replace(source_match.group(0), "", 1)

    lines = content.splitlines()

    cleaned_lines = []
    removed_navigation = 0
    removed_promotional = 0
    removed_duplicates = 0
    seen_paragraphs = set()

    for line in lines:
        line = normalize_line(line)

        if not line:
            if cleaned_lines and cleaned_lines[-1] != "":
                cleaned_lines.append("")
            continue

        normalized = line.lower().strip(" |•-")

        if normalized in NAVIGATION_LINES:
            removed_navigation += 1
            continue

        if normalized in PROMOTIONAL_LINES:
            removed_promotional += 1
            continue

        # Remove exact duplicate paragraphs, not partial matches.
        paragraph_hash = hashlib.sha256(
            normalized.encode("utf-8")
        ).hexdigest()

        if paragraph_hash in seen_paragraphs:
            removed_duplicates += 1
            continue

        seen_paragraphs.add(paragraph_hash)
        cleaned_lines.append(line)

    cleaned_text = "\n".join(cleaned_lines).strip()

    if source_url:
        cleaned_text = (
            f"SOURCE_URL: {source_url}\n\n{cleaned_text}"
        )

    return cleaned_text, {
        "original_words": original_words,
        "cleaned_words": len(cleaned_text.split()),
        "removed_navigation_lines": removed_navigation,
        "removed_promotional_lines": removed_promotional,
        "removed_duplicate_lines": removed_duplicates,
        "information_retention": round(
            len(cleaned_text.split()) / max(original_words, 1),
            4,
        ),
    }


def extract_title(content, fallback):
    for line in content.splitlines():
        line = line.strip()

        if (
            15 <= len(line) <= 150
            and not line.lower().startswith("source_url:")
            and not line.startswith("http")
            and not re.match(
                r"^(abstract|keywords|introduction|references|methodology)\b",
                line,
                re.IGNORECASE,
            )
        ):
            return line

    return fallback


def main():
    dataset = load_json(STAGING_FILE)

    if not isinstance(dataset, list) or not dataset:
        raise ValueError(
            "Invalid staging dataset. Existing files were not modified."
        )

    cleaned_dataset = []
    reports = []
    id_counts = Counter()

    for entry in dataset:
        category = str(entry.get("category", "")).strip().lower()
        source_file = entry.get("source_file", "")
        content = entry.get("content", "")

        if not category or not content.strip():
            reports.append({
                "source_file": source_file,
                "status": "flagged",
                "reason": "Missing category or content",
            })
            continue

        cleaned_content, stats = clean_content(content)

        # Preserve short entries and flag them for human review.
        status = (
            "review_required"
            if stats["cleaned_words"] < 50
            else "cleaned"
        )

        base_id = f"{category}_{Path(source_file).stem}"
        id_counts[base_id] += 1

        unique_id = (
            base_id if id_counts[base_id] == 1
            else f"{base_id}_{id_counts[base_id]}"
        )

        source_url_match = re.search(
            r"SOURCE_URL:\s*(https?://\S+)",
            cleaned_content,
            re.IGNORECASE,
        )

        title = extract_title(
            cleaned_content,
            entry.get("title", unique_id),
        )

        cleaned_dataset.append({
            "id": unique_id,
            "category": category,
            "source_file": source_file,
            "title": title,
            "content": cleaned_content,
            "source_url": (
                source_url_match.group(1).rstrip(".,)")
                if source_url_match else ""
            ),
        })

        reports.append({
            "id": unique_id,
            "source_file": source_file,
            "status": status,
            "title": title,
            **stats,
        })

    ids = [entry["id"] for entry in cleaned_dataset]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate IDs detected. Nothing saved.")

    save_json(cleaned_dataset, CLEANED_FILE)
    save_json(reports, REPORT_FILE)

    print("\nCLEANING COMPLETE")
    print("Original entries:", len(dataset))
    print("Preserved entries:", len(cleaned_dataset))
    print(
        "Flagged for review:",
        sum(r.get("status") == "review_required" for r in reports),
    )
    print("Unique IDs:", len(set(ids)))
    print("Cleaned dataset:", CLEANED_FILE)
    print("Cleaning report:", REPORT_FILE)


if __name__ == "__main__":
    main()
