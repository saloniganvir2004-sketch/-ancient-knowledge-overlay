import json
import re
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dataset-pipeline" / "output"

INPUT = OUT / "cleaned_dataset_v2.json"
OUTPUT = OUT / "structured_dataset_v4.json"
REPORT = OUT / "structure_report_v4.json"

# Metadata is populated only where the original source was inspected
# and the corresponding value is explicitly visible.
VERIFIED = {
    "vedic_math_source_001": {
        "title": "Mathematics in Ancient India",
        "authors": ["Amartya Kumar Dutta"],
        "publication": {
            "journal": "Resonance",
            "date": "April 2002",
        },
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

HEADING_RULES = {
    "abstract": re.compile(r"^\s*(?:abstract|summary)\s*[:.—-]?\s*$", re.I),
    "keywords": re.compile(r"^\s*(?:keywords?|key\s+words)\s*[:.—-]?\s*(.*)$", re.I),
    "introduction": re.compile(
        r"^\s*(?:(?:\d+(?:\.\d+)*)|[IVX]+)[.)]?\s*"
        r"introduction\s*[:.—-]?\s*$|^\s*introduction\s*[:.—-]?\s*$",
        re.I,
    ),
    "conclusion": re.compile(
        r"^\s*(?:(?:\d+(?:\.\d+)*)|[IVX]+)[.)]?\s*"
        r"conclusions?\s*[:.—-]?\s*$|^\s*conclusions?\s*[:.—-]?\s*$",
        re.I,
    ),
    "references": re.compile(
        r"^\s*(?:references|bibliography|works cited|literature cited)\s*[:.—-]?\s*$",
        re.I,
    ),
}

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def read_original(item):
    source_file = item.get("source_file")
    if not source_file:
        return None

    path = ROOT / "dataset-pipeline" / "raw_sources" / source_file
    if not path.is_file():
        return None

    return path.read_text(encoding="utf-8", errors="replace")

def get_source_url(text, fallback=None):
    match = re.search(r"^\s*SOURCE_URL:\s*(\S+)", text, re.I | re.M)
    return match.group(1).strip() if match else fallback

def normalize_lines(text):
    result = []
    for raw in text.splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        if line and not line.startswith("SOURCE_URL:"):
            result.append(line)
    return result

def split_sections(lines):
    names = (
        "abstract",
        "keywords",
        "introduction",
        "main_content",
        "conclusion",
        "references",
    )
    buffers = {name: [] for name in names}
    current = "main_content"
    detected = Counter()

    for line in lines:
        matched = None

        for section, pattern in HEADING_RULES.items():
            match = pattern.match(line)
            if match:
                matched = section

                if section == "keywords" and match.group(1).strip():
                    buffers["keywords"].append(match.group(1).strip())
                break

        if matched:
            current = matched
            detected[matched] += 1
            continue

        buffers[current].append(line)

    sections = {
        key: "\n".join(value).strip() or None
        for key, value in buffers.items()
    }
    return sections, dict(detected)

def remove_pdf_repetition(text):
    if not text:
        return None

    output = []
    previous = None

    for line in text.splitlines():
        normalized = re.sub(r"\s+", " ", line).strip()
        if not normalized:
            continue

        # Remove repeated journal headers and standalone page numbers.
        if re.match(r"^(?:p(?:age)?\s*)?\d{1,4}$", normalized, re.I):
            continue
        if normalized == previous:
            continue

        output.append(normalized)
        previous = normalized

    return "\n".join(output).strip() or None

def build_retrieval_content(sections, source_type):
    parts = []

    # Preserve the original body when explicit section boundaries
    # are absent. Never discard a document just because its parser
    # could not identify an Introduction heading.
    for key in ("abstract", "introduction", "main_content", "conclusion"):
        value = sections.get(key)
        if value:
            parts.append(value)

    content = "\n\n".join(parts).strip()
    return remove_pdf_repetition(content)

def classify_source(url, text):
    url = (url or "").lower()

    if "wikipedia.org/wiki/" in url:
        return "wikipedia"

    if url.endswith(".pdf") or ".pdf?" in url:
        return "academic_paper"

    if any(domain in url for domain in (
        "jetir.org", "ijsr.net", "ias.ac.in", "springer.com",
        "ijcrt.org", "ijtsrd.com", "ijrar.org", "researchgate.net",
    )):
        return "academic_paper"

    if re.search(r"\b(?:journal of|volume \d+|issn|abstract:)\b", text[:5000], re.I):
        return "academic_paper"

    return "web_article"

def structure(item):
    original = read_original(item)
    source_status = "original_source_loaded"

    if original is None:
        original = item.get("content", "")
        source_status = "cleaned_content_fallback"

    lines = normalize_lines(original)
    url = get_source_url(original, item.get("source_url"))
    source_type = classify_source(url, original)

    sections, detected = split_sections(lines)
    sections = {
        key: remove_pdf_repetition(value)
        for key, value in sections.items()
    }

    verified = VERIFIED.get(item["id"], {})
    title = verified.get("title")
    authors = verified.get("authors")
    publication = verified.get("publication")

    # Preserve existing title only when it is not a generic placeholder.
    if not title:
        old_title = str(item.get("title") or "").strip()
        if old_title and not re.fullmatch(
            r"(?:source\s*\d+|untitled|unknown|document\s*\d*)",
            old_title,
            re.I,
        ):
            title = old_title
            title_status = "original_dataset_title_unverified"
        else:
            title_status = "not_verified"
    else:
        title_status = "source_verified"

    retrieval_content = build_retrieval_content(sections, source_type)

    reasons = []
    if title_status != "source_verified":
        reasons.append("title_not_source_verified")
    if source_type == "academic_paper" and not authors:
        reasons.append("authors_not_verified")
    if not retrieval_content:
        reasons.append("retrieval_content_empty")
    if source_status != "original_source_loaded":
        reasons.append("original_source_missing")

    return {
        "id": item["id"],
        "title": title,
        "title_status": title_status,
        "category": item.get("category"),
        "categories": item.get("categories", [item.get("category")]),
        "source_file": item.get("source_file"),
        "source_url": url,
        "source_type": source_type,
        "authors": authors,
        "publication": publication,
        "abstract": sections["abstract"],
        "keywords": sections["keywords"],
        "introduction": sections["introduction"],
        "main_content": sections["main_content"],
        "conclusion": sections["conclusion"],
        "references": sections["references"],
        "retrieval_content": retrieval_content,
        "section_detection": detected,
        "source_status": source_status,
        "metadata_status": (
            "source_verified" if item["id"] in VERIFIED else "unverified"
        ),
        "review_status": "review_required" if reasons else "structured",
        "review_reasons": reasons,
    }

def main():
    if not INPUT.is_file():
        raise SystemExit(f"Input not found: {INPUT}")

    source_data = read_json(INPUT)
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
        "source_types": dict(Counter(x["source_type"] for x in records)),
        "source_verified_titles": sum(
            x["title_status"] == "source_verified" for x in records
        ),
        "verified_metadata_records": sum(
            x["metadata_status"] == "source_verified" for x in records
        ),
        "authors_verified": sum(bool(x["authors"]) for x in records),
        "abstracts_detected": sum(bool(x["abstract"]) for x in records),
        "keywords_detected": sum(bool(x["keywords"]) for x in records),
        "conclusions_detected": sum(bool(x["conclusion"]) for x in records),
        "references_detected": sum(bool(x["references"]) for x in records),
        "empty_retrieval_content": [
            x["id"] for x in records if not x["retrieval_content"]
        ],
        "review_required": sum(
            x["review_status"] == "review_required" for x in records
        ),
        "review_items": [
            {
                "id": x["id"],
                "title": x["title"],
                "reasons": x["review_reasons"],
            }
            for x in records if x["review_status"] == "review_required"
        ],
        "notes": [
            "Only explicitly inspected metadata is marked source_verified.",
            "Unverified titles and authors are not guessed.",
            "Original source files are not modified.",
            "References are stored separately from retrieval content.",
            "Original body text is retained when section headings are absent.",
            "Existing datasets and Qdrant collections are not modified.",
        ],
    }

    REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nSTRUCTURING V4 COMPLETE")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("\nCreated:", OUTPUT)
    print("Created:", REPORT)

if __name__ == "__main__":
    main()
