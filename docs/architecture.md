# System Architecture

## Overview

The Ancient Indian Knowledge Overlay is an offline-capable, local-first retrieval-augmented knowledge assistant delivered as a Chrome Manifest V3 browser extension supported by a local FastAPI backend and an embedded Qdrant vector database. The architecture prioritizes strict academic grounding, verifiable source attribution, local reproducibility, and low latency on local hardware.

```
+-------------------------------------------------------------------------+
|                           Browser Client                                |
|  +---------------------------+        +------------------------------+  |
|  |       In-Page Overlay     |        |        Extension Popup       |  |
|  |  (DOM selection listener, |        |   (Category search, topic    |  |
|  |   floating action button) |        |    chips, citation views)    |  |
|  +-------------+-------------+        +--------------+---------------+  |
+----------------|-------------------------------------|------------------+
                 |             HTTP / JSON             |
                 +-------------------+-----------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                        FastAPI Backend Service                          |
|  Endpoints:                                                             |
|    - GET  /health           : Service status and vector store check     |
|    - GET  /categories       : Supported knowledge domain enumeration    |
|    - POST /query            : Unified retrieval & grounded answering    |
|    - POST /chat             : Structured evidence synthesis             |
|    - POST /match-topic      : Direct semantic similarity candidate match|
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                    Retrieval & Grounding Engine                         |
|  - Embedding Pipeline: sentence-transformers/all-MiniLM-L6-v2 (384-dim) |
|  - Candidate Search: Vector similarity (65%) + Keyword coverage (35%)   |
|  - Diversity Filter: Document-level deduplication up to target limit    |
|  - Sentence Grounding: Single query encoding + batch candidate scoring  |
|  - Verification Gate: Calibrated thresholding (0.50) for grounding flag |
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                     Local Embedded Vector Store                         |
|  - Engine: Qdrant Local File Storage (backend/vector_store)             |
|  - Active Collection: ancient_knowledge_v3 (640 chunks, Cosine metric)  |
|  - Backup Preservations: ancient_knowledge (714), ancient_knowledge_v2  |
+-------------------------------------------------------------------------+
```

## Component Breakdown

### 1. Browser Extension (Client Tier)
* **Manifest V3 Architecture**: Operates within modern browser security constraints without remote code execution.
* **Background Service Worker (`background.js`)**: Manages browser context menus ("Explain with Ancient Knowledge Overlay") and acts as the messaging bridge to the local API.
* **Content Script (`content-script.js`)**: Observes text selection within active web tabs. When an ancient Indian science, mathematical, medical, astronomical, metallurgical, or administrative topic is highlighted, it provides an unobtrusive floating trigger that opens an in-page overlay card.
* **Popup UI (`ui/popup.html`, `ui/popup.js`, `ui/popup.css`)**: Standalone exploration panel featuring category filtering across all six knowledge domains, quick-access research topics, query submission, and expandable academic citations.

### 2. FastAPI Backend Service (Application Tier)
* **API Engine (`backend/app.py`)**: Built on FastAPI and Starlette, providing high-performance asynchronous request handling.
* **Request Validation**: Pydantic models validate input strings, category parameters, and boundary limits, rejecting empty or malformed requests.
* **CORS Middleware**: Configured to permit secure communication between browser extension contexts and the local service.

### 3. Retrieval & Semantic Search Engine (`backend/retriever.py`)
* **Embedding Model**: Local instance of `sentence-transformers/all-MiniLM-L6-v2` loaded once into memory, producing normalized 384-dimensional dense vectors.
* **Hybrid Scoring**: Combines cosine similarity with lexical overlap:
  $$\text{Score} = 0.65 \times \text{CosineSimilarity} + 0.35 \times \text{KeywordCoverage}$$
* **Document Diversity**: Eliminates redundant chunks from the same document in top-k results, ensuring diverse source representation.

### 4. Grounding & Evidence Extraction (`backend/chat_handler.py`)
* **Single Query Encoding**: The query is embedded exactly once per request.
* **Batch Sentence Encoding**: Candidate sentences extracted from retrieved chunks are filtered for length and boilerplate, then encoded in a single vectorized pass.
* **Calibrated Grounding**: Answers are synthesized exclusively from source sentences. If the calibrated confidence falls below the threshold (0.50), the system rejects the query and explicitly returns an insufficient evidence notice.

### 5. Storage Layer (`backend/vector_store/`)
* **Embedded Qdrant**: Embedded file-based vector storage avoiding separate daemon processes.
* **Deterministic Point IDs**: UUIDv5 identifiers generated from cryptographic SHA-256 chunk hashes ensure consistent re-indexing.
