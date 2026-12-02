# Testing and Evaluation Guide

## Automated Test Suite

The test suite covers dataset integrity, semantic retrieval, grounding logic, FastAPI endpoints, and extension syntax.

To execute all automated tests:

```bash
python backend/tests/run_all_tests.py
```

### Test Suite Structure

| Test File | Component Covered | Test Cases |
| :--- | :--- | :--- |
| `backend/tests/test_dataset_quality.py` | Dataset Pipeline | Verification of 640 chunks, unique IDs, absence of oversized chunks (> 220 words), source URL retention, Unicode/Sanskrit preservation, review-required flags |
| `backend/tests/test_retrieval_engine.py`| Retriever & Grounding | Semantic accuracy, document diversity enforcement (no duplicate docs in top results), category filtering, invalid category handling, insufficient evidence rejection |
| `backend/tests/test_api_endpoints.py`   | FastAPI Service | GET `/`, GET `/health`, GET `/categories`, POST `/query`, POST `/chat`, validation of empty/whitespace inputs (422), invalid categories |
| `backend/tests/test_extension_bundle.py`| Chrome Extension | Manifest V3 compliance, required files presence, JavaScript syntax validation via Node.js, HTML popup element verification |

---

## End-to-End Evaluation Benchmark

To execute the 35-query end-to-end evaluation:

```bash
python backend/tests/run_e2e_evaluation.py
```

This benchmark evaluates 5 queries per category across all 6 domains (30 in-domain queries) plus 5 out-of-scope queries.

### Verified Results

```
===========================================================================
ANCIENT INDIAN KNOWLEDGE OVERLAY — END-TO-END BENCHMARK & EVALUATION
===========================================================================
Total Queries Tested: 35
In-Domain Grounded Accuracy: 100.0% (30/30)
Out-of-Domain Rejection Accuracy: 100.0% (5/5)
Average Response Latency: 155.75 ms
P95 Response Latency: 251.74 ms
Duplicate Document Retrieval Rate: 0.0%
Failed Backend Requests: 0
Report Saved: backend/tests/e2e_evaluation_report.json
```

### In-Domain Performance by Category

| Category | Queries Tested | Grounded Accuracy | Average Latency |
| :--- | :--- | :--- | :--- |
| **Architecture** | 5 | 100.0% | 158.96 ms |
| **Astronomy** | 5 | 100.0% | 159.29 ms |
| **Ayurveda** | 5 | 100.0% | 147.54 ms |
| **Governance** | 5 | 100.0% | 139.70 ms |
| **Metallurgy** | 5 | 100.0% | 139.19 ms |
| **Vedic Mathematics** | 5 | 100.0% | 217.87 ms |
| **Out-of-Scope (Rejected)** | 5 | 100.0% | 127.23 ms |
