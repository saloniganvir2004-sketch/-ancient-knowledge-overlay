import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "dataset-pipeline" / "output"

INPUT = OUTPUT_DIR / "cleaned_dataset_v2.json"
OUTPUT = OUTPUT_DIR / "structured_dataset_v1.json"
REPORT = OUTPUT_DIR / "structure_report_v1.json"

# Verified metadata from the original Vedic Mathematics PDF.
VERIFIED_METADATA = {
    "vedic_math_source_005": {
        "title": (
            "Aryabhata’s pioneer contribution in mathematics: "
            "The father of Indian mathematics"
        ),
        "authors": [
            "Dr. Abul Basar",
            "Shaista",
            "Dr. Mustafa Kamal Ansari",
            "Dr. Iftekhar Ahmad",
            "Dr. Bhavanari Satyanarayana",
            "Dr. Poonam Kumar Sharma",
        ],
        "publication": {
            "journal": "International Journal of Statistics and Applied Mathematics",
            "year": 2024,
            "volume": "9",
            "issue": "2",
            "pages": "116–123",
            "issn": "2456-1452",
        },
    }
}

GENERIC_TITLE = re.compile(r"^source\s*\d+$", re.I)
HEADING = re.compile(
    r"^\s*(abstract|keywords?|introduction|conclusion|"
    r"references|bibliography|works cited)\s*:?\s*$",
    re.I,
)


def resolve_source(item):
    source_file = item.get("source_file")

    if not source_file:
        return None

    path = ROOT / "dataset-pipeline" / "raw_sources" / source_file

    if path.exists():
        return path

    return None


def extract_sections(text):
    lines = text.replace("\r\n", "\n").replace("\r", "\n").splitlines()

    abstract = []
    keywords = []
    main_content = []
    references = []

    current = "main"
    found_abstract = False
    found_keywords = False
    found_references = False

    for line in lines:
        stripped = line.strip()
        heading = stripped.casefold().rstrip(":")

        if heading == "abstract":
            current = "abstract"
            found_abstract = True
            continue

        if heading in {"keywords", "keyword"} or heading.startswith("keywords:"):
            current = "keywords"
            found_keywords = True

            if ":" in stripped:
                value = stripped.split(":", 1)[1].strip()
                if value:
                    keywords.append(value)
            continue

        if heading in {"references", "bibliography", "works cited"}:
            current = "references"
            found_references = True
            continue

        if current == "abstract":
            if heading == "introduction":
                current = "main"
                main_content.append(stripped)
            else:
                abstract.append(line)

        elif current == "keywords":
            if heading == "introduction":
                current = "main"
                main_content.append(stripped)
            else:
                keywords.append(line)

        elif current == "references":
            references.append(line)

        else:
            main_content.append(line)

    def clean_block(lines):
        return "\n".join(lines).strip()

    return {
        "abstract": clean_block(abstract) or None,
        "keywords": clean_block(keywords) or None,
        "main_content": clean_block(main_content),
        "references": clean_block(references) or None,
        "has_abstract_heading": found_abstract,
        "has_keywords_heading": found_keywords,
        "has_references_heading": found_references,
    }


def extract_source_url(text, fallback=None):
    match = re.search(r"^\s*SOURCE_URL:\s*(\S+)", text, re.I | re.M)

    if match:
        return match.group(1).strip()

    return fallback


def structure_document(item):
    document_id = item["id"]
    source_path = resolve_source(item)

    if source_path:
        original_text = source_path.read_text(encoding="utf-8", errors="replace")
        source_status = "original_source_loaded"
    else:
        original_text = item.get("content", "")
        source_status = "cleaned_content_fallback"

    sections = extract_sections(original_text)
    verified = VERIFIED_METADATA.get(document_id, {})

    original_title = str(item.get("title") or "").strip()

    if verified.get("title"):
        title = verified["title"]
        title_status = "verified"
    elif original_title and not GENERIC_TITLE.fullmatch(original_title):
        title = original_title
        title_status = "original_title_preserved"
    else:
        title = None
        title_status = "manual_review_required"

    publication = verified.get("publication", {})
    authors = verified.get("authors", [])

    source_url = extract_source_url(
        original_text,
        item.get("source_url")
    )

    retrieval_parts = []

    if sections["abstract"]:
        retrieval_parts.append(sections["abstract"])

    if sections["main_content"]:
        retrieval_parts.append(sections["main_content"])

    retrieval_content = "\n\n".join(retrieval_parts).strip()

    review_reasons = []

    if not title:
        review_reasons.append("title_not_verified")

    if not sections["main_content"]:
        review_reasons.append("main_content_missing")

    if not source_path:
        review_reasons.append("original_source_file_not_found")

    return {
        "id": document_id,
        "title": title,
        "original_title": original_title,
        "title_status": title_status,
        "category": item.get("category"),
        "categories": item.get("categories", [item.get("category")]),
        "source_file": item.get("source_file"),
        "source_url": source_url,
        "authors": authors,
        "publication": publication,
        "abstract": sections["abstract"],
        "keywords": sections["keywords"],
        "main_content": sections["main_content"],
        "references": sections["references"],
        "retrieval_content": retrieval_content,
        "original_source_status": source_status,
        "section_detection": {
            "abstract_found": sections["has_abstract_heading"],
            "keywords_found": sections["has_keywords_heading"],
            "references_found": sections["has_references_heading"],
        },
        "review_status": (
            "review_required" if review_reasons else "structured"
        ),
        "review_reasons": review_reasons,
    }


def main():
    if not INPUT.exists():
        raise SystemExit(f"Input file not found: {INPUT}")

    data = json.loads(INPUT.read_text(encoding="utf-8"))

    structured = [structure_document(item) for item in data]

    ids = [item["id"] for item in structured]

    if len(ids) != len(set(ids)):
        raise SystemExit("Duplicate IDs detected. Output not written.")

    OUTPUT.write_text(
        json.dumps(structured, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    review_items = [
        {
            "id": item["id"],
            "title_status": item["title_status"],
            "reasons": item["review_reasons"],
        }
        for item in structured
        if item["review_reasons"]
    ]

    report = {
        "input_file": str(INPUT),
        "output_file": str(OUTPUT),
        "documents_processed": len(structured),
        "unique_ids": len(set(ids)),
        "verified_titles": sum(
            item["title_status"] == "verified"
            for item in structured
        ),
        "original_titles_preserved": sum(
            item["title_status"] == "original_title_preserved"
            for item in structured
        ),
        "unresolved_titles": sum(
            item["title_status"] == "manual_review_required"
            for item in structured
        ),
        "abstracts_found": sum(
            item["abstract"] is not None
            for item in structured
        ),
        "reference_sections_found": sum(
            item["references"] is not None
            for item in structured
        ),
        "review_required": len(review_items),
        "review_items": review_items,
        "notes": [
            "Original source files were not modified.",
            "References are stored separately from retrieval content.",
            "Only explicitly verified metadata is automatically assigned.",
            "Uncertain titles and metadata are left unresolved.",
            "No Qdrant collections were modified.",
        ],
    }

    REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nDOCUMENT STRUCTURING COMPLETE")
    print("Documents processed:", len(structured))
    print("Unique IDs:", len(set(ids)))
    print("Verified titles:", report["verified_titles"])
    print("Unresolved titles:", report["unresolved_titles"])
    print("Abstracts found:", report["abstracts_found"])
    print("Reference sections found:", report["reference_sections_found"])
    print("Review required:", report["review_required"])
    print("\nCreated:", OUTPUT)
    print("Created:", REPORT)


if __name__ == "__main__":
    main()
