import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dataset-pipeline" / "output"

INPUT = OUT / "dataset_staging.json"
OUTPUT = OUT / "cleaned_dataset_v2.json"
REPORT = OUT / "cleaning_report_v2.json"

REFERENCE_HEADINGS = {
    "references", "bibliography", "works cited",
    "literature cited", "references and notes",
    "selected references"
}

DROP_PATTERNS = [
    re.compile(r"^\s*(ISSN|ISBN)\s*[:：]", re.I),
    re.compile(r"^\s*(Received|Accepted|Published|Revised)\s*[:：]", re.I),
    re.compile(r"^\s*(DOI)\s*[:：]", re.I),
    re.compile(r"^\s*©\s*\d{4}", re.I),
    re.compile(r"^\s*https?://\S+\s*$", re.I),
    re.compile(r"^\s*(Volume|Vol\.?|Issue|No\.?)\s*\d+[\s,;].*$", re.I),
    re.compile(r"^\s*International Journal.*$", re.I),
]

AFFILIATION = re.compile(
    r"^\s*(Department of|Faculty of|School of|University|College|"
    r"Institute|Professor,\s*Department|Address\s*:|Email\s*:).*$",
    re.I
)

CITATIONS = re.compile(r"\[(?:\d+(?:\s*[,–-]\s*\d+)*)\]")
WORDS = re.compile(r"\b[\w'-]+\b", re.UNICODE)
SPACES = re.compile(r"\s+")


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize(text):
    return SPACES.sub(" ", text).strip().casefold()


def clean_content(raw):
    lines = str(raw or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    source_url = ""
    kept = []
    removed = Counter()
    in_references = False

    for original in lines:
        line = original.strip()

        if not line:
            if kept and kept[-1] != "":
                kept.append("")
            continue

        if line.startswith("SOURCE_URL:"):
            if not source_url:
                source_url = line.split(":", 1)[1].strip()
            removed["source_url_moved_to_metadata"] += 1
            continue

        heading = re.sub(r"[^a-z ]", "", line.casefold()).strip()

        if heading in REFERENCE_HEADINGS:
            removed["reference_headings_detected_for_review"] += 1
            kept.append(line)
            continue

        # Remove extracted Wikipedia infobox and table rows.
        if line.startswith("|") and line.count("|") >= 2:
            removed["table_or_infobox_lines"] += 1
            continue

        if any(pattern.match(line) for pattern in DROP_PATTERNS):
            removed["publication_metadata_lines"] += 1
            continue

        if AFFILIATION.match(line):
            removed["affiliation_metadata_lines"] += 1
            continue

        if re.fullmatch(r"(?:~\s*)?\d{1,4}(?:\s*~)?", line):
            removed["page_number_lines"] += 1
            continue

        line = CITATIONS.sub("", line)
        line = SPACES.sub(" ", line).strip()

        if line:
            kept.append(line)

    # Remove exact duplicate paragraphs only.
    paragraphs = "\n".join(kept).split("\n\n")
    unique = []
    seen = set()

    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        key = normalize(paragraph)

        if key in seen:
            removed["duplicate_paragraphs"] += 1
            continue

        seen.add(key)
        unique.append(paragraph)

    body = "\n\n".join(unique).strip()
    content = f"SOURCE_URL: {source_url}\n\n{body}".strip() if source_url else body

    return content, source_url, dict(removed)


def make_id(item):
    category = re.sub(
        r"[^a-z0-9]+", "_",
        str(item.get("category") or "uncategorized").casefold()
    ).strip("_")

    source = Path(str(item.get("source_file") or "")).stem
    match = re.search(r"(?:source[_-]?)?(\d+)$", source, re.I)

    suffix = (
        f"source_{int(match.group(1)):03d}"
        if match else re.sub(r"[^a-z0-9]+", "_", source.casefold()).strip("_")
    )

    return f"{category}_{suffix or 'document'}"


def main():
    if not INPUT.exists():
        raise SystemExit(f"Dataset not found: {INPUT}")

    data = json.loads(INPUT.read_text(encoding="utf-8"))

    if not isinstance(data, list):
        raise SystemExit("Expected a JSON list.")

    cleaned = []
    duplicate_map = {}
    removed_totals = Counter()
    review_items = []

    original_words = 0
    cleaned_words = 0

    for item in data:
        if not isinstance(item, dict):
            continue

        raw = item.get("content", item.get("text", ""))
        original_count = len(WORDS.findall(str(raw or "")))
        original_words += original_count

        content, source_url, removed = clean_content(raw)

        removed_totals.update(removed)

        word_count = len(WORDS.findall(content))
        cleaned_words += word_count

        category = str(
            item.get("category") or "uncategorized"
        ).strip().casefold()

        document_id = make_id(item)

        # Hash the body without the source URL.
        body = re.sub(
            r"^SOURCE_URL:[^\n]*\n?",
            "",
            content,
            count=1,
            flags=re.I
        )

        content_hash = digest(normalize(body))

        # Merge exact duplicate documents, retaining their categories.
        if content_hash in duplicate_map:
            existing = duplicate_map[content_hash]

            if category not in existing["categories"]:
                existing["categories"].append(category)

            if source_url and source_url not in existing["source_urls"]:
                existing["source_urls"].append(source_url)

            source_file = item.get("source_file")

            if source_file and source_file not in existing["duplicate_source_files"]:
                existing["duplicate_source_files"].append(source_file)

            existing["duplicate_document_ids"].append(document_id)
            continue

        title = str(item.get("title") or "").strip()

        reasons = []

        if word_count < 50:
            reasons.append("fewer_than_50_words")

        if not title or re.fullmatch(r"source\s*\d+", title, re.I):
            reasons.append("generic_or_missing_title")

        if original_count and word_count / original_count < 0.50:
            reasons.append("less_than_50_percent_word_retention")

        if not content.strip():
            reasons.append("empty_after_cleaning")

        record = dict(item)

        record.update({
            "id": document_id,
            "category": category,
            "categories": [category],
            "content": content,
            "source_url": source_url,
            "source_urls": [source_url] if source_url else [],
            "content_hash": content_hash,
            "cleaning_status": "review_required" if reasons else "cleaned",
            "review_reasons": reasons,
            "original_word_count": original_count,
            "cleaned_word_count": word_count,
            "removed_items": removed,
            "duplicate_source_files": [],
            "duplicate_document_ids": [],
        })

        duplicate_map[content_hash] = record
        cleaned.append(record)

        if reasons:
            review_items.append({
                "id": document_id,
                "category": category,
                "source_file": item.get("source_file"),
                "reasons": reasons,
                "original_word_count": original_count,
                "cleaned_word_count": word_count,
            })

    # Never write output if IDs collide.
    ids = [item["id"] for item in cleaned]
    duplicates = [
        key for key, count in Counter(ids).items() if count > 1
    ]

    if duplicates:
        raise SystemExit(f"Duplicate IDs detected: {duplicates}")

    OUT.mkdir(parents=True, exist_ok=True)

    OUTPUT.write_text(
        json.dumps(cleaned, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    category_counts = Counter()

    for item in cleaned:
        category_counts.update(item["categories"])

    report = {
        "original_documents": len(data),
        "unique_cleaned_documents": len(cleaned),
        "duplicate_documents_merged": len(data) - len(cleaned),
        "unique_document_ids": len(set(ids)),
        "duplicate_ids": duplicates,
        "category_counts": dict(sorted(category_counts.items())),
        "cleaned_documents": sum(
            x["cleaning_status"] == "cleaned" for x in cleaned
        ),
        "review_required_documents": len(review_items),
        "original_word_count": original_words,
        "cleaned_word_count": cleaned_words,
        "word_retention_ratio": round(
            cleaned_words / original_words, 4
        ) if original_words else 0,
        "removed_items_by_reason": dict(removed_totals),
        "review_items": review_items,
        "notes": [
            "Original dataset and existing outputs were not modified.",
            "Exact duplicate bodies are merged and category associations retained.",
            "Bibliography removal requires an explicit recognized heading.",
            "Metadata filtering is conservative and line-based.",
            "Review the output before creating new chunks or embeddings."
        ]
    }

    REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    print("\nCLEANING V2 COMPLETE")
    print("Original documents:", len(data))
    print("Unique cleaned documents:", len(cleaned))
    print("Duplicates merged:", len(data) - len(cleaned))
    print("Unique IDs:", len(set(ids)))
    print("Review required:", len(review_items))
    print("Word retention:", report["word_retention_ratio"])
    print("Categories:", dict(category_counts))
    print("Removed items:", dict(removed_totals))
    print("\nCreated:", OUTPUT)
    print("Created:", REPORT)


if __name__ == "__main__":
    main()
