import json
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "dataset-pipeline" / "output"

INPUT = OUTPUT_DIR / "structured_dataset_v5.json"
OUTPUT = OUTPUT_DIR / "dataset_chunks_v3.json"
REPORT = OUTPUT_DIR / "chunking_report_v3.json"

TARGET_WORDS = 180
MAX_WORDS = 220
OVERLAP_WORDS = 30
MIN_DOCUMENT_WORDS = 50

def count_words(text):
    return len(text.split())

def split_sentences(text):
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    return re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"'(])", text)

def split_long_sentence(sentence, max_words):
    words = sentence.split()
    return [
        " ".join(words[i:i + max_words])
        for i in range(0, len(words), max_words)
    ]

def split_into_chunks(text):
    sentences = split_sentences(text)
    chunks = []
    current = []

    for sentence in sentences:
        sentence_words = count_words(sentence)

        if sentence_words > MAX_WORDS:
            if current:
                chunks.append(" ".join(current))
                current = []

            chunks.extend(split_long_sentence(sentence, MAX_WORDS))
            continue

        current_words = count_words(" ".join(current))

        if current and current_words + sentence_words > TARGET_WORDS:
            chunks.append(" ".join(current))

            previous_words = " ".join(current).split()
            overlap = previous_words[-OVERLAP_WORDS:]
            current = [" ".join(overlap), sentence]
        else:
            current.append(sentence)

    if current:
        chunks.append(" ".join(current))

    return [chunk.strip() for chunk in chunks if chunk.strip()]

def make_chunk_id(document_id, index, content):
    raw = f"{document_id}|{index}|{content}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def create_chunks(document):
    content = document.get("retrieval_content", "").strip()
    word_count = count_words(content)

    if word_count < MIN_DOCUMENT_WORDS:
        return [], {
            "status": "excluded",
            "reason": "document_below_minimum_word_count",
            "word_count": word_count,
        }

    pieces = split_into_chunks(content)
    chunks = []

    for index, piece in enumerate(pieces):
        chunks.append({
            "chunk_id": make_chunk_id(document["id"], index, piece),
            "document_id": document["id"],
            "chunk_index": index,
            "title": document.get("title"),
            "category": document.get("category"),
            "categories": document.get("categories", []),
            "source_url": document.get("source_url"),
            "source_file": document.get("source_file"),
            "source_type": document.get("source_type"),
            "authors": document.get("authors"),
            "publication": document.get("publication"),
            "metadata_status": document.get("metadata_status"),
            "content": piece,
            "word_count": count_words(piece),
        })

    return chunks, {
        "status": "chunked",
        "word_count": word_count,
        "chunk_count": len(chunks),
    }

def main():
    if not INPUT.is_file():
        raise SystemExit(f"Input file not found: {INPUT}")

    documents = json.loads(INPUT.read_text(encoding="utf-8"))

    all_chunks = []
    document_results = {}

    for document in documents:
        chunks, result = create_chunks(document)
        all_chunks.extend(chunks)
        document_results[document["id"]] = result

    chunk_ids = [chunk["chunk_id"] for chunk in all_chunks]

    if len(chunk_ids) != len(set(chunk_ids)):
        raise SystemExit("Duplicate chunk IDs detected. Output not written.")

    oversized = [
        chunk["chunk_id"]
        for chunk in all_chunks
        if chunk["word_count"] > MAX_WORDS
    ]

    missing_urls = [
        chunk["chunk_id"]
        for chunk in all_chunks
        if not chunk["source_url"]
    ]

    if oversized or missing_urls:
        raise SystemExit(
            f"Validation failed: oversized={len(oversized)}, "
            f"missing_urls={len(missing_urls)}. Output not written."
        )

    OUTPUT.write_text(
        json.dumps(all_chunks, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    report = {
        "input_documents": len(documents),
        "documents_chunked": sum(
            result["status"] == "chunked"
            for result in document_results.values()
        ),
        "documents_excluded": sum(
            result["status"] == "excluded"
            for result in document_results.values()
        ),
        "total_chunks": len(all_chunks),
        "unique_chunk_ids": len(set(chunk_ids)),
        "minimum_chunk_words": min(
            (chunk["word_count"] for chunk in all_chunks),
            default=0,
        ),
        "maximum_chunk_words": max(
            (chunk["word_count"] for chunk in all_chunks),
            default=0,
        ),
        "average_chunk_words": round(
            sum(chunk["word_count"] for chunk in all_chunks) / len(all_chunks),
            2,
        ) if all_chunks else 0,
        "oversized_chunks": len(oversized),
        "missing_source_urls": len(missing_urls),
        "document_results": document_results,
        "output_file": str(OUTPUT),
        "notes": [
            "Chunks are generated from structured_dataset_v5 retrieval_content.",
            "Documents below 50 words are excluded from indexing.",
            "Source metadata is preserved in each chunk.",
            "Existing chunk datasets and Qdrant collections are untouched.",
        ],
    }

    REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nCHUNKING V2 COMPLETE")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("\nCreated:", OUTPUT)
    print("Created:", REPORT)

if __name__ == "__main__":
    main()
