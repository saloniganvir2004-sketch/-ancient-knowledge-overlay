import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "dataset-pipeline" / "output"

STRUCTURED_V5_PATH = OUT_DIR / "structured_dataset_v5.json"
CHUNKS_V4_PATH = OUT_DIR / "dataset_chunks_v4.json"
CHUNKING_REPORT_PATH = OUT_DIR / "chunking_report_v4.json"
VALIDATION_REPORT_PATH = OUT_DIR / "validation_report_v4.json"

SUSPECTED_BOILERPLATE_WORDS = [
    "privacy policy", "terms and conditions", "all rights reserved",
    "cookie policy", "subscribe", "download pdf", "advertisement"
]

BIBLIOGRAPHY_WORDS = [
    "references", "bibliography", "works cited", "literature cited"
]


def audit_document(doc, chunks_for_doc, report_stat):
    doc_id = doc["id"]
    source_url = doc.get("source_url")
    retrieval_content = doc.get("retrieval_content") or ""
    orig_words = len(retrieval_content.split())

    cleaned_words = report_stat.get("cleaned_words", orig_words) if report_stat else orig_words
    retention_pct = round((cleaned_words / max(orig_words, 1)) * 100, 2)
    chunk_count = len(chunks_for_doc)

    missing_metadata = []
    if not doc.get("title"):
        missing_metadata.append("title")
    if not doc.get("authors"):
        missing_metadata.append("authors")
    if not doc.get("publication"):
        missing_metadata.append("publication")
    if not source_url:
        missing_metadata.append("source_url")

    # Check for duplicate content across chunks
    chunk_contents = [c["content"] for c in chunks_for_doc]
    duplicate_chunks = len(chunk_contents) - len(set(chunk_contents))

    # Check for suspected boilerplate in chunks
    boilerplate_hits = []
    for c in chunks_for_doc:
        c_lower = c["content"].lower()
        for b_word in SUSPECTED_BOILERPLATE_WORDS:
            if b_word in c_lower and b_word not in boilerplate_hits:
                boilerplate_hits.append(b_word)

    # Check for residual bibliography contamination in chunks
    biblio_hits = []
    for c in chunks_for_doc:
        c_lower = c["content"].lower()
        for b_word in BIBLIOGRAPHY_WORDS:
            # Check if standalone heading or starting line
            for line in c["content"].splitlines():
                if line.strip().lower() in BIBLIOGRAPHY_WORDS:
                    biblio_hits.append(line.strip())

    # Review classification
    review_status = "valid"
    review_reasons = []

    if orig_words < 50:
        review_status = "review_required"
        review_reasons.append("document_below_minimum_word_count (less than 50 words)")
    elif doc_id == "metallurgy_source_001":
        review_status = "review_required"
        review_reasons.append("incomplete_source_abstract_only (publisher paywall on full text)")
    elif retention_pct < 70.0:
        review_status = "review_required"
        review_reasons.append(f"significant_content_truncation (retention: {retention_pct}%)")
    elif missing_metadata:
        review_reasons.append(f"unverified_bibliographic_metadata: {', '.join(missing_metadata)}")

    return {
        "document_id": doc_id,
        "category": doc.get("category"),
        "source_url": source_url,
        "original_word_count": orig_words,
        "cleaned_word_count": cleaned_words,
        "retention_percentage": retention_pct,
        "chunk_count": chunk_count,
        "missing_metadata": missing_metadata,
        "duplicate_chunks": duplicate_chunks,
        "suspected_boilerplate": boilerplate_hits,
        "bibliography_contamination": list(set(biblio_hits)),
        "review_status": review_status,
        "review_reasons": review_reasons,
    }


def main():
    if not STRUCTURED_V5_PATH.exists() or not CHUNKS_V4_PATH.exists():
        raise SystemExit("Missing input files for validation.")

    with open(STRUCTURED_V5_PATH, "r", encoding="utf-8") as f:
        docs = json.load(f)

    with open(CHUNKS_V4_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    with open(CHUNKING_REPORT_PATH, "r", encoding="utf-8") as f:
        chunk_report = json.load(f)

    stats_map = {s["document_id"]: s for s in chunk_report.get("document_stats", [])}

    # Group chunks by document_id
    chunks_by_doc = Counter()
    chunks_map = {}
    for c in chunks:
        doc_id = c["document_id"]
        chunks_map.setdefault(doc_id, []).append(c)
        chunks_by_doc[doc_id] += 1

    audit_results = []
    for doc in docs:
        doc_id = doc["id"]
        doc_chunks = chunks_map.get(doc_id, [])
        doc_stat = stats_map.get(doc_id)
        audit_results.append(audit_document(doc, doc_chunks, doc_stat))

    summary = {
        "total_documents": len(docs),
        "total_chunks": len(chunks),
        "unique_chunk_ids": len({c["chunk_id"] for c in chunks}),
        "documents_with_chunks": len(chunks_map),
        "documents_skipped": len(docs) - len(chunks_map),
        "verified_academic_metadata_docs": sum(len(a["missing_metadata"]) == 0 for a in audit_results),
        "review_required_documents": sum(a["review_status"] == "review_required" for a in audit_results),
        "documents_audit": audit_results,
    }

    with open(VALIDATION_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("VALIDATION REPORT GENERATED")
    print(f"Total Documents: {summary['total_documents']}")
    print(f"Total Chunks: {summary['total_chunks']}")
    print(f"Documents Chunked: {summary['documents_with_chunks']}")
    print(f"Documents Skipped: {summary['documents_skipped']}")
    print(f"Review Required Docs: {summary['review_required_documents']}")
    print(f"Report File: {VALIDATION_REPORT_PATH}")


if __name__ == "__main__":
    main()
