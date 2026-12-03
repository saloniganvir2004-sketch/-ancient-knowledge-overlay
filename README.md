# Ancient Indian Knowledge Overlay

A local-first, privacy-preserving retrieval-augmented intelligence system and Chrome browser extension that delivers contextual knowledge about ancient Indian sciences, technologies, mathematics, medicine, architecture, astronomy, and governance.

---

## 1. Project Overview

The **Ancient Indian Knowledge Overlay** enables researchers, educators, and students to discover traceable, grounded historical and scientific insights while reading digital texts. When interacting with web articles or browsing topics, the system retrieves relevant evidence from an embedded vector knowledge base and synthesizes source-grounded explanations with complete bibliographic traceability.

The system executes entirely on local hardware without sending user data, browsing history, or queries to external cloud APIs.

---

## 2. Problem Statement

Information about ancient Indian scientific traditions, technologies, and intellectual history online is often fragmented across academic paywalls, obscured by unverified claims, or divorced from primary source citations. Furthermore, contemporary cloud AI solutions frequently hallucinate historical details, misattribute texts, and require paid APIs or telemetry.

There is a critical need for an open-source, local-first research overlay that enforces:
1. Strict academic grounding without fabrication.
2. Verifiable source attribution with direct URLs and author metadata.
3. Completely local, reproducible execution on commodity hardware.

---

## 3. Project Objectives

* **Source-Grounded Answers**: Every factual sentence presented to the user is anchored to a retrieved academic document.
* **Accurate Retrieval**: Hybrid search combining dense semantic vectors and lexical token matching.
* **Document Diversity**: Deduplicated retrieval preventing redundant chunks from dominating results.
* **Traceable Citations**: Granular linking to original source URLs, publications, and verified author records.
* **Local-First Privacy**: Powered by local embeddings and an embedded Qdrant vector store running on local infrastructure.
* **Zero Cloud Dependency**: Free of paid APIs, proprietary LLM subscriptions, and cloud database instances.

---

## 4. Key Features

* **Contextual In-Page Overlay**: Select text on any webpage to immediately trigger a floating action badge and view grounded explanations with citation references.
* **Standalone Popup Explorer**: Dedicated browser interface featuring category filtering, curated topic chips, and search across six domains.
* **Six Knowledge Domains**: Curated coverage across Architecture, Astronomy, Ayurveda, Governance, Metallurgy, and Vedic Mathematics.
* **Calibrated Grounding Indicator**: Clearly distinguishes between verified evidence and out-of-scope inquiries.
* **Local Execution on Apple Silicon**: Sub-200ms query latency leveraging local sentence transformers and embedded vector storage.

---

## 5. System Architecture

```
+--------------------------------------------------------------------------+
|                            Browser Extension                             |
|  - Manifest V3 Service Worker (background.js)                            |
|  - In-Page Contextual Trigger & Overlay Card (content-script.js)         |
|  - Popup Exploration Interface (ui/popup.html, popup.js, popup.css)      |
+------------------------------------+-------------------------------------+
                                     |
                                HTTP | JSON
                                     v
+--------------------------------------------------------------------------+
|                         FastAPI Backend Service                          |
|  - Endpoints: /health, /categories, /query, /chat, /match-topic          |
|  - Input Validation & Error Handling (Pydantic models)                   |
|  - CORS Middleware for secure local-origin communication                 |
+------------------------------------+-------------------------------------+
                                     |
                                     v
+--------------------------------------------------------------------------+
|                       Retrieval & Grounding Engine                       |
|  - Local Embedding: sentence-transformers/all-MiniLM-L6-v2 (384-dim)     |
|  - Hybrid Retrieval: 65% Dense Semantic Cosine + 35% Lexical Overlap     |
|  - Document Diversity: Strict document deduplication up to target limit  |
|  - Grounding Verification: Single query encoding + batch sentence score  |
|  - Rejection Filter: Calibrated threshold (0.50) for out-of-scope queries|
+------------------------------------+-------------------------------------+
                                     |
                                     v
+--------------------------------------------------------------------------+
|                        Local Embedded Vector Store                       |
|  - Engine: Qdrant Local Storage (backend/vector_store)                   |
|  - Active Collection: ancient_knowledge_v3 (640 chunks, Cosine metric)   |
|  - Preserved Baselines: ancient_knowledge (714), ancient_knowledge_v2    |
+--------------------------------------------------------------------------+
```

For comprehensive architectural specifications, see [docs/architecture.md](docs/architecture.md).

---

## 6. Technology Stack

* **Backend**: Python 3.10+, FastAPI, Starlette, Uvicorn
* **Vector Database**: Qdrant (Local Embedded Mode)
* **Embedding Model**: `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions)
* **Document Extraction & Cleaning**: PyMuPDF, Trafilatura, Python standard libraries
* **Client Extension**: JavaScript (ES6+), HTML5, CSS3 (Chrome Manifest V3)
* **Target Hardware**: macOS (Apple Silicon / Intel) and standard Linux/POSIX platforms

---

## 7. Dataset Methodology & Pipeline

The pipeline follows a multi-stage validation methodology:

1. **Extraction**: Raw academic PDFs and curated historical URLs are extracted into raw text.
2. **Cleaning**: Publisher headers, page numbers, and table artifacts are stripped while preserving Unicode diacritics and Sanskrit terms.
3. **Structuring**: Preserved baseline in `dataset-pipeline/output/structured_dataset_v5.json` retaining 32 structured documents. Their metadata review status is recorded individually; 4 records are marked verified and 28 require review.
4. **Semantic Chunking (`dataset-pipeline/chunk_dataset_v3.py`)**:
   * Backmatter removal (standalone `References`, `Bibliography`, `See also`, `External links`).
   * Abbreviation-aware sentence splitting protecting academic titles (`Dr.`, `Prof.`) and author initials.
   * Target size: 180 words; Maximum size: 220 words; Overlap: 30 words.
   * Produces `dataset-pipeline/output/dataset_chunks_v4.json` (640 deterministic chunks).
5. **Auditing (`dataset-pipeline/validate_v4_dataset.py`)**:
   * Generates `dataset-pipeline/output/validation_report_v4.json` logging retention, word counts, and review flags.

For detailed pipeline documentation, see [docs/dataset-pipeline.md](docs/dataset-pipeline.md).

---

## 8. Data Sources & Categories

The knowledge base indexes 32 curated documents across six foundational categories:

| Category | Classical References & Topics Covered |
| :--- | :--- |
| **Architecture** | Vastu Shastra principles, temple geometry, foundation treatments, seismic damping |
| **Astronomy** | Aryabhata's axial Earth rotation, Surya Siddhanta calculations, Varahamihira's astronomy |
| **Ayurveda** | Tridosha theory, Sushruta Samhita surgical techniques, Charaka Samhita internal medicine |
| **Governance** | Kautilya's Arthashastra, Saptanga state theory, taxation, administrative ethics, diplomacy |
| **Metallurgy** | Delhi Iron Pillar (corrosion resistance, phosphorus patina), Wootz crucible steel, Zawar zinc |
| **Vedic Mathematics** | Sulba Sutras geometry, Aryabhata's pi calculation, decimal place system, zero operations |

---

## 9. RAG Pipeline & Grounding

Unlike generative chatbots that produce unconstrained responses, this system uses an **evidence-grounded retrieval pipeline**:

1. **Query Ingestion**: The query is normalized and embedded once using `all-MiniLM-L6-v2`.
2. **Candidate Retrieval**: Qdrant retrieves the top 50 points; hybrid ranking selects diverse document candidates.
3. **Candidate Sentence Extraction**: Extracted sentences from top chunks are batch-encoded.
4. **Calibrated Scoring**: Combines semantic similarity (75%) and query keyword overlap (25%).
5. **Grounding Gate**:
   * If top sentence score and calibrated average confidence meet the threshold (>= 0.50), the system outputs a grounded answer with numbered source markers `[1]`, `[2]`.
   * If confidence is below threshold or evidence is missing, the system outputs:
     > *"The available knowledge sources do not provide sufficient evidence to answer this question."*

---

## 10. Retrieval Methodology

To avoid homogenous results where multiple chunks from a single document crowd out other sources, the retriever implements **two-pass document diversity**:

* **Pass 1**: Selects the highest-scoring chunk for each distinct document. If the number of distinct matching documents is greater than or equal to the requested limit, only distinct documents are returned.
* **Pass 2**: If fewer distinct documents exist than the requested limit, secondary chunks from the top documents are included, bounded to a maximum of 2 chunks per document.

---

## 11. Installation

### Prerequisites

* Python 3.10 or higher
* Node.js (for extension verification)
* Google Chrome, Chromium, or Brave browser

### Setup

```bash
# Clone or navigate to the repository
cd ancient-knowledge-extension

# Create and activate a Python virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
```

---

## 12. Backend Execution

Launch the FastAPI backend server:

```bash
source .venv/bin/activate
uvicorn backend.app:app --host 127.0.0.1 --port 8001
```

Verify the service is active:
```bash
curl -s http://127.0.0.1:8001/health
```

Expected response:
```json
{"status": "healthy", "collection": "ancient_knowledge_v3", "vector_dimensions": 384, "local_execution": true}
```

For complete configuration instructions, see [docs/backend-setup.md](docs/backend-setup.md).

---

## 13. Extension Installation

1. Open Chrome and navigate to `chrome://extensions`.
2. Enable **Developer mode** in the upper right corner.
3. Click **Load unpacked**.
4. Select the `extension/` folder from this repository.
5. The extension icon will appear in your browser toolbar.

For step-by-step guidance, see [docs/extension-setup.md](docs/extension-setup.md).

---

## 14. Usage Instructions

### In-Page Contextual Lookup
1. Highlight any text on a webpage discussing ancient Indian history, science, or philosophy.
2. Click the floating **"✦ Explain Knowledge"** button (or right-click and select **"Explain with Ancient Knowledge Overlay"**).
3. Review the grounded answer card, category tags, and source references. Check each source's review status before treating it as verified evidence.

### Popup Explorer
1. Click the extension icon in the toolbar.
2. Select a category from the dropdown or click a quick topic chip (e.g., *Aryabhata*, *Iron Pillar*, *Ayurveda*, *Arthashastra*).
3. Enter your query and press **Enter** or click **Explore**.

---

### Automatic Page Context Analysis

The extension can analyse visible text on the current webpage and request related knowledge recommendations from the local backend. Page-load, scroll, and DOM changes can trigger analysis; the extracted text is bounded before topic matching. When matches are returned, the extension displays them in an in-page recommendation panel.

For selected historical topics, the backend can expand the search query and discover additional reference material through the Wikipedia API. These results are labelled `external_unverified` and `not_reviewed`; they are discovery references, not independently verified historical evidence. This external discovery feature requires an internet connection. Local Qdrant retrieval remains available independently.

Page analysis currently uses visible webpage text. Screenshot OCR is not documented as an implemented feature.

## 15. API Documentation

### `POST /query`
Unified endpoint for contextual retrieval and answer synthesis.

* **Payload**: `{"query": "string", "category": "string | null", "limit": 5}`
* **Response**:
  * `query`: Echoed query string.
  * `category`: Category filter applied.
  * `answer`: Grounded answer with citation markers.
  * `grounded`: Boolean flag indicating if evidence meets the confidence threshold.
  * `confidence`: Calibrated relevance confidence (0.0 to 1.0).
  * `sources`: Array of deduplicated source objects with titles, URLs, and citations.
  * `matches`: Array of retrieved chunks with scores.

### Additional Endpoints
* `GET /health`: Service health and active collection.
* `GET /categories`: Array of supported category strings.
* `POST /chat`: Question-answering endpoint returning synthesized evidence.
* `POST /match-topic`: Raw chunk retrieval without answer synthesis.

---

## 16. Testing and Evaluation

Run the automated test suite:
```bash
source .venv/bin/activate
python backend/tests/run_all_tests.py
```

Run the end-to-end evaluation benchmark:
```bash
python backend/tests/run_e2e_evaluation.py
```

### Verified Benchmark Results (35 Queries)

| Metric | Result |
| :--- | :--- |
| **Total Queries Evaluated** | 35 |
| **In-Domain Grounded Accuracy** | 100.0% (30/30) |
| **Out-of-Domain Rejection Accuracy** | 100.0% (5/5) |
| **Average Response Latency** | 155.75 ms |
| **P95 Response Latency** | 251.74 ms |
| **Duplicate Document Retrieval Rate** | 0.0% |
| **Failed Backend Requests** | 0 |

For complete benchmark breakdowns, see [docs/testing.md](docs/testing.md).

---

## 17. Limitations

* **Incomplete Paywalled Articles**: For paywalled publications (such as `metallurgy_source_001`), only the public abstract and abbreviations were extracted. The document is flagged as `review_required` rather than fabricating missing content.
* **Extractive Synthesis**: Answers are synthesized from extracted source sentences to preserve absolute fidelity. They prioritize factual grounding over conversational flexibility.
* **Domain Breadth**: While primary classical traditions are well-represented, regional folk sciences outside the curated URLs are not indexed.

For details, see [docs/limitations.md](docs/limitations.md).

---

## 18. Future Improvements

* Integration of local quantized ONNX runtime models for sub-50ms CPU inference.
* Expansion of verified academic metadata records across remaining web articles.
* Direct in-browser PDF viewer overlay support for local research files.

---

## 19. References & Source Attribution

The baseline dataset builds upon classical Indian scientific treatises and peer-reviewed modern research:
* *Aryabhatiya* of Aryabhata (K. S. Shukla and K. V. Sarma translations)
* *Surya Siddhanta* (E. Burgess translation)
* *Charaka Samhita* & *Sushruta Samhita* (Kaviraj K. L. Bhishagratna translation)
* *Arthashastra* of Kautilya (R. Shamasastry and L. N. Rangarajan translations)
* Modern archaeometallurgical research on the Delhi Iron Pillar and Wootz Steel by Prof. R. Balasubramaniam and Prof. S. Srinivasan.
