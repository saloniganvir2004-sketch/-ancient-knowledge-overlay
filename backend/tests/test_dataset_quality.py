import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = ROOT / "dataset-pipeline" / "output" / "dataset_chunks_v4.json"
VALIDATION_PATH = ROOT / "dataset-pipeline" / "output" / "validation_report_v4.json"


def test_dataset_chunks_exist_and_non_empty():
    assert DATASET_PATH.exists(), f"Dataset file missing: {DATASET_PATH}"
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    assert isinstance(chunks, list)
    assert len(chunks) > 0, "Chunk dataset should not be empty"


def test_unique_chunk_ids():
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    chunk_ids = [c["chunk_id"] for c in chunks]
    assert len(chunk_ids) == len(set(chunk_ids)), "Duplicate chunk IDs found!"


def test_no_empty_chunks():
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    for c in chunks:
        assert c.get("content") and c["content"].strip(), f"Empty chunk detected: {c.get('chunk_id')}"
        assert c.get("word_count", 0) > 0


def test_no_oversized_chunks():
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    for c in chunks:
        assert c["word_count"] <= 220, f"Chunk {c['chunk_id']} exceeds max words: {c['word_count']}"


def test_source_urls_preserved():
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    missing_urls = [c["chunk_id"] for c in chunks if not c.get("source_url")]
    assert len(missing_urls) == 0, f"Found chunks missing source URLs: {missing_urls}"


def test_categories_preserved():
    valid_categories = {"architecture", "astronomy", "ayurveda", "governance", "metallurgy", "vedic_math"}
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    for c in chunks:
        assert c.get("category") in valid_categories, f"Invalid category: {c.get('category')} in {c['chunk_id']}"


def test_unicode_and_sanskrit_preserved():
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    # Check that Sanskrit terms and Unicode characters exist across chunks
    all_text = " ".join(c["content"] for c in chunks)
    assert any(ord(char) > 127 for char in all_text), "No Unicode characters found in chunks!"


def test_validation_report_flags_review_required():
    assert VALIDATION_PATH.exists(), f"Validation report missing: {VALIDATION_PATH}"
    with open(VALIDATION_PATH, "r", encoding="utf-8") as f:
        rep = json.load(f)
    assert rep["review_required_documents"] >= 4
    doc_map = {d["document_id"]: d for d in rep["documents_audit"]}
    assert doc_map["ayurveda_source_007"]["review_status"] == "review_required"
    assert doc_map["metallurgy_source_001"]["review_status"] == "review_required"
