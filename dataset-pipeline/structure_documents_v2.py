import json
import re
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "dataset-pipeline" / "output"

INPUT = OUTPUT_DIR / "cleaned_dataset_v2.json"
OUTPUT = OUTPUT_DIR / "structured_dataset_v2.json"
REPORT = OUTPUT_DIR / "structure_report_v2.json"

GENERIC_TITLE = re.compile(
    r"^(source\s*\d+|untitled|unknown|document\s*\d*)$",
    re.I,
)

SECTION_ALIASES = {
    "abstract": "abstract",
    "summary": "abstract",
    "keywords": "keywords",
    "key words": "keywords",
    "keyword": "keywords",
    "introduction": "introduction",
    "background": "introduction",
    "conclusion": "conclusion",
    "conclusions": "conclusion",
    "references": "references",
    "reference": "references",
    "bibliography": "references",
    "works cited": "references",
    "literature cited": "references",
}

HEADING_RE = re.compile(
    r"^\s*(?:(?:\d+(?:\.\d+)*|[IVXLCDM]+)[.)]?\s+)?"
    r"(abstract|summary|keywords?|key\s+words|introduction|"
    r"background|conclusions?|references?|bibliography|"
    r"works\s+cited|literature\s+cited)\s*[:.—-]?\s*$",
    re.I,
)

SOURCE_URL_RE = re.compile(
    r"^\s*SOURCE_URL:\s*(\S+)",
    re.I | re.M,
)

EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")

AUTHOR_CUES = re.compile(
    r"\b(corresponding author|author information|"
    r"authors?|affiliations?|department|university|"
    r"institute|faculty|school of|received|accepted|"
    r"published online|doi:|issn)\b",
    re.I,
)

PUBLICATION_CUES = re.compile(
    r"\b(journal|volume|vol\.|issue|pages|pp\.|issn|doi|"
    r"published|publication|copyright)\b",
    re.I,
)

FRONT_MATTER_CUES = re.compile(
    r"\b(corresponding author|author information|"
    r"affiliations?|department of|university|institute|"
    r"received|accepted|published online|issn|doi:|"
    r"copyright|all rights reserved)\b",
    re.I,
)

def read_source(item):
    source_file = item.get("source_file")
    if not source_file:
        return None

    path = ROOT / "dataset-pipeline" / "raw_sources" / source_file
    if not path.is_file():
        return None

    return path.read_text(encoding="utf-8", errors="replace")


def extract_url(text, fallback=None):
    match = SOURCE_URL_RE.search(text)
    return match.group(1).strip() if match else fallback


def normalize_heading(line):
    stripped = line.strip()
    match = HEADING_RE.match(stripped)
    if match:
        key = re.sub(r"\s+", " ", match.group(1).casefold())
        return SECTION_ALIASES.get(key)
    return None


def split_sections(text):
    sections = {
        "abstract": [],
        "keywords": [],
        "introduction": [],
        "main_content": [],
        "conclusion": [],
        "references": [],
    }

    current = "front_matter"
    found = Counter()
    front_matter = []

    for raw_line in text.splitlines():
        line = raw_line.strip()

        if not line:
            if current in sections:
                sections[current].append("")
            continue

        if line.startswith("SOURCE_URL:"):
            continue

        heading = normalize_heading(line)
        if heading:
            current = heading
            found[heading] += 1
            continue

        if current == "front_matter":
            front_matter.append(line)
        elif current in sections:
            sections[current].append(line)

    def block(name):
        return "\n".join(sections[name]).strip() or None

    return {
        name: block(name)
        for name in sections
    }, dict(found), front_matter


def extract_title(item, front_matter):
    existing = str(item.get("title") or "").strip()

    if existing and not GENERIC_TITLE.fullmatch(existing):
        return existing, "original_title_preserved"

    candidates = []

    for line in front_matter:
        line = re.sub(r"\s+", " ", line).strip()
        if not line or len(line) < 12 or len(line) > 240:
            continue
        if line.startswith(("SOURCE_URL:", "http://", "https://")):
            continue
        if EMAIL_RE.search(line) or AUTHOR_CUES.search(line):
            continue
        if PUBLICATION_CUES.search(line):
            continue
        if re.search(r"\b(abstract|keywords|introduction)\b", line, re.I):
            continue
        if len(line.split()) < 3:
            continue
        candidates.append(line)

    if candidates:
        # Candidate is inferred, not claimed as verified.
        return candidates[0], "inferred_review_required"

    return None, "manual_review_required"


def extract_authors(front_matter):
    candidates = []

    for line in front_matter:
        if EMAIL_RE.search(line):
            continue
        if re.search(
            r"\b(corresponding author|department|university|"
            r"institute|faculty|school of|address)\b",
            line,
            re.I,
        ):
            continue

        if re.search(r"\b(Dr\.?|Prof\.?|Professor)\s+[A-Z]", line):
            candidates.append(line)
        elif re.search(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3}\b", line):
            if len(line) < 180 and not PUBLICATION_CUES.search(line):
                candidates.append(line)

    if not candidates:
        return []

    text = " ".join(candidates)
    text = re.sub(r"\s+", " ", text)

    parts = re.split(r"\s*,\s*|\s+\band\b\s+", text)
    authors = []

    for part in parts:
        part = part.strip(" ;.")
        if part and len(part.split()) <= 7 and part not in authors:
            authors.append(part)

    return authors[:20]


def extract_publication(front_matter):
    joined = " ".join(front_matter)
    publication = {}

    year = re.search(r"\b(19\d{2}|20\d{2})\b", joined)
    if year:
        publication["year"] = int(year.group(1))

    volume = re.search(
        r"\bvol(?:ume)?\.?\s*(\d+)",
        joined,
        re.I,
    )
    if volume:
        publication["volume"] = volume.group(1)

    issue = re.search(
        r"\bissue\s*(?:no\.?)?\s*(\d+)",
        joined,
        re.I,
    )
    if issue:
        publication["issue"] = issue.group(1)

    pages = re.search(
        r"\b(?:pages?|pp?\.?)\s*(\d+\s*[-–]\s*\d+)",
        joined,
        re.I,
    )
    if pages:
        publication["pages"] = pages.group(1)

    doi = re.search(
        r"\b10\.\d{4,9}/[-._;()/A-Z0-9]+",
        joined,
        re.I,
    )
    if doi:
        publication["doi"] = doi.group(0).rstrip(".,;")

    return publication


def clean_retrieval_content(sections):
    parts = []

    for name in (
        "abstract",
        "introduction",
        "main_content",
        "conclusion",
    ):
        value = sections.get(name)
        if not value:
            continue

        kept = []
        for line in value.splitlines():
            line = line.strip()
            if not line:
                continue
            if FRONT_MATTER_CUES.search(line):
                continue
            if EMAIL_RE.search(line):
                continue
            kept.append(line)

        if kept:
            parts.append("\n".join(kept))

    return "\n\n".join(parts).strip()


def structure_document(item):
    original = read_source(item)
    source_status = "original_source_loaded"

    if original is None:
        original = item.get("content", "")
        source_status = "cleaned_content_fallback"

    sections, found, front_matter = split_sections(original)

    title, title_status = extract_title(item, front_matter)
    authors = extract_authors(front_matter)
    publication = extract_publication(front_matter)

    source_url = extract_url(original, item.get("source_url"))
    retrieval_content = clean_retrieval_content(sections)

    reasons = []

    if not title or title_status == "inferred_review_required":
        reasons.append("title_requires_verification")
    if not authors:
        reasons.append("authors_not_detected")
    if not publication:
        reasons.append("publication_metadata_not_detected")
    if not sections["main_content"] and not sections["introduction"]:
        reasons.append("main_content_missing")
    if source_status != "original_source_loaded":
        reasons.append("original_source_file_not_found")

    return {
        "id": item["id"],
        "title": title,
        "original_title": item.get("title"),
        "title_status": title_status,
        "category": item.get("category"),
        "categories": item.get("categories", [item.get("category")]),
        "source_file": item.get("source_file"),
        "source_url": source_url,
        "authors": authors,
        "publication": publication,
        "abstract": sections["abstract"],
        "keywords": sections["keywords"],
        "introduction": sections["introduction"],
        "main_content": sections["main_content"],
        "conclusion": sections["conclusion"],
        "references": sections["references"],
        "retrieval_content": retrieval_content,
        "original_source_status": source_status,
        "section_detection": {
            "detected_headings": found,
            "abstract_found": bool(sections["abstract"]),
            "keywords_found": bool(sections["keywords"]),
            "introduction_found": bool(sections["introduction"]),
            "conclusion_found": bool(sections["conclusion"]),
            "references_found": bool(sections["references"]),
        },
        "review_status": "review_required" if reasons else "structured",
        "review_reasons": reasons,
    }


def main():
    if not INPUT.is_file():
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

    report = {
        "input_file": str(INPUT),
        "output_file": str(OUTPUT),
        "documents_processed": len(structured),
        "unique_ids": len(set(ids)),
        "titles_present": sum(bool(x["title"]) for x in structured),
        "inferred_titles": sum(
            x["title_status"] == "inferred_review_required"
            for x in structured
        ),
        "original_titles_preserved": sum(
            x["title_status"] == "original_title_preserved"
            for x in structured
        ),
        "authors_detected": sum(bool(x["authors"]) for x in structured),
        "publication_metadata_detected": sum(
            bool(x["publication"]) for x in structured
        ),
        "abstracts_found": sum(bool(x["abstract"]) for x in structured),
        "keywords_found": sum(bool(x["keywords"]) for x in structured),
        "conclusions_found": sum(bool(x["conclusion"]) for x in structured),
        "references_found": sum(bool(x["references"]) for x in structured),
        "review_required": sum(
            x["review_status"] == "review_required" for x in structured
        ),
        "review_items": [
            {
                "id": x["id"],
                "title": x["title"],
                "title_status": x["title_status"],
                "reasons": x["review_reasons"],
            }
            for x in structured
            if x["review_status"] == "review_required"
        ],
        "notes": [
            "Original source files were not modified.",
            "This is heuristic extraction; inferred metadata requires verification.",
            "References are excluded from retrieval content.",
            "Front matter is excluded from retrieval content.",
            "Existing datasets and Qdrant collections were not modified.",
        ],
    }

    REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nSTRUCTURING V2 COMPLETE")
    for key in (
        "documents_processed",
        "unique_ids",
        "titles_present",
        "inferred_titles",
        "original_titles_preserved",
        "authors_detected",
        "publication_metadata_detected",
        "abstracts_found",
        "keywords_found",
        "conclusions_found",
        "references_found",
        "review_required",
    ):
        print(f"{key}: {report[key]}")

    print("\nCreated:", OUTPUT)
    print("Created:", REPORT)


if __name__ == "__main__":
    main()
