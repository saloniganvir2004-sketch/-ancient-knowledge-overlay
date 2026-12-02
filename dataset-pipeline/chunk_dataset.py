import json
import re
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "dataset-pipeline" / "output"

INPUT_PATH = OUTPUT_DIR / "cleaned_dataset.json"
REPORT_PATH = OUTPUT_DIR / "cleaning_report.json"
OUTPUT_PATH = OUTPUT_DIR / "dataset_chunks_v2.json"

TARGET_WORDS = 180
MAX_WORDS = 220
OVERLAP_WORDS = 30


def word_count(text):
    return len(text.split())


def normalize_text(text):
    text = re.sub(r"SOURCE_URL:\s*https?://\S+", "", text)
    return text.strip()


def split_long_sentence(sentence):
    words = sentence.split()
    return [
        " ".join(words[i:i + TARGET_WORDS])
        for i in range(0, len(words), TARGET_WORDS)
    ]


def build_units(text):
    paragraphs = re.split(r"\n\s*\n", text)
    units = []

    for paragraph in paragraphs:
        paragraph = re.sub(r"\s+", " ", paragraph).strip()

        if not paragraph:
            continue

        sentences = re.split(r"(?<=[.!?])\s+", paragraph)

        for sentence in sentences:
            sentence = sentence.strip()

            if not sentence:
                continue

            if word_count(sentence) > TARGET_WORDS:
                units.extend(split_long_sentence(sentence))
            else:
                units.append(sentence)

    return units


def create_chunks(text):
    units = build_units(text)
    chunks = []
    current = []

    for unit in units:
        candidate = " ".join(current + [unit])

        if current and word_count(candidate) > TARGET_WORDS:
            completed = " ".join(current).strip()
            chunks.append(completed)

            overlap_words = completed.split()[-OVERLAP_WORDS:]
            current = [" ".join(overlap_words)]

        current.append(unit)

        if word_count(" ".join(current)) > MAX_WORDS:
            raise ValueError(
                f"Chunk exceeded maximum size: "
                f"{word_count(' '.join(current))} words"
            )

    if current:
        final_chunk = " ".join(current).strip()

        if final_chunk:
            chunks.append(final_chunk)

    return chunks


def main():
    if OUTPUT_PATH.exists():
        raise FileExistsError(
            f"{OUTPUT_PATH} already exists. "
            "Preserving it; choose another output filename."
        )

    dataset = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))

    if not isinstance(dataset, list) or not dataset:
        raise ValueError("Cleaned dataset is empty or invalid.")

    if not isinstance(report, list):
        raise ValueError("Cleaning report is invalid.")

    review_ids = {
        item.get("id")
        for item in report
        if item.get("status") == "review_required"
    }

    review_ids.discard(None)

    chunked_dataset = []
    processed_documents = 0
    skipped_documents = 0

    for entry in dataset:
        document_id = entry.get("id")

        if not document_id:
            raise ValueError("Document without an ID found.")

        if document_id in review_ids:
            skipped_documents += 1
            continue

        content = normalize_text(entry.get("content", ""))

        if not content:
            skipped_documents += 1
            continue

        chunks = create_chunks(content)

        for index, chunk in enumerate(chunks):
            chunk_id = hashlib.sha256(
                f"{document_id}_{index}".encode("utf-8")
            ).hexdigest()[:32]

            chunked_dataset.append({
                "chunk_id": chunk_id,
                "document_id": document_id,
                "title": entry.get("title", ""),
                "category": entry.get("category", ""),
                "source_file": entry.get("source_file", ""),
                "source_url": entry.get("source_url", ""),
                "chunk_index": index,
                "word_count": word_count(chunk),
                "content": chunk,
            })

        processed_documents += 1

    chunk_ids = [item["chunk_id"] for item in chunked_dataset]

    if not chunked_dataset:
        raise ValueError("No chunks generated.")

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("Duplicate chunk IDs detected.")

    oversized = [
        item for item in chunked_dataset
        if item["word_count"] > MAX_WORDS
    ]

    if oversized:
        raise ValueError("Oversized chunks detected. Output not saved.")

    OUTPUT_PATH.write_text(
        json.dumps(chunked_dataset, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\nCHUNKING COMPLETE")
    print("Original documents:", len(dataset))
    print("Processed documents:", processed_documents)
    print("Skipped documents:", skipped_documents)
    print("Generated chunks:", len(chunked_dataset))
    print("Unique chunk IDs:", len(set(chunk_ids)))
    print(
        "Smallest chunk:",
        min(item["word_count"] for item in chunked_dataset),
        "words"
    )
    print(
        "Largest chunk:",
        max(item["word_count"] for item in chunked_dataset),
        "words"
    )
    print("Output:", OUTPUT_PATH)


if __name__ == "__main__":
    main()
