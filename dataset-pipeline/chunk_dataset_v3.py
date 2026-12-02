import json
import re
import hashlib
from pathlib import Path

BASE = Path(__file__).resolve().parent
INPUT = BASE / "output" / "structured_dataset_v5.json"
OUTPUT = BASE / "output" / "dataset_chunks_v4.json"
REPORT = BASE / "output" / "chunking_report_v4.json"

TARGET_WORDS = 180
MAX_WORDS = 220
OVERLAP_WORDS = 30
MIN_DOCUMENT_WORDS = 50

# Standalone backmatter headings that mark non-academic bibliography/link lists
BACKMATTER_HEADINGS = re.compile(
    r"(?im)^[ \t]*(?:references|bibliography|works cited|"
    r"literature cited|reference list|see also|external links|"
    r"further reading)[ \t]*:?[ \t]*$"
)

# Inline bibliography headings followed by numbered or bulleted citation entries
INLINE_BIBLIO = re.compile(
    r"(?i)(?<=[.!?])\s+(?:references|bibliography|works cited|"
    r"literature cited|reference list)\s*:?\s*"
    r"(?=(?:\d+[.)]|\[?\d+\]?|[•●▪]\s))"
)

# Standalone website footer boundaries
FOOTER_BOUNDARY = re.compile(
    r"(?im)^[ \t]*(?:corporate navigation|privacy policy|"
    r"terms and conditions|your privacy choices/manage cookies|"
    r"footer navigation|post navigation)[ \t]*$"
)

# Standalone boilerplate lines to remove without discarding preceding content
BOILERPLATE_PATTERNS = [
    re.compile(r"(?i)^download references$"),
    re.compile(r"(?i)^all rights reserved\.?$"),
    re.compile(r"(?i)^your privacy choices.*$"),
    re.compile(r"(?i)^accessibility statement$"),
    re.compile(r"(?i)^save my name, email, and website.*$"),
]

# Common abbreviations in academic literature that should not trigger sentence splits
ABBREV_PATTERN = re.compile(
    r"(?i)\b(?:Dr|Prof|Mr|Mrs|Ms|Sr|Jr|vs|Vol|Vols|Fig|Figs|pp|p|ed|eds|no|nos|al|c|ca|approx|dept|univ|inc|ltd|co|viz|etc)\.$"
)
INITIAL_PATTERN = re.compile(r"^[A-Z]\.$")


def clean_content(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 1. Truncate at genuine article backmatter headings
    matches = [m.start() for m in BACKMATTER_HEADINGS.finditer(text)]
    inline_m = INLINE_BIBLIO.search(text)
    if inline_m:
        matches.append(inline_m.start())
    if matches:
        text = text[:min(matches)]

    # 2. Truncate at standalone website footer boundaries
    footer_m = FOOTER_BOUNDARY.search(text)
    if footer_m:
        text = text[:footer_m.start()]

    # 3. Strip individual boilerplate lines
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if any(pat.match(stripped) for pat in BOILERPLATE_PATTERNS):
            continue
        lines.append(line)
    text = "\n".join(lines)

    # 4. Remove publisher footer banners and normalize whitespace
    text = re.sub(r"(?im)^.*www\.ijcrt\.org\s+©.*(?:\n|$)", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def split_sentences(text):
    paragraphs = re.split(r"\n\s*\n", text)
    sentences = []

    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        raw_splits = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“‘\"(])", paragraph)
        buffer = ""
        for part in raw_splits:
            part = part.strip()
            if not part:
                continue
            if buffer:
                last_token = buffer.split()[-1] if buffer.split() else ""
                if ABBREV_PATTERN.search(last_token) or INITIAL_PATTERN.match(last_token):
                    buffer = buffer + " " + part
                else:
                    sentences.append(buffer)
                    buffer = part
            else:
                buffer = part
        if buffer:
            sentences.append(buffer)

    return sentences


def compute_overlap(sentence_list, max_overlap_words=OVERLAP_WORDS):
    overlap = []
    overlap_count = 0
    for s in reversed(sentence_list):
        w = len(s.split())
        if overlap_count + w > max_overlap_words and overlap:
            break
        overlap.insert(0, s)
        overlap_count += w
        if overlap_count >= max_overlap_words:
            break
    return overlap, overlap_count


def make_chunks(text):
    sentences = split_sentences(text)
    chunks = []
    current = []
    current_words = 0

    for sentence in sentences:
        words = sentence.split()
        count = len(words)

        if count > MAX_WORDS:
            if current:
                chunks.append(" ".join(current))
                current = []
                current_words = 0

            for start in range(0, count, MAX_WORDS - OVERLAP_WORDS):
                piece = words[start:start + MAX_WORDS]
                if piece:
                    chunks.append(" ".join(piece))

            last_overlap = words[max(0, count - OVERLAP_WORDS):]
            current = [" ".join(last_overlap)] if last_overlap else []
            current_words = len(last_overlap)
            continue

        if current and (current_words + count > TARGET_WORDS):
            chunks.append(" ".join(current))
            overlap, overlap_words = compute_overlap(current)
            while overlap and (overlap_words + count > MAX_WORDS):
                dropped = overlap.pop(0)
                overlap_words -= len(dropped.split())
            current = list(overlap)
            current_words = overlap_words

        current.append(sentence)
        current_words += count

        if current_words >= MAX_WORDS:
            chunks.append(" ".join(current))
            overlap, overlap_words = compute_overlap(current)
            current = list(overlap)
            current_words = overlap_words

    if current:
        chunks.append(" ".join(current))

    return [chunk.strip() for chunk in chunks if chunk.strip()]


def main():
    if not INPUT.is_file():
        raise SystemExit(f"Input file not found: {INPUT}")

    with INPUT.open(encoding="utf-8") as file:
        documents = json.load(file)

    all_chunks = []
    skipped = []
    document_stats = []

    for document in documents:
        original = document.get("retrieval_content") or ""
        cleaned = clean_content(original)
        orig_word_count = len(original.split())
        cleaned_word_count = len(cleaned.split())

        if cleaned_word_count < MIN_DOCUMENT_WORDS:
            skipped.append({
                "document_id": document.get("id"),
                "original_words": orig_word_count,
                "cleaned_words": cleaned_word_count,
                "source_url": document.get("source_url"),
                "reason": "Below minimum document length (50 words)"
            })
            continue

        chunks = make_chunks(cleaned)

        for index, content in enumerate(chunks):
            chunk_hash = hashlib.sha256(
                f"{document['id']}|{index}|{content}".encode("utf-8")
            ).hexdigest()

            all_chunks.append({
                "chunk_id": chunk_hash,
                "document_id": document["id"],
                "chunk_index": index,
                "content": content,
                "word_count": len(content.split()),
                "title": document.get("title"),
                "category": document.get("category"),
                "categories": document.get("categories", [document.get("category")]),
                "source_url": document.get("source_url"),
                "source_file": document.get("source_file"),
                "source_type": document.get("source_type"),
                "authors": document.get("authors"),
                "publication": document.get("publication"),
                "metadata_status": document.get("metadata_status"),
                "review_status": document.get("review_status"),
            })

        document_stats.append({
            "document_id": document["id"],
            "original_words": orig_word_count,
            "cleaned_words": cleaned_word_count,
            "retention_ratio": round(cleaned_word_count / max(orig_word_count, 1), 4),
            "chunks": len(chunks)
        })

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    if OUTPUT.exists() or REPORT.exists():
        raise FileExistsError(
            "V4 output already exists. Refusing to overwrite."
        )

    with OUTPUT.open("w", encoding="utf-8") as file:
        json.dump(all_chunks, file, ensure_ascii=False, indent=2)

    sizes = [chunk["word_count"] for chunk in all_chunks]

    report = {
        "input_documents": len(documents),
        "processed_documents": len(document_stats),
        "skipped_documents": skipped,
        "total_chunks": len(all_chunks),
        "unique_chunk_ids": len({c["chunk_id"] for c in all_chunks}),
        "missing_source_urls": sum(not c["source_url"] for c in all_chunks),
        "minimum_chunk_words": min(sizes, default=0),
        "maximum_chunk_words": max(sizes, default=0),
        "average_chunk_words": round(sum(sizes) / len(sizes), 2) if sizes else 0,
        "oversized_chunks": sum(w > MAX_WORDS for w in sizes),
        "document_stats": document_stats
    }

    with REPORT.open("w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)

    print("CHUNKING V4 COMPLETE")
    print(f"Total Chunks: {len(all_chunks)}")
    print(f"Unique Chunk IDs: {len({c['chunk_id'] for c in all_chunks})}")
    print(f"Chunk Word Range: {min(sizes, default=0)} - {max(sizes, default=0)} (avg: {report['average_chunk_words']})")
    print(f"Oversized Chunks (> {MAX_WORDS} words): {report['oversized_chunks']}")
    print(f"Processed Documents: {len(document_stats)}, Skipped: {len(skipped)}")
    print(f"Output File: {OUTPUT}")
    print(f"Report File: {REPORT}")


if __name__ == "__main__":
    main()
