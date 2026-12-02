import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dataset-pipeline" / "output"

INPUT = OUT / "cleaned_dataset_v2.json"
OUTPUT = OUT / "structured_dataset_v5.json"
REPORT = OUT / "structure_report_v5.json"

VERIFIED = {
    "vedic_math_source_001": {
        "title": "Mathematics in Ancient India",
        "authors": ["Amartya Kumar Dutta"],
        "publication": {"journal": "Resonance", "date": "April 2002"},
    },
    "vedic_math_source_003": {
        "title": "Algorithmic Analysis of Vedic Mathematics Techniques",
        "authors": ["Dr Yogita"],
        "publication": {
            "journal": "Journal of Emerging Technologies and Innovative Research",
            "year": 2024,
            "volume": "11",
            "issue": "5",
            "pages": "436-438",
        },
    },
    "vedic_math_source_004": {
        "title": (
            "Exploring the Contributions of Ancient Indian Mathematicians "
            "and the Foundations of Modern Mathematics"
        ),
        "authors": ["Ghanshyam Kumar Roy"],
        "publication": {
            "journal": "International Journal of Science and Research",
            "year": 2025,
            "volume": "14",
            "issue": "7",
            "pages": "910-912",
            "doi": "10.21275/SR25711155339",
        },
    },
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
            "pages": "116-123",
            "issn": "2456-1452",
        },
    },
}

def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def read_original(item):
    source_file = item.get("source_file")
    if not source_file:
        return None

    path = ROOT / "dataset-pipeline" / "raw_sources" / source_file
    if not path.is_file():
        return None

    return path.read_text(encoding="utf-8", errors="replace")

def get_url(text, fallback=None):
    import re
    match = re.search(r"^\s*SOURCE_URL:\s*(\S+)", text, re.I | re.M)
    return match.group(1).strip() if match else fallback

def extract_sections(text):
    import re

    sections = {
        "abstract": None,
        "keywords": None,
        "introduction": None,
        "conclusion": None,
        "references": None,
    }

    lines = text.splitlines()
    patterns = {
        "abstract": re.compile(r"^\s*(?:abstract|summary)\s*[:.—-]?\s*$", re.I),
        "keywords": re.compile(r"^\s*(?:keywords?|key\s+words)\s*[:.—-]?\s*(.*)$", re.I),
        "introduction": re.compile(
            r"^\s*(?:(?:\d+(?:\.\d+)*)|[IVX]+)[.)]?\s*introduction\s*$|"
            r"^\s*introduction\s*$", re.I
        ),
        "conclusion": re.compile(
            r"^\s*(?:(?:\d+(?:\.\d+)*)|[IVX]+)[.)]?\s*conclusions?\s*$|"
            r"^\s*conclusions?\s*$", re.I
        ),
        "references": re.compile(
            r"^\s*(?:references|bibliography|works cited|literature cited)\s*$",
            re.I,
        ),
    }

    buffers = {key: [] for key in sections}
    current = None

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("SOURCE_URL:"):
            continue

        matched = None
        for key, pattern in patterns.items():
            match = pattern.match(stripped)
            if match:
                matched = key
                if key == "keywords" and match.group(1).strip():
                    buffers[key].append(match.group(1).strip())
                break

        if matched:
            current = matched
            continue

        if current:
            buffers[current].append(stripped)

    for key, values in buffers.items():
        value = "\n".join(values).strip()
        sections[key] = value or None

    return sections

def classify_source(url):
    url = (url or "").lower()
    if "wikipedia.org/wiki/" in url:
        return "wikipedia"
    if url.endswith(".pdf") or ".pdf?" in url:
        return "academic_paper"
    return "web_article"

def structure(item):
    original = read_original(item)
    source_status = "original_source_loaded"

    if original is None:
        original = item.get("content", "")
        source_status = "cleaned_content_fallback"

    verified = VERIFIED.get(item["id"], {})
    sections = extract_sections(original)
    url = get_url(original, item.get("source_url"))

    # Preserve the complete cleaned content as the retrieval source.
    # Do not rebuild it from heading-based sections.
    retrieval_content = item.get("content", "")

    if not retrieval_content.strip():
        retrieval_content = original

    return {
        "id": item["id"],
        "title": verified.get("title"),
        "title_status": "source_verified" if verified.get("title") else "not_verified",
        "category": item.get("category"),
        "categories": item.get("categories", [item.get("category")]),
        "source_file": item.get("source_file"),
        "source_url": url,
        "source_type": classify_source(url),
        "authors": verified.get("authors"),
        "publication": verified.get("publication"),
        "abstract": sections["abstract"],
        "keywords": sections["keywords"],
        "introduction": sections["introduction"],
        "conclusion": sections["conclusion"],
        "references": sections["references"],
        "retrieval_content": retrieval_content,
        "retrieval_content_origin": (
            "cleaned_dataset_v2" if item.get("content", "").strip()
            else "original_source_fallback"
        ),
        "original_source_status": source_status,
        "metadata_status": "source_verified" if verified else "unverified",
        "review_status": "review_required" if not verified else "metadata_verified",
        "review_reasons": [] if verified else ["metadata_requires_source_verification"],
    }

def main():
    if not INPUT.is_file():
        raise SystemExit(f"Input not found: {INPUT}")

    source_data = load_json(INPUT)
    records = [structure(item) for item in source_data]

    ids = [item["id"] for item in records]
    if len(ids) != len(set(ids)):
        raise SystemExit("Duplicate IDs found. Output not written.")

    OUTPUT.write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    report = {
        "documents_processed": len(records),
        "unique_ids": len(set(ids)),
        "verified_metadata_records": sum(
            item["metadata_status"] == "source_verified" for item in records
        ),
        "verified_titles": sum(
            item["title_status"] == "source_verified" for item in records
        ),
        "authors_verified": sum(bool(item["authors"]) for item in records),
        "abstracts_detected": sum(bool(item["abstract"]) for item in records),
        "keywords_detected": sum(bool(item["keywords"]) for item in records),
        "references_detected": sum(bool(item["references"]) for item in records),
        "empty_retrieval_content": [
            item["id"] for item in records if not item["retrieval_content"].strip()
        ],
        "retrieval_word_counts": {
            item["id"]: len(item["retrieval_content"].split())
            for item in records
        },
        "review_required": sum(
            item["review_status"] == "review_required" for item in records
        ),
        "notes": [
            "Retrieval content is copied from cleaned_dataset_v2 without heading-based reconstruction.",
            "Metadata is populated only from explicitly verified records.",
            "Unverified titles and authors remain null.",
            "Extracted sections are metadata and do not replace retrieval content.",
            "Original source files, previous datasets and Qdrant collections are untouched.",
        ],
    }

    REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nSTRUCTURING V5 COMPLETE")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("\nCreated:", OUTPUT)
    print("Created:", REPORT)

if __name__ == "__main__":
    main()
