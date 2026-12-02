import json
import re
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "dataset-pipeline" / "output"

INPUT = OUTPUT_DIR / "cleaned_dataset_v2.json"
OUTPUT = OUTPUT_DIR / "structured_dataset_v3.json"
REPORT = OUTPUT_DIR / "structure_report_v3.json"

ACADEMIC_DOMAINS = (
    "ias.ac.in",
    "jetir.org",
    "ijsr.net",
    "mathsjournal.com",
    "springer.com",
    "link.springer.com",
    "os.pennds.org",
    "ijcrt.org",
    "ijrpr.com",
    "ijrar.org",
    "ijtsrd.com",
    "researchgate.net",
)

SECTION_PATTERNS = {
    "abstract": r"^(?:abstract|summary)\s*[:.—-]?\s*$",
    "keywords": r"^(?:keywords?|key\s+words)\s*[:.—-]?\s*",
    "introduction": r"^(?:(?:\d+(?:\.\d+)*)|[IVX]+)[.)]?\s*introduction\s*$|^introduction\s*$",
    "conclusion": r"^(?:(?:\d+(?:\.\d+)*)|[IVX]+)[.)]?\s*conclusions?\s*$|^conclusions?\s*$",
    "references": r"^(?:references|bibliography|works cited|literature cited)\s*$",
}

EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/A-Z0-9]+\b", re.I)
YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")

def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def resolve_source(item):
    source_file = item.get("source_file")
    if not source_file:
        return None
    path = ROOT / "dataset-pipeline" / "raw_sources" / source_file
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None

def get_url(text, fallback=None):
    match = re.search(r"^\s*SOURCE_URL:\s*(\S+)", text, re.I | re.M)
    return match.group(1) if match else fallback

def classify_source(url, text):
    url = (url or "").lower()

    if "wikipedia.org/wiki/" in url:
        return "wikipedia"

    if any(domain in url for domain in ACADEMIC_DOMAINS):
        return "academic_paper"

    if url.endswith(".pdf") or ".pdf?" in url:
        return "academic_paper"

    if "journal" in text[:2500].lower() and "abstract" in text[:5000].lower():
        return "academic_paper"

    return "web_article"

def clean_lines(text):
    lines = []
    for raw in text.splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        if not line or line.startswith("SOURCE_URL:"):
            continue
        lines.append(line)
    return lines

def is_heading(line, section):
    pattern = SECTION_PATTERNS[section]
    return bool(re.match(pattern, line, re.I))

def extract_sections(lines, source_type):
    result = {
        "abstract": None,
        "keywords": None,
        "introduction": None,
        "main_content": None,
        "conclusion": None,
        "references": None,
    }
    detected = Counter()
    current = "front_matter"
    buffers = {key: [] for key in result}

    for line in lines:
        matched = None
        for section in SECTION_PATTERNS:
            if is_heading(line, section):
                matched = section
                break

        if matched:
            current = matched
            detected[matched] += 1

            if matched == "keywords":
                inline = re.sub(
                    SECTION_PATTERNS["keywords"], "", line, flags=re.I
                ).strip()
                if inline:
                    buffers["keywords"].append(inline)
            continue

        if current == "front_matter":
            continue

        if current in buffers:
            buffers[current].append(line)

    for key, values in buffers.items():
        value = "\n".join(values).strip()
        result[key] = value or None

    # If no explicit introduction heading exists, preserve article body
    # for web pages and Wikipedia, but do not mistake PDF front matter
    # for article content.
    if not result["introduction"] and source_type in {"web_article", "wikipedia"}:
        start = 0
        for i, line in enumerate(lines):
            if line.lower() in {"skip to main content", "contents"}:
                start = i + 1
        candidates = [
            line for line in lines[start:]
            if not re.match(r"^(born|died|academic background|references)$", line, re.I)
        ]
        if candidates:
            result["main_content"] = "\n".join(candidates).strip()

    return result, dict(detected)

def extract_wikipedia(lines):
    title = None
    for line in lines[:12]:
        if (
            len(line) >= 3
            and len(line) <= 150
            and not line.startswith("|")
            and not line.startswith(("http", "SOURCE_URL"))
            and not line.lower().startswith(("skip to", "from wikipedia"))
            and not re.match(r"^[|= -]+$", line)
        ):
            title = line.strip(" |")
            break
    return title

def extract_academic_title(lines):
    # Use only clear title candidates near the beginning.
    # Reject journal headers, page numbers, author details and labels.
    for i, line in enumerate(lines[:35]):
        candidate = line.strip(" ~|")
        if len(candidate) < 12 or len(candidate) > 220:
            continue
        if EMAIL_RE.search(candidate):
            continue
        if re.search(
            r"\b(journal|volume|issue|issn|copyright|abstract|"
            r"keywords?|department|university|institute|"
            r"assistant professor|corresponding author|"
            r"received|accepted|published)\b",
            candidate,
            re.I,
        ):
            continue
        if re.match(r"^(?:p|page)\s*\d+$", candidate, re.I):
            continue
        if re.match(r"^\d{1,4}$", candidate):
            continue
        if candidate.count(",") >= 3:
            continue

        # Avoid selecting author names or affiliation-like lines.
        if re.search(r"\b(Dr\.|Prof\.|Professor|Department of)\b", candidate, re.I):
            continue

        # Prefer a title immediately followed by an author or abstract cue.
        following = " ".join(lines[i + 1:i + 5])
        if re.search(
            r"\b(Dr\.|Prof\.|Abstract|Keywords?|Assistant Professor|"
            r"Department of|University|Corresponding Author)\b",
            following,
            re.I,
        ):
            return candidate, "candidate_requires_verification"

    return None, "not_detected"

def extract_web_title(lines):
    for line in lines[:8]:
        candidate = line.strip(" |")
        if (
            len(candidate) >= 8
            and len(candidate) <= 180
            and not candidate.startswith(("http", "SOURCE_URL"))
            and not re.search(
                r"\b(skip to main content|advertisement|log in|menu|"
                r"search|home|cart|saved research)\b",
                candidate,
                re.I,
            )
        ):
            return candidate, "candidate_requires_verification"
    return None, "not_detected"

def extract_authors(lines, source_type):
    if source_type != "academic_paper":
        return []

    authors = []
    for line in lines[:45]:
        if EMAIL_RE.search(line):
            continue
        if re.search(
            r"\b(department|university|institute|college|faculty|"
            r"corresponding author|assistant professor|"
            r"professor of|address|issn|journal)\b",
            line,
            re.I,
        ):
            continue

        if re.match(r"^(Dr\.?|Prof\.?|Professor)\s+[A-Z]", line):
            candidate = line.strip(" ,;.")
            if candidate not in authors:
                authors.append(candidate)

    return authors

def extract_publication(lines):
    text = " ".join(lines[:45])
    publication = {}

    year = YEAR_RE.search(text)
    if year:
        publication["year_candidate"] = int(year.group(1))

    doi = DOI_RE.search(text)
    if doi:
        publication["doi"] = doi.group(0).rstrip(".,;")

    volume = re.search(r"\bvol(?:ume)?\.?\s*(\d+)", text, re.I)
    if volume:
        publication["volume_candidate"] = volume.group(1)

    issue = re.search(r"\bissue\s*(?:no\.?)?\s*(\d+)", text, re.I)
    if issue:
        publication["issue_candidate"] = issue.group(1)

    return publication

def structure(item):
    raw = resolve_source(item)
    source_status = "original_source_loaded" if raw is not None else "source_missing"
    text = raw if raw is not None else item.get("content", "")
    lines = clean_lines(text)

    url = get_url(text, item.get("source_url"))
    source_type = classify_source(url, text)

    if source_type == "wikipedia":
        title = extract_wikipedia(lines)
        title_status = "candidate_requires_verification" if title else "not_detected"
    elif source_type == "academic_paper":
        title, title_status = extract_academic_title(lines)
    else:
        title, title_status = extract_web_title(lines)

    sections, detected = extract_sections(lines, source_type)

    authors = extract_authors(lines, source_type)
    publication = extract_publication(lines) if source_type == "academic_paper" else {}

    # Exclude front matter and references. Retrieval is assembled only
    # from explicit abstract and body sections.
    retrieval_parts = []
    for key in ("abstract", "introduction", "main_content", "conclusion"):
        value = sections.get(key)
        if value:
            retrieval_parts.append(value)

    retrieval_content = "\n\n".join(retrieval_parts).strip()

    reasons = []
    if not title:
        reasons.append("title_not_detected")
    elif title_status == "candidate_requires_verification":
        reasons.append("title_requires_manual_verification")
    if source_type == "academic_paper" and not authors:
        reasons.append("authors_not_detected")
    if not retrieval_content:
        reasons.append("retrieval_content_empty")
    if source_status == "source_missing":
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
        "review_status": "review_required" if reasons else "structured",
        "review_reasons": reasons,
    }

def main():
    if not INPUT.exists():
        raise SystemExit(f"Missing input: {INPUT}")

    data = load_json(INPUT)
    records = [structure(item) for item in data]

    ids = [record["id"] for record in records]
    if len(ids) != len(set(ids)):
        raise SystemExit("Duplicate IDs detected. Output not written.")

    OUTPUT.write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    report = {
        "documents_processed": len(records),
        "unique_ids": len(set(ids)),
        "source_type_counts": dict(Counter(x["source_type"] for x in records)),
        "titles_detected": sum(bool(x["title"]) for x in records),
        "authors_detected": sum(bool(x["authors"]) for x in records),
        "abstracts_detected": sum(bool(x["abstract"]) for x in records),
        "keywords_detected": sum(bool(x["keywords"]) for x in records),
        "conclusions_detected": sum(bool(x["conclusion"]) for x in records),
        "references_detected": sum(bool(x["references"]) for x in records),
        "review_required": sum(x["review_status"] == "review_required" for x in records),
        "review_items": [
            {
                "id": x["id"],
                "source_type": x["source_type"],
                "title": x["title"],
                "title_status": x["title_status"],
                "reasons": x["review_reasons"],
            }
            for x in records if x["review_status"] == "review_required"
        ],
        "warning": "Heuristic metadata candidates require manual verification.",
    }

    REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nSTRUCTURING V3 COMPLETE")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("\nCreated:", OUTPUT)
    print("Created:", REPORT)

if __name__ == "__main__":
    main()
