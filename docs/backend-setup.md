# Backend Setup and Execution Guide

## Requirements

* Python 3.10+ (tested on Python 3.14 on macOS Apple Silicon)
* Virtual environment (`.venv`)
* Dependencies listed in `requirements.txt`

## Environment Setup

1. Activate the Python virtual environment:
   ```bash
   source .venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Starting the FastAPI Server

Launch the server using `uvicorn`:

```bash
uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```

The server initializes on `http://127.0.0.1:8000`.

## Verifying Health

```bash
curl -s http://127.0.0.1:8000/health
```

Expected output:
```json
{
  "status": "healthy",
  "collection": "ancient_knowledge_v3",
  "vector_dimensions": 384,
  "local_execution": true
}
```

## API Endpoints

### 1. `GET /categories`
Returns all supported ancient knowledge domains.

**Example Request**:
```bash
curl -s http://127.0.0.1:8000/categories
```

**Response**:
```json
[
  "architecture",
  "astronomy",
  "ayurveda",
  "governance",
  "metallurgy",
  "vedic_math"
]
```

---

### 2. `POST /query`
Unified retrieval and grounded answering endpoint used by both the browser extension and external tools.

**Request Body**:
```json
{
  "query": "What are Aryabhata's contributions to astronomy?",
  "category": "astronomy",
  "limit": 5
}
```

**Response**:
```json
{
  "query": "What are Aryabhata's contributions to astronomy?",
  "category": "astronomy",
  "answer": "Aryabhata, a prominent astronomer in ancient India, made significant contributions to the field of astronomy... [1]",
  "grounded": true,
  "mode": "local_semantic",
  "confidence": 0.6722,
  "relevance_score": 0.6598,
  "sources": [
    {
      "citation_id": 1,
      "title": "Aryabhata's Enduring Contributions to Astronomy in Ancient India",
      "category": "astronomy",
      "source_url": "https://www.researchgate.net/publication/382635466...",
      "document_id": "astronomy_source_004"
    }
  ],
  "matches": [...],
  "retrieved_count": 5
}
```

---

### 3. `POST /chat`
Synthesized question answering focused on evidence sentences with citation links.

**Request Body**:
```json
{
  "question": "What is the composition of the Delhi Iron Pillar?",
  "category": "metallurgy",
  "limit": 5
}
```

---

### 4. `POST /match-topic`
Returns top semantic and keyword chunk candidates directly without question-answering synthesis.

**Request Body**:
```json
{
  "topic": "Sulba Sutras geometry",
  "limit": 3
}
```
