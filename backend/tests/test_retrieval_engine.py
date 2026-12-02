import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.retriever import retrieve_knowledge
from backend.chat_handler import search_knowledge, answer_grounded_question


def test_retrieval_returns_relevant_results():
    results = retrieve_knowledge("Aryabhata astronomy Surya Siddhanta", limit=5)
    assert len(results) > 0
    assert any("aryabhata" in r["content"].lower() or "astronomy" in r["content"].lower() for r in results)


def test_retrieval_enforces_document_diversity():
    results = retrieve_knowledge("Aryabhata", limit=4)
    doc_ids = [r["document_id"] for r in results]
    # If 4 distinct documents match Aryabhata, all 4 should be unique
    assert len(doc_ids) == len(set(doc_ids)), f"Duplicate documents returned: {doc_ids}"


def test_category_filtering():
    results = retrieve_knowledge("Delhi Iron Pillar", category="metallurgy", limit=3)
    assert len(results) > 0
    for r in results:
        assert r["category"] == "metallurgy"


def test_invalid_category_handled_safely():
    # Should not crash, returns empty list
    results = retrieve_knowledge("Aryabhata", category="quantum_computing", limit=5)
    assert results == []


def test_empty_query_returns_empty():
    assert retrieve_knowledge("", limit=5) == []
    assert retrieve_knowledge("   ", limit=5) == []


def test_sanskrit_and_unicode_query():
    # Test transliterated / Sanskrit terms
    results = retrieve_knowledge("Āryabhaṭīya Siddhānta", limit=3)
    assert len(results) > 0


def test_grounded_question_answering():
    evidence = search_knowledge("What are the classical texts of Ayurveda?", limit=5, category="ayurveda")
    res = answer_grounded_question(evidence, "What are the classical texts of Ayurveda?")
    assert res["grounded"] is True
    assert res["confidence"] > 0.40
    assert len(res["sources"]) > 0
    assert len(res["answer"]) > 20


def test_insufficient_evidence_handling():
    # Irrelevant or out-of-scope query
    query = "What is the capital of Mars in the year 3000?"
    evidence = search_knowledge(query, limit=5)
    res = answer_grounded_question(evidence, query)
    assert res["grounded"] is False
    assert "not provide sufficient evidence" in res["answer"].lower()
    assert res["sources"] == []
