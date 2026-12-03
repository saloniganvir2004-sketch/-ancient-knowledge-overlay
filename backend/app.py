import sys
import json
import requests
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.retriever import retrieve_knowledge, COLLECTION, VALID_CATEGORIES
from backend.chat_handler import (
    search_knowledge,
    answer_grounded_question,
)

app = FastAPI(
    title="Ancient Indian Knowledge Overlay API",
    description="Local-first AI API providing contextual knowledge about ancient Indian sciences, technologies, mathematics, medicine, architecture, astronomy and governance.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATASET_V5_PATH = (
    ROOT / "dataset-pipeline" / "output" / "structured_dataset_v5.json"
)
CHUNKS_V4_PATH = (
    ROOT / "dataset-pipeline" / "output" / "dataset_chunks_v4.json"
)


class TopicRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=1000, description="Topic or keywords to match")
    category: str | None = Field(default=None, description="Optional category filter")
    limit: int = Field(default=5, ge=1, le=20, description="Max results to return")

    @field_validator("topic")
    @classmethod
    def check_non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Topic must not be empty or whitespace.")
        return v.strip()


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000, description="Question to answer")
    category: str | None = Field(default=None, description="Optional category filter")
    limit: int = Field(default=5, ge=1, le=20, description="Max evidence chunks to retrieve")

    @field_validator("question")
    @classmethod
    def check_non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Question must not be empty or whitespace.")
        return v.strip()


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000, description="Search query or question")
    category: str | None = Field(default=None, description="Optional category filter")
    limit: int = Field(default=5, ge=1, le=20, description="Max results to retrieve")

    @field_validator("query")
    @classmethod
    def check_non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Query must not be empty or whitespace.")
        return v.strip()


def load_dataset() -> list[dict]:
    for path in [DATASET_V5_PATH, CHUNKS_V4_PATH]:
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                continue
    return []


@app.get("/")
def root():
    return {
        "status": "running",
        "project": "Ancient Indian Knowledge Overlay",
        "collection": COLLECTION,
        "version": "1.0.0",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "collection": COLLECTION,
        "vector_dimensions": 384,
        "local_execution": True,
    }


@app.get("/categories")
def categories():
    # Return all standard recognized categories
    return sorted(list(set(VALID_CATEGORIES.values())))


@app.get("/entries")
def entries():
    return load_dataset()




def discover_external_knowledge(topic: str, limit: int = 3) -> list[dict]:
    """Retrieve small Wikipedia extracts on demand without permanent storage."""
    endpoint = "https://en.wikipedia.org/w/api.php"
    headers = {"User-Agent": "AncientKnowledgeOverlay/1.0"}

    normalized_topic = topic.lower().strip()
    historical_queries = [
        ("drain", "Mohenjo-daro Harappan drainage system Indus Valley civilization ancient sanitation"),
        ("drainage", "Mohenjo-daro Harappan drainage system Indus Valley civilization ancient sanitation"),
        ("sewer", "Mohenjo-daro Harappan sewer drainage Indus Valley civilization"),
        ("gurukul", "Gurukula ancient Indian education system students teacher ashram"),
        ("gurukula", "Gurukula ancient Indian education system students teacher ashram"),
        ("education", "ancient Indian education Takshashila Nalanda Gurukula"),
        ("turmeric", "turmeric Curcuma longa Ayurveda history ancient India traditional use"),
        ("astronomy", "ancient Indian astronomy Aryabhata Varahamihira"),
        ("mathematics", "ancient Indian mathematics Aryabhata Brahmagupta zero decimal system"),
        ("water management", "ancient Indian water management Dholavira reservoirs stepwells Indus Valley"),
    ]
    search_topic = next(
        (expanded for trigger, expanded in historical_queries if trigger in normalized_topic),
        topic,
    )

    try:
        response = requests.get(endpoint, params={
            "action": "query", "list": "search",
            "srsearch": search_topic, "srlimit": min(max(limit, 1), 5),
            "format": "json"
        }, headers=headers, timeout=5)
        response.raise_for_status()
        results = response.json().get("query", {}).get("search", [])
    except (requests.RequestException, ValueError):
        return []

    discovered = []
    for result in results:
        title, page_id = result.get("title"), result.get("pageid")
        if not title or not page_id:
            continue
        try:
            response = requests.get(endpoint, params={
                "action": "query", "pageids": page_id,
                "prop": "extracts", "exintro": 1,
                "explaintext": 1, "exchars": 1800,
                "format": "json"
            }, headers=headers, timeout=5)
            response.raise_for_status()
            pages = response.json().get("query", {}).get("pages", {})
            content = pages.get(str(page_id), {}).get("extract", "")
        except (requests.RequestException, ValueError):
            continue

        if content.strip():
            discovered.append({
                "title": title,
                "content": content,
                "source_url": f"https://en.wikipedia.org/?curid={page_id}",
                "source_type": "external_reference",
                "metadata_status": "external_unverified",
                "review_status": "not_reviewed",
                "source_verified": False,
                "score": 0.0
            })
    return discovered

@app.post("/match-topic")
def match_topic(request: TopicRequest):
    matches = retrieve_knowledge(
        query=request.topic,
        limit=request.limit,
        category=request.category,
    )

    # Discover external material for every topic, not only when local
    # retrieval returns fewer results.
    external_matches = discover_external_knowledge(
        request.topic,
        limit=min(5, request.limit),
    )

    combined = external_matches + matches
    selected = combined[:request.limit]

    return {
        "topic": request.topic,
        "category": request.category,
        "matches": selected,
        "count": len(selected),
        "local_count": len(matches),
        "external_count": len(external_matches),
    }

@app.post("/chat")
def chat(request: ChatRequest):
    evidence = search_knowledge(
        query=request.question,
        limit=request.limit,
        category=request.category,
    )

    result = answer_grounded_question(
        entries=evidence,
        question=request.question,
    )

    return {
        "question": request.question,
        "answer": result["answer"],
        "grounded": result["grounded"],
        "mode": result["mode"],
        "confidence": result.get("confidence", 0.0),
        "relevance_score": result.get("relevance_score", 0.0),
        "sources": result["sources"],
        "retrieved_count": len(evidence),
        "evidence_count": result.get("evidence_count", 0),
    }


@app.post("/query")
def query_knowledge(request: QueryRequest):
    # Unified endpoint servicing both contextual retrieval and grounded answering
    evidence = search_knowledge(
        query=request.query,
        limit=request.limit,
        category=request.category,
    )

    result = answer_grounded_question(
        entries=evidence,
        question=request.query,
    )

    return {
        "query": request.query,
        "category": request.category,
        "answer": result["answer"],
        "grounded": result["grounded"],
        "mode": result["mode"],
        "confidence": result.get("confidence", 0.0),
        "relevance_score": result.get("relevance_score", 0.0),
        "sources": result["sources"],
        "matches": evidence,
        "retrieved_count": len(evidence),
    }
